# 04 · Register map and calibration

The servo has a **control table** of one-byte addresses. Read it with READ (`addr, count`), change it with WRITE.
16-bit registers are **little-endian**. Dumped from a real unit on 2026-12-02 (`python python/kservo.py dump 1`).
The layout is **AX-12-compatible for `0x00 – 0x2F`** 🔶 ([03](03-protocol.md#compatibility-with-dynamixel-ax-12)).

Marks: ✅ verified by reading **and** by writing/behaviour · 🔶 inferred · ❓ unknown.

## Control table

| Addr | Bytes | Name | Value found | Access | Notes |
|---|---|---|---|---|---|
| `0x00` | 2 | **Model number** | **12** | read | ✅ read. 12 is the AX-12 number |
| `0x02` | 1 | **Firmware version** | **24** (`0x18`) | read | ✅ read (the same `18` is the first telemetry byte of every WRITE reply) |
| `0x03` | 1 | **ID** | **1** | R/W | ✅ writing needs **lock = 0** first; takes effect immediately; IDs 2, 100, 250 tested. Persistence over a power cycle ❓ |
| `0x04` | 1 | **Baud rate** | **16** | read | ✅ value; 🔶 formula `2 000 000 / (N + 1)` = 117 647. **Writing was never tested** — a wrong value can make the servo unreachable |
| `0x05` | 1 | Return delay | 0 | R/W | ✅ value, writing the same value accepted; effect ❓ |
| `0x06` | 2 | CW angle limit | 0 | ❓ | ✅ value; no visible effect on the travel |
| `0x08` | 2 | CCW angle limit | **3599** (`0E 0F`) | ❓ | ✅ value; the real travel (100 … 1279) is **not** caused by it |
| `0x0B` | 1 | Temperature limit | 75 | ❓ | 🔶 °C (AX-12 convention) |
| `0x0C` / `0x0D` | 1 / 1 | Voltage limits | **65** / **33** | ❓ | 🔶 look like a 6.5 V and a 3.3 V bound, order unconfirmed |
| `0x0E` | 2 | Max torque | 1023 | ❓ | 🔶 |
| `0x10 – 0x13` | 4 | unknown | 40, 20, 1, 2 | ❓ | ❓ (region differs from the AX-12) |
| `0x18` | 1 | **Torque enable** | **0** at power-up | R/W | ✅ 1 = motor drive on, 0 = horn free. Writing a goal also turns it on |
| `0x19` | 1 | (LED in AX-12) | 0 | ❓ | ❓ |
| `0x1A – 0x1D` | 4 | (compliance margin/slope in AX-12) | 12, 12, 30, 30 | ❓ | ❓ |
| `0x1E` | 2 | **Goal position** | = position at power-up | R/W | ✅ clamped by the sensor range, see below. **A write re-arms the 10 s torque timer** |
| `0x20` | 2 | Moving speed | 0 | **ignored** | ✅ writes (30 … 1023) read back 0 and change nothing |
| `0x22` | 2 | Torque limit | 1023 | **ignored** | ✅ writes (250) read back 1023 and change nothing |
| `0x24` | 2 | **Present position** | — | read | ✅ 0.175° per unit, see calibration |
| `0x26` | 2 | Present speed | 0 at rest; up to ~200 while moving | read | ✅ rises and falls with the motion (e.g. 9, 19, 58, 195, 136, 107, 97, 78, 19, 0); units ❓ |
| `0x28` | 2 | Present load | 0 … 2 at rest; 40 … 80 slow moves; up to ≈ 1500 at a hard start | read | ✅ probably **mA** ❓ |
| `0x2A` | 1 | **Present voltage** | 46 … 47 on USB | read | ✅ × 0.1 V (the servo sees the supply *after* its input diode) |
| `0x2B` | 1 | **Present temperature** | 31 … 37 | read | ✅ °C (room temperature, light use) |
| `0x2C` | 1 | Registered | 0 | read | ✅ stays 0 even after REG_WRITE (meaning ❓) |
| `0x2E` | 1 | Moving | 0 | read | ✅ **stays 0 during moves** — not a usable "moving" flag |
| `0x2F` | 1 | **Lock** | **1** at power-up | R/W | ✅ while 1 the **ID register ignores writes** (silently!). 0 unlocks. Probably protects the whole configuration area ❓ |
| `0x30 – 0x7F` | — | diagnostics / unknown | — | read | ❓ values such as `0x33`, `0x37`–`0x4E` change constantly (raw ADC / internal counters) |
| `0x80 – 0xFF` | — | **not a register table** | — | — | ✅ reading returns stale bytes of the servo's receive buffer |

### The 20-byte status block (one read, everything live)

`READ 0x18, 20` returns:

| Byte | Register | Byte | Register |
|---|---|---|---|
| 0 | `0x18` torque | 12–13 | `0x24` present position |
| 1 | `0x19` | 14–15 | `0x26` present speed |
| 2–5 | `0x1A–0x1D` | 16–17 | `0x28` present load |
| 6–7 | `0x1E` goal | 18 | `0x2A` voltage × 0.1 V |
| 8–9 | `0x20` | 19 | `0x2B` temperature °C |
| 10–11 | `0x22` | | |

`kservo.py` / the Arduino sketch use exactly this block for `status`.

### Raw dump (the tested unit right after power-up, torque off)

```
00: 0c 00 18 01 10 00 00 00 0f 0e 00 4b 41 21 ff 03
10: 28 14 01 02 00 00 00 00 00 00 0c 0c 1e 1e c8 00
20: 00 00 ff 03 c9 00 09 00 00 00 2f 20 00 00 00 01
30: 00 00 ff 5c 00 00 00 13 02 d9 06 11 03 03 00 00
40: 00 00 00 00 00 04 01 b1 09 0f 03 00 00 00 00 80
50: 06 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
60: 00 00 00 00 00 08 00 00 00 0c 00 0c 68 01 f0 00
70: 00 00 00 00 00 00 00 be 02 00 00 00 00 ff da 4b
```
Read it as: model `0c 00` = 12 · firmware `18` = 24 · ID `01` · baud `10` = 16 · CW limit `00 00` · CCW limit `0f 0e` = 3599 ·
temperature limit `4b` = 75 · `41 21` = 65, 33 · max torque `ff 03` = 1023 · goal `c8 00` = 200 · torque limit `ff 03` ·
position `c9 00` = 201 · voltage `2f` = 4.7 V · temperature `20` = 32 °C · lock `01`.

## Position calibration

✅ The position register counts in units; the angle was measured with a camera looking along the shaft (an Orbbec Astra RGB
camera at 10 fps; the highlight on the horn tip was tracked and its arc fitted with a circle, 1.3 px rms). The servo was
held at six positions up and then back down, 3 s each:

| Commanded | Read back | Horn angle (median of 17 frames) |
|---|---|---|
| 689 | 690 | −5.0° |
| 789 | 790 | 11.7° |
| 889 | 889 | 28.8° |
| 989 | 989 | 47.0° |
| 1089 | 1087 / 1090 | 64.9° / 65.1° |
| down again 989 / 889 / 789 / 689 | | 46.9° / 28.9° / 11.7° / −5.1° |

![Position register vs measured horn angle](images/chart-position-vs-angle.svg)

* **angle = 0.1754 °/unit × position − 126.4**, rms error 0.5°. Up and down runs coincide: no visible backlash/hysteresis.
* 360 / 2048 = 0.1758 °/unit is the likely design value (2048 units per turn) 🔶.
* So **50° = 285 units**, 10° = 57 units, 1° = 5.7 units.
* The first camera estimate used 0.1°/unit and was wrong by 75 % — never trust the unit, calibrate it.

![Tracked horn-tip arc (yellow) and its fitted circle](images/calibration-arc-overlay.jpg)

![The camera's view of the servo during calibration](images/photo-camera-view.jpg)

### Travel

✅ Measured by slow approach to both ends:

| | Position | Angle (from the fit) |
|---|---|---|
| Lower end | **≈ 100** (goal 75 → servo stops at 99–100) | −109° |
| Upper end | **≈ 1279** (goal up to 1320 → servo stays at 1279–1280) | +98° |
| Total | 1179 units | **≈ 207°** |
| Middle | 689 | 0° (the angle scale used by `kservo.py`, "degrees from the middle") |

At both ends the motor current stays almost zero (load 2–12) although the goal is far beyond: the servo limits itself
(electronic end of the sensor range or a soft stop) — it does **not** push against a hard stop 🔶. The seller's text says the
brass versions have "about 180°" and steel versions "360° without limit": **this unit has ≈ 207°**, so treat the seller's numbers
as approximate and measure your own ([11 → T3](11-test-log.md#t3--measure-the-travel-of-your-variant)).

## Accuracy and dynamics ✅

* **Steady-state error**: the horn settles **+4 to +5 units (≈ 0.8°)** above the goal when approaching from below
  (950 → 955, 984 → 988, 1000 → 1004). The position register reflects the *actual* position, so read it if you care.
* **Repeatability**: the end positions of a 50° sweep repeated within ±1–2 units over 500+ cycles.
* **Step response** (goal 950 → 1000 at full power on USB 5 V): reaches the goal in ≈ 90 ms, settles at 1004:

![Step response: position](images/chart-step-position.svg)

* A 30-unit step takes ≈ 85 ms (peak speed register ≈ 195). Steps of **≥ 60–80 units** at full power are **aborted** on
  a USB supply ([08](08-diagnosis.md#the-servo-stops-halfway--goes-back--shows-torque-off)).
