# 06 · Python: `kservo.py`

`python/kservo.py` is one file: a **library** (`Bus` class) and a **command line tool**. Needs Python 3.8+ and
`pip install pyserial`. Tested on Windows 11 with a CH340 adapter and Python 3.12; it should work unchanged on Linux and
macOS (`--port /dev/ttyUSB0`) ❓ untested there.

## Command line

```powershell
python python/kservo.py [--port COM3] [--baud 117647] <command> ...
```

| Command | What it does |
|---|---|
| `ports` | list serial ports (`COM3  1A86:7523  USB-SERIAL CH340`) |
| `scan [--first 1 --last 250]` | find servos and print their live status (≈ 1 s for 1…250) |
| `info [ID]` | model, firmware, ID, baud register, limits, lock, live status |
| `dump [ID]` | hex dump of registers `0x00 – 0x5F` |
| `move ID VALUE [--deg] [--release]` | **smooth** move to a position (or degrees from the middle with `--deg`); `--release` = torque off afterwards |
| `torque ID on\|off` | torque on / off |
| `sweep [ID] [--span 50] [--center N] [--cycles N]` | swing back and forth until Ctrl-C or until a file named `python/STOP` appears; releases the servo on exit |
| `set-id OLD NEW [--force]` | change an ID (unlock → write → verify → relock); refuses a taken ID and, for `OLD = 1`, refuses if other servos answer |
| `sync ID=POS ID=POS …` | move several servos at once with one SYNC_WRITE |
| `selftest` | offline checks against bytes captured from the real servo (no hardware) |

Examples (real output):
```
> python python/kservo.py scan
servos found at ID: [1]
  ID   1  pos  799 ( +19.3 deg)  4.6 V  32 C  torque off

> python python/kservo.py move 1 -30 --deg
moved to 519 (target 518)

> python python/kservo.py info 7
error: no reply from ID 7 (wrong ID/baud, wiring, power?)        (exit code 1)
```
`--port` is optional when exactly one serial port exists (a CH340 is preferred if there are several).

## Library

```python
from kservo import Bus, deg_to_pos

with Bus("COM3") as bus:                    # Bus() picks the CH340 automatically
    print(bus.scan())                       # [1]
    print(bus.status(1))                    # {'torque': 0, 'goal': 799, 'pos': 799, 'deg': 19.3, 'load': 2, 'volt': 4.6, 'temp': 32}
    bus.move(1, deg_to_pos(-40))            # smooth move to -40 degrees from the middle
    bus.hold(1, deg_to_pos(-40), 5)         # keep torque on for 5 s (re-sends the goal every 0.5 s)
    bus.release(1)                          # hold the current position, then torque off
```

| Method | Purpose |
|---|---|
| `Bus(port=None, baud=117647, timeout=0.03, retries=2)` | open the port (8N1) |
| `ping(id)` · `scan(first=1, last=250, batch=16, wait=0.03)` | presence · all IDs that answer (≈ 1 s for 1…250) |
| `read(id, addr, n)` → `bytes` | READ; raises `ServoError` on no reply **or a rejected (empty) reply** |
| `write(id, addr, data)` → 5 telemetry bytes | WRITE; a reply does **not** prove it was executed — read back |
| `u16(id, addr)` · `position(id)` · `status(id)` | `status` = one 20-byte read → `torque, goal, pos, deg, load, volt, temp` |
| `torque(id, on)` | torque register |
| `goto(id, pos)` | **raw jump** to a goal (full power; torque switches on). Clamped to 100…1279 |
| `move(id, pos, step=12, dt=0.04)` | **smooth** move: hold, then walk the goal in 12-unit steps (≈ 47°/s); returns the final position |
| `hold(id, pos, seconds, every=0.5)` | keep a pose (the 10 s torque timer needs writes) |
| `release(id)` | hold the current position, torque off |
| `sync_goto({id: pos, …})` | SYNC_WRITE, no reply |
| `reg_goto(id, pos)` + `action()` | prepare goals, then start them together |
| `set_id(old, new)` | change an ID safely |
| `pos_to_deg(pos)` · `deg_to_pos(deg)` | 0° = middle of the travel (position 689), 0.1754°/unit |
| `packet(id, inst, params)` · `checksum(bytes)` | build raw frames |

Design choices worth knowing:

* **`move()` ramps**, `goto()` does not. The servo has no speed setting and a big jump collapses a weak supply
  ([08](08-diagnosis.md)). Use `goto()` only for small corrections or when you have a stiff supply.
* Goals are clamped to `POS_MIN … POS_MAX` (100 … 1279, constants at the top); change them if your variant differs.
* Replies from other IDs are ignored; corrupted replies are skipped (resync on the next `FF FF`), requests are retried twice.
* `scan()` sends pings in bursts of 16 and then listens for `wait` seconds — a slow adapter (FTDI with its default 16 ms latency
  timer) may need `scan(wait=0.05)`. Single requests use a 30 ms reply timeout and are retried twice.

## Examples (`python/examples/`)

| File | Shows |
|---|---|
| `00_minimal_no_library.py` | the whole protocol in 12 lines of pyserial |
| `01_scan_and_status.py` | find servos and print their status |
| `02_sweep_demo.py` | move **all** servos on the bus ±25° together (SYNC_WRITE in small steps), Ctrl-C releases |
| `03_assign_id.py` | give a brand-new servo its ID, with all the safety checks |

## Without the library (any language)

```python
import serial
def pkt(i, inst, p=b""):
    body = bytes([i, len(p) + 2, inst]) + p
    return b"\xff\xff" + body + bytes([~sum(body) & 0xFF])

s = serial.Serial("COM3", 117647, timeout=0.05)
s.write(pkt(1, 2, bytes([0x24, 2])))          # READ 2 bytes at 0x24 (present position)
r = s.read(8)                                   # FF FF 01 04 00 lo hi CHK
print("position", r[5] | r[6] << 8)
s.write(pkt(1, 3, bytes([0x1E, 0xB1, 0x02])))   # goal 689; torque switches on by itself
```
The algorithm for any language: **build** `FF FF ID LEN INST … CHK`, **write** it, **read** until a packet with a valid checksum
from your ID arrives (or a timeout of 20 ms), **check the length** of the data you asked for, **retry** twice, and **never
assume** a write worked — read it back.

## Pitfalls

* *Access denied / port busy*: another program (PuTTY, Arduino Serial Monitor, a second Python) has the COM port open.
  Only one program can.
* The COM number changes when the adapter is plugged into another USB port; `ports` shows it.
* A script that ends or crashes leaves the servo with torque on for ≈ 10 s, then it lets go by itself.
* Windows PowerShell 5.1 mangles double quotes inside inline `python -c "…"` commands; put code in a file.
