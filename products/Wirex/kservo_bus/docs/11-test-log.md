# 11 · Test log and open tests

Every ✅ in this repository comes from one of the runs below. **Setup**: one servo (brass spline, ID 1), CH340 USB-TTL adapter
(3.3 V logic) on Windows 11, servo powered from the adapter's USB 5 V (`4.6 V` at the servo), Python 3.12 / pyserial 3.5,
serial 117 647 baud 8N1; position measured by a camera (Orbbec Astra RGB, OpenCV, 10 fps). Scripts: `tools/probe.py`,
`python/kservo.py`. Raw outputs are summarised here; times are 2026-12-02 unless noted.

## Completed runs

### R1 · Protocol detection (12-01 / 12-02)
`probe.py all` — 8 protocol families × baud rates × IDs/addresses, read-only. Evening of 12-01: all silent. After the connector was
re-plugged on 12-02: **ping `FF FF 01 02 01 FB` → `FF FF 01 02 00 FC`** at 115 200 and 117 647 baud; nothing else answered ([10](10-research-notes.md)).
300 pings in a row at each of the two baud rates: **300/300** answered.

### R2 · Odd and malformed packets
| Sent | Reply |
|---|---|
| ping, bad checksum / unknown instruction `0x07` and `0x10` / LEN says 1 | empty OK `FF FF 01 02 00 FC` |
| READ with bad checksum | **empty OK** (no data) |
| WRITE goal with bad checksum / with LEN too small | **not executed**, reply empty OK |
| ping with LEN = 3 but 2 bytes present (incomplete) | silence; next packet 150 ms later worked |
| READ 0 bytes / 1 byte / 2 bytes @0x24 | empty OK / 1 data byte (`42`) / 2 data bytes (`41 03`) |
| READ 64 bytes @0x00 | 64 bytes |
| READ 2 bytes @0xFF | 2 stale bytes (`ff 01`) |
| request to ID 2 (absent), ID 0, broadcast `FE` | silence |
| two pings in one write / 3 garbage bytes before a ping | two replies / one reply |

### R3 · Timing
Ping round trip (500 samples, CH340, Windows): min 4.05 ms, **median 4.42 ms**, p95 4.60 ms, max 4.69 ms. 16-byte READ: 5.7–6.0 ms.
WRITE goal 4.7–5.2 ms; ID write 5.1 ms (the same as a RAM write: no visible flash delay).

### R4 · Baud tolerance (50 pings each)
100 000: 0 · 110 000: 0 · 112 000 (−4.8 %): 0 · 113 500 (−3.5 %): 0 · **115 200 (−2.1 %): 50** · **117 647: 50** · **120 000 (+2.0 %): 50** ·
122 000 (+3.7 %): 11 · 124 000: 0 · 128 000: 0.

### R5 · The 10-second torque timer
Torque on, **no traffic** for 1, 2, 4, 8 s → still on; 16 s → off. Bisect: 9 s on, **10 s off**. What resets it (18 s runs, one packet every 2 s):

| Traffic | Torque after 18 s |
|---|---|
| ping ID 1 · ping ID 2 (absent) · broadcast ping · ping with bad checksum · read to ID 2 · **read from ID 1** | **off** |
| WRITE torque = 1 (same value) · WRITE goal = present · WRITE goal alternating ±1 | **on** |
| broadcast WRITE of the goal · SYNC_WRITE with the servo's ID (14 s) | **on** |
| SYNC_WRITE listing only an absent ID · REG_WRITE without ACTION (14 s) | **off** |

### R6 · Changing the ID
Start: lock `1`, ID `1`. `WRITE 0x03 = 2` with the lock at 1 → reply OK, **ID unchanged**. `WRITE 0x2F = 0` → lock `0`; `WRITE 0x03 = 2` → **ID 2
immediately** (reply carried the old ID 1). Then 100 and 250 the same way. Restored to 1; lock restored to 1. Final `scan`: `[1]`. The
`kservo.py set-id 1 2` / `set-id 2 1` round trip was repeated through the CLI. Write reply bytes: `FF FF 01 07 00 18 20 2E 00 00 91`
(`18` constant, `20` = 32 °C, `2E` = 4.6 V).

### R7 · Multi-servo commands (30-unit steps)
* goal write with torque **off** → torque **on**, servo moves (✅ auto-enable);
* **REG_WRITE** `goal 980`: goal stayed 950; broadcast **ACTION** → goal 980, servo moved; no reply to ACTION;
* **SYNC_WRITE** `FF FF FE 07 83 1E 02 01 D4 03 7F` → goal 980; two-entry list `… 02 D4 03 01 CA 03` (ID 2 → 980, ID 1 → 970) → servo ID 1 took **970**;
* **broadcast WRITE** `FF FF FE 05 03 1E D4 03 04` → goal 980; no reply.

### R8 · Speed and torque-limit registers
Writes of `0x20 = 30, 60, 120, 250, 500, 1023` read back **0** every time; `0x22 = 250` read back **1023**; no change in motion. → ignored.

### R9 · Step response and failures (USB supply)
50-unit step (950 → 1000): position 952, 955, 960, 955, 967, 971, 978, 985, 991, 996, **1000 at ≈ 90 ms**, settled **1004**; load peaked at
**1204**; supply reading fell to **3.3 V** and spiked to **6.8 V**. 30-unit step: done in ≈ 85 ms, load peak 514, supply 3.4 V …
6.3 V. **80- and 100-unit steps**: no reply for ≈ 130 ms, then goal = position ≈ the old position, torque 0 — the move is aborted ([08](08-diagnosis.md)).
Earlier, a 500-unit jump made the USB adapter re-enumerate.

### R10 · Travel
Slow approach (3 units / 50 ms): downwards the servo stopped at **99–100** with load 6–12 while the goal went down to 75; upwards at **1279–1280**
with load 2 while the goal went up to 1320 (register read back 1320). → travel **100 … 1279**.

### R11 · Camera calibration
See [04](04-register-map.md#position-calibration): **0.1754°/unit**, rms 0.5°, no hysteresis; first (wrong) assumption was 0.1°/unit.

### R12 · Endurance
Sweeps back and forth: 528 cycles of ≈ 88° (31 min), 43 cycles of 55°, 390+ cycles of 50° (until the host process was killed): **no resets, no
errors**; end positions repeat within ±1–2 units; minimum supply reading 3.5 V; temperature 31–37 °C.

### R12b · Torque switch-on from the off state
Torque off (`release`), then one goal write of +20 and, separately, +40 units: **plain WRITE, broadcast WRITE, SYNC_WRITE `[ID 1]` and REG_WRITE +
ACTION** each gave `torque 1`, goal = requested, and the horn followed (e.g. 696 → 716 goal → 718).

### R12c · Library scan and sweep example
`kservo.py scan` (batched pings): **0.98 s** per scan of 1…250, **40/40** correct; a servo set to **ID 200** was found, then restored. The naive
loop (one ping and one timeout per ID) took 7.9 s on Windows. `examples/02_sweep_demo.py` replayed step by step: the servo followed ±25°
(−24.4° … +24.2°) with one SYNC_WRITE per 40 ms; killed mid-run it stayed at −18.8° with torque on (then released itself).

### R13 · Python and Arduino code
`kservo.py selftest` passes; every CLI command was run on the servo (`scan`, `info`, `dump`, `move`, `set-id` round trip, `sync`, `sweep`).
`tests/host_test.cpp` passes against the real bytes. The Arduino sketch compiles for UNO, Nano, Mega 2560, Leonardo and ESP32 ([07](07-arduino.md)).

---

# Open tests — please run these and write the result down

Copy the table row into your notes, with the date, the servo (label code, spline colour), your adapter/board and supply.

## T1 · Logic level of the servo TX wire
**Why**: decides whether 3.3 V boards need a divider on the servo→board line and whether 5 V boards need one on the other line
([02](02-hardware-and-wiring.md)). **How**: servo powered from its supply, bus idle (nothing sending), multimeter in DC volts:
black probe on the servo's black wire, red probe on the **white** wire; repeat on the **yellow** wire. **Expected**: ≈ 3.3 V or ≈ 4.5–5 V.
| Date | Supply V (red–black) | White wire idle V | Yellow wire idle V | Notes |
|---|---|---|---|---|
| | | | | |

## T2 · Does a changed ID survive a power cycle?
**Why**: decides whether the ID must be set once or at every start. **How**: `python python/kservo.py set-id 1 2`, confirm `scan` shows `[2]`, then
**unplug the servo's red wire for 5 s and plug it in again**, `scan`. **Expected**: `[2]` (persistent) or `[1]` (RAM only → also see whether
the lock is 1 again). Then restore with `set-id 2 1` (or `set-id 1 …` as needed).
| Date | After power cycle: IDs found | Lock register after (`info`) | Notes |
|---|---|---|---|
| | | | |

## T3 · Measure the travel of your variant
**How** (safe, slow — the raw `write` bypasses the library's 100…1279 clamp):
```python
import time
from kservo import Bus
with Bus() as bus:
    goal = bus.position(1)
    bus.goto(1, goal)                                  # hold here first
    while True:
        goal -= 3                                      # use += 3 for the other direction
        bus.write(1, 0x1E, [goal & 255, goal >> 8])
        time.sleep(0.05)
        s = bus.status(1)
        print(goal, s["pos"], s["load"])
        if abs(goal - s["pos"]) > 22 or goal <= 0 or goal >= 3000:    # stopped following: that is the end
            break
    bus.release(1)
```
Note the last `pos` at each end, whether the **load** rises (hard stop) or stays ≈ 0 (soft stop). Alternative without moving anything:
torque off, turn the horn by hand to both ends and read the position each time (`python python/kservo.py info 1`).
| Date | Spline (brass/steel) | Lower end | Upper end | Total ° (×0.1754) | Soft stop or hard stop? |
|---|---|---|---|---|---|
| | | | | | |

## T4 · Two servos on one bus
**How**: set the IDs 1 and 2 one at a time ([05](05-ids-and-multi-servo.md)), wire as in the diode diagram, **supply on, motors idle**, `scan`.
**Expected**: `servos found at ID: [1, 2]`. Then `move 1 …` and `move 2 …` individually; then `sync 1=500 2=900`. Without the
diodes (white wires tied directly) the result is unknown — **do not try it on a servo you care about**.
| Date | Wiring (diodes / pull-up V) | Scan result | Move 1 | Move 2 | Sync | Notes |
|---|---|---|---|---|---|---|
| | | | | | | |

## T5 · Stall current and supply sizing
**How**: bench supply with current display at 5 V, current limit 3 A; hold the horn with torque on at the middle position *briefly*
(≤ 1 s); read the current. **Why**: sizing the supply for N servos. Expected 1–3 A (KPOWER M0600 lists 2.8 A at 6 V 🔶).
| Date | Supply V | Idle mA | Moving mA | Stall A (≤ 1 s) | Notes |
|---|---|---|---|---|---|
| | | | | | |

## T6 · Baud-register write (advanced, risky)
Only if you need another baud rate. Plan the recovery first: run `tools/probe.py all` against the new rate. Write register `0x04`
with `N = 2 000 000 / baud − 1` (N = 1 → 1 Mbaud) **only** if lock is 0 and you can set the same rate on your adapter; check whether it
applies immediately or after a power cycle. **Do not** test `RESET` (instruction `0x06`).

## T7 · Dynamixel tools
Try Dynamixel Wizard / SDK (Protocol 1.0, 117 647 baud, ID 1): does it find "AX-12" (model 12)? Does reading position work? Report the position scale.

## T8 · The steel-gear (360°) variant
Repeat T3; check whether the position wraps, whether there is a continuous-rotation mode, and the behaviour at the ends.

## T9 · Arduino on real hardware
Upload `KServoBus` to your board ([07](07-arduino.md)); run `scan`, `status 1`, `deg 1 -30`, `setid`, `sweep 1`. Note timeouts on UNO/Nano (SoftwareSerial).
| Date | Board | Wiring (level shifting) | scan | move | sweep | Problems |
|---|---|---|---|---|---|---|
| | | | | | | |

## T10 · Longer cables and noise
Scan and 1000 pings at 1 m, 3 m, 10 m; count failures. Optionally add a 4.7 kΩ pull-up and twist the signal with ground.

## T11 · Supply voltage range
With a bench supply: 4.5, 5.0, 5.5, 6.0 V — speed of a 30-unit step, temperature, any errors. Stop at the first sign of trouble. Never exceed 6.5 V.

## T12 · Photos
Clear photos requested in [`images/README.md`](../images/README.md): wire exit, PCB top and bottom, label close-ups, the output
spline, each variant side by side.
