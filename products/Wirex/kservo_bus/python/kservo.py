#!/usr/bin/env python3
"""kservo - Python driver + command line tool for the KPOWER-style waterproof 4-wire serial bus servo.

The servo speaks Dynamixel-1.0-style packets over a 3.3 V UART (8N1, 117647 baud):
    request  FF FF ID LEN INST PARAM...  CHK      LEN = len(PARAM) + 2,  CHK = ~(ID + LEN + INST + PARAM...) & 0xFF
    reply    FF FF ID LEN ERR  PARAM...  CHK
Every behaviour used here was verified on a real servo - see docs/03-protocol.md and docs/11-test-log.md.

    from kservo import Bus
    with Bus() as bus:                 # picks the CH340 USB-serial adapter automatically
        print(bus.scan())              # [1]
        bus.move(1, 690)               # smooth move to the middle of the travel
        print(bus.status(1))

Command line (python kservo.py --help):  ports | scan | info | dump | move | torque | set-id | sync | sweep | selftest
"""
import argparse
import os
import sys
import time

DEFAULT_BAUD = 117647          # servo register 0x04 = 16  ->  2_000_000 / (16 + 1)   (115200 also works)
BROADCAST = 0xFE               # write-type commands to 254 reach every servo, nobody answers
MAX_ID = 250                   # IDs 1..250 verified usable range is 1..250 (2, 100, 250 tested)
R_MODEL, R_FIRMWARE, R_ID, R_BAUD = 0x00, 0x02, 0x03, 0x04
R_TORQUE, R_GOAL, R_POS, R_LOCK = 0x18, 0x1E, 0x24, 0x2F
POS_MIN, POS_MAX = 100, 1279   # range the horn actually reaches on the tested unit (goal values outside are ignored)
POS_MID = (POS_MIN + POS_MAX) // 2
DEG_PER_UNIT = 0.1754          # measured with a camera (360/2048 = 0.1758 is the likely design value)
STEP, STEP_DT = 12, 0.04       # default ramp: 12 units / 40 ms  ~ 47 deg/s; big jumps collapse a weak 5 V supply
STOP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "STOP")


class ServoError(Exception):
    pass


def checksum(b):
    return ~sum(b) & 0xFF


def packet(sid, inst, params=b""):
    body = bytes([sid, len(params) + 2, inst]) + bytes(params)
    return b"\xff\xff" + body + bytes([checksum(body)])


def pos_to_deg(pos):
    """degrees relative to the middle of the travel (negative = towards position 0)"""
    return (pos - POS_MID) * DEG_PER_UNIT


def deg_to_pos(deg):
    return round(POS_MID + deg / DEG_PER_UNIT)


def ramp(a, b, step=STEP):
    n = max(1, -(-abs(b - a) // step))
    return [a + (b - a) * k // n for k in range(1, n + 1)]


def find_port():
    from serial.tools import list_ports
    ports = list(list_ports.comports())
    pick = [p for p in ports if p.vid == 0x1A86] or ports      # 1A86 = WCH (CH340/CH341) adapters first
    if len(pick) != 1:
        raise ServoError("no serial port found" if not pick else
                         "several serial ports (%s): choose one with --port" % ", ".join(p.device for p in pick))
    return pick[0].device


class Bus:
    def __init__(self, port=None, baud=DEFAULT_BAUD, timeout=0.03, retries=2):
        import serial
        self.ser = serial.Serial(port or find_port(), baud, timeout=timeout)    # 8N1
        self.timeout, self.retries = timeout, retries

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.ser.close()

    # ---- packets -------------------------------------------------------------------------------------------
    @staticmethod
    def _extract(buf):
        """pop every complete, checksum-valid packet off the front of `buf`; yields (id, error byte, params)"""
        while True:
            i = buf.find(b"\xff\xff")
            if i < 0 or len(buf) < i + 4:
                return
            if buf[i + 3] < 2:                            # impossible LEN: resync one byte on
                del buf[:i + 1]
                continue
            n = i + 4 + buf[i + 3]
            if len(buf) < n:
                return
            pkt = bytes(buf[i:n])
            ok = checksum(pkt[2:-1]) == pkt[-1]
            del buf[:n if ok else i + 1]                  # bad checksum: resync one byte on
            if ok:
                yield pkt[2], pkt[4], pkt[5:-1]

    def _listen(self, seconds):
        """collect everything that arrives within `seconds` (the blocking read must not outlive the deadline)"""
        end, buf = time.monotonic() + seconds, bytearray()
        while end - time.monotonic() > 0:
            self.ser.timeout = end - time.monotonic()
            buf += self.ser.read(max(1, self.ser.in_waiting))
        return buf

    def _read_packet(self, sid):
        """one valid status packet from servo `sid` -> (error byte, params) or None on timeout"""
        end, buf = time.monotonic() + self.timeout, bytearray()
        while end - time.monotonic() > 0:
            self.ser.timeout = end - time.monotonic()
            buf += self.ser.read(max(1, self.ser.in_waiting))
            for pid, err, params in self._extract(buf):
                if pid == sid:
                    return err, params
        return None

    def _xfer(self, sid, inst, params=b"", retries=None):
        frame = packet(sid, inst, params)
        for _ in range(1 + (self.retries if retries is None else retries)):
            self.ser.reset_input_buffer()
            self.ser.write(frame)
            r = self._read_packet(sid)
            if r:
                return r
        return None

    def ping(self, sid, retries=None):
        return self._xfer(sid, 0x01, retries=retries) is not None

    def scan(self, first=1, last=MAX_ID, batch=16, wait=0.03):
        """IDs that answer. Pings go out back to back in bursts of `batch` (the servo copes with that), then all replies are
        collected: ~1 s for 1..250 instead of ~8 s with one timeout per absent ID. A slow adapter may need wait=0.05."""
        found = set()
        for a in range(first, last + 1, batch):
            ids = range(a, min(a + batch, last + 1))
            self.ser.reset_input_buffer()
            self.ser.write(b"".join(packet(i, 0x01) for i in ids))
            buf = self._listen(wait + 0.001 * len(ids))
            found.update(pid for pid, _, _ in self._extract(buf) if pid in ids)
        return sorted(found)

    def read(self, sid, addr, n):
        r = self._xfer(sid, 0x02, bytes([addr, n]))
        if r is None:
            raise ServoError("no reply from ID %d (wrong ID/baud, wiring, power?)" % sid)
        if len(r[1]) != n:        # a rejected request is answered with an empty 'OK' packet, so check the length
            raise ServoError("ID %d rejected the read (got %d bytes, wanted %d)" % (sid, len(r[1]), n))
        return r[1]

    def write(self, sid, addr, data):
        """Returns the 5 telemetry bytes of the reply. A reply does NOT prove the write was accepted
        (bad checksum, locked EEPROM area ... are all answered 'OK'): read back when it matters."""
        r = self._xfer(sid, 0x03, bytes([addr]) + bytes(data))
        if r is None:
            raise ServoError("no reply from ID %d" % sid)
        return r[1]

    def u16(self, sid, addr):
        d = self.read(sid, addr, 2)
        return d[0] | d[1] << 8

    # ---- state ---------------------------------------------------------------------------------------------
    def status(self, sid):
        d = self.read(sid, R_TORQUE, 20)
        u = lambda i: d[i] | d[i + 1] << 8
        pos = u(12)
        return {"torque": d[0], "goal": u(6), "pos": pos, "deg": round(pos_to_deg(pos), 1), "load": u(16),
                "volt": d[18] / 10, "temp": d[19]}

    def position(self, sid):
        return self.u16(sid, R_POS)

    def torque(self, sid, on):
        self.write(sid, R_TORQUE, [1 if on else 0])

    # ---- motion --------------------------------------------------------------------------------------------
    @staticmethod
    def _clamp(pos):
        return max(POS_MIN, min(POS_MAX, int(pos)))

    def goto(self, sid, pos):
        """raw goal write: the servo jumps there at full power and (re)enables torque by itself"""
        pos = self._clamp(pos)
        self.write(sid, R_GOAL, [pos & 0xFF, pos >> 8])

    def move(self, sid, pos, step=STEP, dt=STEP_DT):
        """smooth move: hold where it is, then walk the goal to `pos` (the servo has no speed setting)"""
        pos, cur = self._clamp(pos), self.position(sid)
        self.goto(sid, cur)
        for g in ramp(cur, pos, step):
            self.goto(sid, g)
            time.sleep(dt)
        end = time.monotonic() + 0.5
        while abs(self.position(sid) - pos) > 8 and time.monotonic() < end:
            time.sleep(0.02)
        return self.position(sid)

    def hold(self, sid, pos, seconds, every=0.5):
        """keep a position: torque switches itself off ~10 s after the last WRITE, so keep writing"""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.goto(sid, pos)
            time.sleep(every)

    def release(self, sid):
        """hold the current position, then torque off (horn turns freely)"""
        self.goto(sid, self.position(sid))
        self.torque(sid, False)

    @classmethod
    def sync_frame(cls, goals):
        data = b"".join(bytes([i, cls._clamp(p) & 0xFF, cls._clamp(p) >> 8]) for i, p in goals.items())
        return packet(BROADCAST, 0x83, bytes([R_GOAL, 2]) + data)

    def sync_goto(self, goals):
        """SYNC_WRITE (0x83): one broadcast packet moves many servos at once. goals = {id: pos}. No reply."""
        self.ser.write(self.sync_frame(goals))

    def reg_goto(self, sid, pos):
        """REG_WRITE (0x04): store a goal, do not move yet - start every stored goal with action()"""
        pos = self._clamp(pos)
        self._xfer(sid, 0x04, bytes([R_GOAL, pos & 0xFF, pos >> 8]))

    def action(self):
        self.ser.write(packet(BROADCAST, 0x05))

    # ---- IDs -----------------------------------------------------------------------------------------------
    def set_id(self, old, new):
        """Change a servo's ID (takes effect at once). Connect ONE servo only when old == 1 (factory default)."""
        if not 1 <= new <= MAX_ID:
            raise ServoError("new ID must be 1..%d" % MAX_ID)
        if new != old and self.ping(new):
            raise ServoError("ID %d already answers on this bus - refusing" % new)
        lock = self.read(old, R_LOCK, 1)
        self.write(old, R_LOCK, [0])                    # the ID register ignores writes while lock = 1 (factory state)
        self.write(old, R_ID, [new])                    # the reply to this write still carries the OLD id
        if not self.ping(new):
            raise ServoError("ID change not confirmed: nothing answers at ID %d" % new)
        self.write(new, R_LOCK, lock)                   # restore the lock


# ---- command line ------------------------------------------------------------------------------------------
def cmd_ports(a):
    from serial.tools import list_ports
    for p in list_ports.comports():
        print("%-8s %04X:%04X  %s" % (p.device, p.vid or 0, p.pid or 0, p.description))


def cmd_scan(bus, a):
    ids = bus.scan(a.first, a.last)
    print("servos found at ID:", ids or "none")
    for i in ids:
        s = bus.status(i)
        print("  ID %3d  pos %4d (%+6.1f deg)  %.1f V  %d C  torque %s" % (i, s["pos"], s["deg"], s["volt"], s["temp"], "on" if s["torque"] else "off"))


def cmd_info(bus, a):
    d, s = bus.read(a.id, 0, 48), bus.status(a.id)
    u = lambda i: d[i] | d[i + 1] << 8
    print("model number      %d" % u(0))
    print("firmware          %d" % d[2])
    print("ID                %d" % d[3])
    print("baud register     %d  (= %d baud, formula 2 000 000 / (N + 1))" % (d[4], 2000000 // (d[4] + 1)))
    print("return delay      %d" % d[5])
    print("angle limits      %d .. %d  (registers 0x06 / 0x08)" % (u(6), u(8)))
    print("temperature limit %d C   voltage window %.1f..%.1f V (registers 0x0C / 0x0D, order unconfirmed)" % (d[0x0B], d[0x0D] / 10, d[0x0C] / 10))
    print("max torque        %d" % u(0x0E))
    print("lock              %d  (1 = ID/baud/limit registers are write protected)" % d[0x2F])
    print("now               %s" % s)


def cmd_dump(bus, a):
    for addr in range(0, 0x60, 16):
        print("%02X: %s" % (addr, bus.read(a.id, addr, 16).hex(" ")))


def cmd_move(bus, a):
    pos = deg_to_pos(a.value) if a.deg else int(a.value)
    print("moved to", bus.move(a.id, pos), "(target %d)" % pos)
    if a.release:
        bus.release(a.id)


def cmd_torque(bus, a):
    bus.torque(a.id, a.state == "on")
    print(bus.status(a.id))


def cmd_set_id(bus, a):
    if a.old == 1 and bus.scan(2, MAX_ID) and not a.force:
        sys.exit("other servos answer on this bus: ID 1 is the factory default, connect ONE servo only (or --force)")
    bus.set_id(a.old, a.new)
    print("ID %d -> %d done. Power-cycle persistence is not verified yet: see docs/05" % (a.old, a.new))


def cmd_sync(bus, a):
    goals = {int(k): int(v) for k, v in (x.split("=") for x in a.goals)}
    bus.sync_goto(goals)
    time.sleep(0.5)
    for i in goals:
        print("ID %d now at %d" % (i, bus.position(i)))


def cmd_sweep(bus, a):
    lo = deg_to_pos(-a.span / 2) if a.center is None else a.center - round(a.span / DEG_PER_UNIT / 2)
    hi = lo + round(a.span / DEG_PER_UNIT)
    if os.path.exists(STOP_FILE):
        os.remove(STOP_FILE)
    print("sweeping ID %d between %d and %d (%.0f deg). Ctrl-C, or create the file %s, to stop." % (a.id, lo, hi, a.span, STOP_FILE))
    bus.move(a.id, lo)
    cycles, miss = 0, 0
    try:
        while not os.path.exists(STOP_FILE) and (not a.cycles or cycles < a.cycles):
            for tgt in (hi, lo):
                cur = bus.position(a.id)
                for g in ramp(cur, tgt):
                    bus.goto(a.id, g)
                    time.sleep(STEP_DT)
            cycles += 1
            s = bus.status(a.id)
            if cycles % 5 == 0:
                print("cycle %d: %s" % (cycles, s))
    except KeyboardInterrupt:
        pass
    finally:
        try:
            bus.release(a.id)
        except Exception:
            pass
        if os.path.exists(STOP_FILE):
            os.remove(STOP_FILE)
        print("stopped after %d cycles" % cycles)


def selftest():
    # byte sequences captured from the real servo (2026-12-02)
    assert packet(1, 1) == bytes.fromhex("ff ff 01 02 01 fb")                       # PING
    assert packet(1, 2, [0x24, 2]) == bytes.fromhex("ff ff 01 04 02 24 02 d2")       # read position
    assert packet(0xFE, 5) == bytes.fromhex("ff ff fe 02 05 fa")                     # ACTION
    assert checksum(bytes.fromhex("01 04 00 41 03")) == 0xB6                          # reply: position 0x0341 = 833
    assert checksum(bytes.fromhex("01 07 00 18 20 2e 00 00")) == 0x91                 # write reply with telemetry
    assert Bus.sync_frame({1: 980}).hex(" ") == "ff ff fe 07 83 1e 02 01 d4 03 7f"                # SYNC_WRITE, one servo
    assert Bus.sync_frame({2: 980, 1: 970}).hex(" ") == "ff ff fe 0a 83 1e 02 02 d4 03 01 ca 03 ad"  # two servos (ID 1 found its slot)
    assert ramp(100, 130, 12) == [110, 120, 130] and ramp(130, 100, 12) == [120, 110, 100] and ramp(5, 5) == [5]
    assert abs(pos_to_deg(deg_to_pos(40)) - 40) < 0.2
    # parser: reply split in two chunks, preceded by garbage and by a corrupt copy
    class Fake:
        in_waiting = 0
        def __init__(self, chunks): self.chunks = list(chunks)
        def read(self, n): return self.chunks.pop(0) if self.chunks else b""
    b = Bus.__new__(Bus)
    b.timeout = 0.05
    good = bytes.fromhex("ff ff 01 04 00 41 03 b6")
    bad = good[:-1] + b"\x00"
    b.ser = Fake([b"\x12\x34" + bad, good[:3], good[3:]])
    assert b._read_packet(1) == (0, b"\x41\x03")
    b.ser = Fake([good])
    assert b._read_packet(2) is None                                                  # reply from another ID is ignored
    buf = bytearray(b"\x00" + bytes.fromhex("ff ff 05 02 00 f8") + bad + bytes.fromhex("ff ff 07 02 00 f6") + b"\xff\xff\x01")
    assert list(Bus._extract(buf)) == [(5, 0, b""), (7, 0, b"")] and bytes(buf) == b"\xff\xff\x01"   # scan reply parsing
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", help="e.g. COM3 or /dev/ttyUSB0 (default: the CH340 adapter)")
    ap.add_argument("--baud", type=int, default=DEFAULT_BAUD)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ports", help="list serial ports")
    sub.add_parser("selftest", help="offline checks, no hardware needed")
    p = sub.add_parser("scan", help="find servos (IDs 1..250, ~1 s)")
    p.add_argument("--first", type=int, default=1)
    p.add_argument("--last", type=int, default=MAX_ID)
    for name, helptext in (("info", "model, ID, baud, limits, live status"), ("dump", "hex dump of registers 0x00-0x5F")):
        sub.add_parser(name, help=helptext).add_argument("id", type=int, nargs="?", default=1)
    p = sub.add_parser("move", help="smooth move to a position (or degrees from the middle with --deg)")
    p.add_argument("id", type=int)
    p.add_argument("value", type=float)
    p.add_argument("--deg", action="store_true")
    p.add_argument("--release", action="store_true", help="torque off afterwards")
    p = sub.add_parser("torque", help="torque on/off")
    p.add_argument("id", type=int)
    p.add_argument("state", choices=("on", "off"))
    p = sub.add_parser("set-id", help="change a servo's ID (connect ONE servo when changing from 1)")
    p.add_argument("old", type=int)
    p.add_argument("new", type=int)
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("sync", help="move several servos at once, e.g.  sync 1=500 2=900")
    p.add_argument("goals", nargs="+")
    p = sub.add_parser("sweep", help="swing back and forth until Ctrl-C / STOP file")
    p.add_argument("id", type=int, nargs="?", default=1)
    p.add_argument("--span", type=float, default=50, help="degrees (default 50)")
    p.add_argument("--center", type=int, help="centre position (default: middle of the travel)")
    p.add_argument("--cycles", type=int, default=0)
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest()
    if a.cmd == "ports":
        return cmd_ports(a)
    try:
        with Bus(a.port, a.baud) as bus:
            globals()["cmd_" + a.cmd.replace("-", "_")](bus, a)
    except ServoError as e:
        sys.exit("error: %s" % e)


if __name__ == "__main__":
    main()
