# 03 · Protocol

Everything in this chapter was verified on the real servo unless marked otherwise (details in [11](11-test-log.md)).

## Summary ✅

* UART, **8 data bits, no parity, 1 stop bit**, **117 647 baud** (115 200 also works), full-duplex pair (separate TX and RX wires).
* **Master / slave**: the servo only ever answers a request addressed to its ID. Nothing is sent spontaneously.
* **Dynamixel-1.0-style packets**: `FF FF ID LEN INST PARAMS… CHK`.
* 16-bit values are **little-endian** (low byte first).
* The servo is silent on **broadcast** (ID 254) and on IDs it does not own.

## Serial parameters

| Parameter | Value |
|---|---|
| Format | 8N1 |
| Baud rate | **117 647** (register `0x04` = 16 → 2 000 000 / (16 + 1)); **115 200 works too** |
| Tolerance ✅ | 50 pings at each rate: −2.1 % (115 200) 50/50 · 0 % 50/50 · **+2.0 % (120 000) 50/50** · +3.7 % 11/50 · −3.5 % 0/50 · −4.8 % 0/50 · +5.4 % 0/50. Stay within **±2 %**. |
| Idle line | high |

Why this matters for Arduino boards: a **16 MHz ATmega328P/2560** (UNO, Nano, Mega) running `Serial.begin(115200)` really
generates **117 647 baud** (UBRR = 16 with the double-speed bit) — exactly the servo's native rate. An **8 MHz** AVR
(3.3 V Pro Mini) gets 111 111 baud at best (−5.6 %), which is **outside** the tolerance: use a 16 MHz board or another UART.

## Packet format

```
 request   FF FF | ID | LEN | INST | PARAM 1 … PARAM n | CHK
 reply     FF FF | ID | LEN | ERR  | PARAM 1 … PARAM m | CHK

 ID    1 … 250 = servo ID, 254 (0xFE) = broadcast. In a reply: the ID of the servo that answers.
 LEN   number of PARAM bytes + 2                       (so a packet is LEN + 4 bytes long)
 INST  instruction (table below)          ERR  error byte of the reply (always 0 in all our tests)
 CHK   ~(ID + LEN + INST + PARAM1 + … + PARAMn)  & 0xFF        (the two FF header bytes are NOT summed)
```

Worked example — **ping ID 1**: `ID=01 LEN=02 INST=01` → sum = 0x04 → ~0x04 = **0xFB** → `FF FF 01 02 01 FB`.
The servo answers `FF FF 01 02 00 FC`: ID 1, LEN 2, error 0, checksum ~(01+02+00) = 0xFC.

Checksum in code:
```python
def checksum(b): return ~sum(b) & 0xFF            # b = ID ... last PARAM
```
```c
uint8_t checksum(const uint8_t *p, uint8_t n) { uint8_t s = 0; while (n--) s += *p++; return ~s; }
```

## Instructions

| INST | Name | PARAMS | Status |
|---|---|---|---|
| `0x01` | **PING** | none → reply with no params | ✅ |
| `0x02` | **READ** | `addr, count` → reply carries `count` bytes | ✅ (up to 64 bytes tested) |
| `0x03` | **WRITE** | `addr, data…` → reply carries 5 telemetry bytes | ✅ |
| `0x04` | **REG_WRITE** | like WRITE but *stored*; nothing happens until ACTION | ✅ (goal register) |
| `0x05` | **ACTION** | none; broadcast starts all stored REG_WRITEs; no reply | ✅ |
| `0x06` | RESET (factory defaults in the Dynamixel standard) | — | ❓ **never tested — do not send**: it may rewrite ID, baud rate and calibration |
| `0x83` | **SYNC_WRITE** | `addr, length, (ID, data…) × N` to ID 254; no reply | ✅ (1 servo and a 2-ID list) |

* **READ** `addr count`: e.g. `FF FF 01 04 02 24 02 D2` reads the present position; reply `FF FF 01 04 00 41 03 B6` → bytes `41 03`
  → 0x0341 = **833**.
* **WRITE** `addr data…`: e.g. goal position 689 (0x02B1): `FF FF 01 05 03 1E B1 02 25`.
* **SYNC_WRITE**: `FF FF FE LEN 83 1E 02 [ID lo hi] [ID lo hi] … CHK` with `LEN = 3 × N + 4`. Each servo picks its own
  `[ID lo hi]` slot out of the list, the others are ignored ✅ (two-entry list: ID 1 took its value, ID 2 does not exist).
* **REG_WRITE + ACTION**: after `REG_WRITE goal` the goal register stays unchanged; after the broadcast `ACTION`
  (`FF FF FE 02 05 FA`) it takes the new value and the servo moves ✅.
* A **WRITE** (or REG_WRITE) reply looks like `FF FF 01 07 00 18 20 2E 00 00 91`: LEN = 7, error 0 and **5 telemetry
  bytes**: `18` (constant, equals the firmware version), `20` = **temperature 32 °C**, `2E` = **supply 4.6 V** (× 0.1 V),
  then two bytes that are usually `00 00` and are sometimes non-zero while the motor is busy (meaning unknown ❓).
  A ping reply has none; a READ reply has exactly the requested bytes.

## Replies: what a reply does not tell you

⚠️ The servo answers with an **empty "OK" packet** (`FF FF ID 02 00 CHK`, identical to a ping reply) in all of these cases ✅:

| You sent | What the servo did | What it answered |
|---|---|---|
| a request with a **wrong checksum** (READ or WRITE) | ignored it — a WRITE was **not** executed | empty OK |
| an **unknown instruction** (`0x07`, `0x10` …) | nothing | empty OK |
| a READ with count 0 | nothing | empty OK |
| a WRITE with a wrong LEN | not executed | empty OK |
| a WRITE to a register that is **locked** (ID/EEPROM area while lock = 1) | ignored | normal write reply — **no error flag** |
| a WRITE to a read-only or ignored register (speed `0x20`, torque limit `0x22`) | ignored | normal write reply |

So **a reply is not proof that a command was executed**. Libraries must **read back** whatever matters — `kservo.py` checks the
length of every READ reply, and `set_id()` verifies by pinging the new ID. Silence means: wrong ID, no power, wiring, baud rate,
or a packet that was corrupted so badly that the header was lost.

Always silent ✅: IDs the servo does not own (including ID 0), the broadcast ID 254 (for every instruction), ACTION, SYNC_WRITE.

## Timing

| | |
|---|---|
| Wire time of a ping + reply | 12 bytes × 10 bits / 117 647 ≈ **1.0 ms** |
| Measured round trip through a CH340 on Windows | **4.05 – 4.7 ms** (median 4.4 ms, 500 pings) — USB latency, not the servo |
| 16-byte READ round trip | 5.7 – 6.0 ms |
| Servo response time | below the resolution of those measurements; return-delay register = 0 |
| Recommended reply timeout | **12–30 ms** (20 ms used by `kservo.py scan`); the Arduino sketch uses 12 ms |
| Back-to-back requests | fine: two pings in one write produced two replies |
| Garbage before a packet | fine: the servo resynchronises on `FF FF` |
| Incomplete packet | the servo waits, then times out by itself; the next packet 150 ms later worked |

A full **scan of IDs 1…250**: ≈ **1 s** with `kservo.py` (it sends pings back to back in bursts of 16 and collects all replies; 40 scans in a
row all found the servo) — a naive "one ping, wait for the timeout" loop costs ≈ 8 s on Windows (timer granularity ≈ 15.6 ms per absent ID).
The Arduino sketch uses the naive loop with a 12 ms timeout: ≈ 3 s.

## The 10-second torque timer

✅ If the servo receives **no WRITE command for ≈ 10 seconds** (between **9 and 10 s**), it switches **torque off by itself**
and sets the goal register to the present position; the horn then turns freely. Details:

* Reset **only by WRITE-type commands that the servo actually executes**: writing the goal (even the same value), writing the
  torque register (even `1` again) — and also by a **broadcast WRITE (ID 254)** and by a **SYNC_WRITE that lists this servo's ID**.
* **Not** reset by pings, reads, broadcast pings, requests to other IDs, corrupted packets, a **REG_WRITE that is never
  followed by ACTION**, or a **SYNC_WRITE that lists only other IDs**.
* Re-enabling is simply writing a goal or `torque = 1` again.

Consequences: when your program ends or crashes, the servo lets go ≈ 10 s later (a safety feature). To **hold** a position
re-send the goal at least every **5 s** (`Bus.hold()` in Python, `holdTick()` in the Arduino sketch do this).

Writing the goal while torque is **off** switches torque **on** automatically ✅.

## Quirks worth knowing

* ✅ **SYNC_WRITE, broadcast WRITE and REG_WRITE + ACTION all switch torque on by themselves**, exactly like a plain goal WRITE (tested
  from the torque-off state with +20 and +40 unit goals; the servo moved every time).

* ✅ **No speed or torque limit**: registers `0x20` (speed) and `0x22` (torque limit) accept writes but read back unchanged.
  Big jumps run at full power and can collapse a weak supply (see [02](02-hardware-and-wiring.md)). Ramp the goal in small steps.
* ✅ **Goal range**: any 16-bit goal is accepted by the register, but the horn only reaches **≈ 100 … 1279** (goals outside are
  ignored with almost no current).
* ✅ READs beyond the register table (above `0x7F`) return stale bytes from the servo's receive buffer — harmless garbage.
* ✅ Position settles ≈ **+4 units** above the goal when approached from below (goal 1000 → 1004, 984 → 988, 950 → 955).
* ✅ Unlocking (`0x2F = 0`) is needed before the ID register accepts a write ([05](05-ids-and-multi-servo.md)).

## Cheat sheet — ready-to-send bytes for ID 1

| Action | Bytes (hex) |
|---|---|
| Ping ID 1 | `FF FF 01 02 01 FB` |
| Read present position (2 bytes @0x24) | `FF FF 01 04 02 24 02 D2` |
| Read the 20-byte status block @0x18 | `FF FF 01 04 02 18 14 CC` |
| Torque on | `FF FF 01 04 03 18 01 DE` |
| Torque off | `FF FF 01 04 03 18 00 DF` |
| Goal = 689 (0x02B1, middle of the travel) | `FF FF 01 05 03 1E B1 02 25` |
| Goal = 500 (0x01F4) | `FF FF 01 05 03 1E F4 01 E3` |
| Unlock registers (lock = 0) | `FF FF 01 04 03 2F 00 C8` |
| Set ID 1 → 2 (after unlock) | `FF FF 01 04 03 03 02 F2` |
| Lock registers (lock = 1) | `FF FF 01 04 03 2F 01 C7` |
| Ping ID 2 | `FF FF 02 02 01 FA` |
| Broadcast goal = 689 (no reply) | `FF FF FE 05 03 1E B1 02 28` |
| REG_WRITE goal = 689 (stored, not executed) | `FF FF 01 05 04 1E B1 02 24` |
| ACTION — start all stored goals (broadcast, no reply) | `FF FF FE 02 05 FA` |

(Generated by `kservo.packet()`; the checksums are computed, not typed.) Send them from any serial terminal that can transmit
**hex bytes** — PuTTY cannot, which is why typing text into PuTTY never gets an answer ([09 FAQ](09-faq.md)).

## Compatibility with Dynamixel AX-12

🔶 The servo behaves like a **clone of the Robotis Dynamixel AX-12** (Protocol 1.0):

| | Dynamixel AX-12 | This servo |
|---|---|---|
| Packet | `FF FF ID LEN INST … CHK` | same ✅ |
| Baud formula | 2 000 000 / (N + 1) | same ✅ (N = 16 → 117 647) |
| Model number (reg 0x00) | 12 | **12** ✅ |
| Register addresses | torque `0x18`, goal `0x1E`, speed `0x20`, torque limit `0x22`, position `0x24`, speed `0x26`, load `0x28`, voltage `0x2A`, temperature `0x2B`, lock `0x2F` | same addresses ✅ |
| Position scale | 0.29°/unit, 0 … 1023 | **0.175°/unit**, travel 100 … 1279 |
| Defaults | status return level 2, angle limit 1023 … | differ (angle limit 3599, return delay 0 …) |
| Speed / torque-limit registers | work | **ignored** ✅ |

Generic Dynamixel 1.0 software (Dynamixel SDK, Dynamixel2Arduino, "Dynamixel Wizard") may therefore be able to talk to it at
117 647 baud — **not tested** ❓. The scale differs, so positions have to be converted. Robotis' public control-table
documentation for the AX-12 is a useful second reference for the registers in [04](04-register-map.md)
(<https://emanual.robotis.com/docs/en/dxl/ax/ax-12a/>, not fetched during this project).

## Protocols that do **not** work with this servo ✅

All of these were tried at every baud rate and every ID/address and got **no reply** — don't waste time on them:

| Protocol | Frame | Why it was a candidate |
|---|---|---|
| KPOWER **KPCD** (CDBUS/CDNET, `src dst len payload crc16`) | binary, CRC-16/MODBUS | KPOWER's own published bus protocol |
| **DS v4.01** two-wire UART-TTL servos (replies start `FF F5`) | `FF FF ID LEN INST …` | its ping request is byte-identical to ours, but its replies are different and this servo answers `FF FF` |
| LX-16A / Hiwonder | `55 55 ID LEN CMD … CHK` | very common |
| Dynamixel **2.0** | `FF FF FD 00 ID …` CRC-16 | successor of 1.0 |
| Modbus RTU | slave, function 3 | industrial servos |
| FashionStar UART | `12 4C …` | similar price class |
| ASCII `#000P1500T1000!` style | text | generic hobby bus servos |

(Script: `tools/probe.py`.) See [10](10-research-notes.md) for the whole story.
