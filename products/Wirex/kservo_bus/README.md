# KPOWER-style waterproof serial bus servo — the missing manual

Everything needed to use the **60 g, 5 V, waterproof, all-metal-gear, 4-wire serial bus servo** that is sold on Taobao as
*库存拆机 串口总线舵机* ("stock, machine-disassembled serial bus servo") and carries a **KPOWER** label — a servo that comes
**with no documentation at all**. The protocol, the register map, ID assignment, multi-servo wiring, the power problems and
their fixes were all worked out on a real unit (December 2026). Nobody should have to research this from scratch again.

> It is a **servo** (DC motor + metal gearbox + position sensor + microcontroller), not a stepper motor.

![The servo](docs/images/fig-servo-overview.jpg)

## 30-second summary

| | |
|---|---|
| Wires | **black** GND · **red** +5 V · **white** = servo TX → your RX · **yellow** = servo RX ← your TX (crossed, common ground) |
| Serial | **117 647 baud** (115 200 also works), 8N1, logic level probably 3.3 V (measure it, see [02](docs/02-hardware-and-wiring.md)) |
| Protocol | Dynamixel-1.0 / AX-12 style packets `FF FF ID LEN INST PARAMS CHK`, factory **ID 1** |
| Position | goal register `0x1E`, present `0x24`, 16-bit little-endian, **1 unit = 0.175°**, travel ≈ **207°** (100 … 1279) |
| Several servos | give each a unique ID **one at a time** (unlock register `0x2F`, write ID register `0x03`), then wire them as in [05](docs/05-ids-and-multi-servo.md) |
| Power | needs a **real 5 V ≥ 2 A supply** — USB power collapses on big moves. No speed setting exists: move in small steps |
| Safety timer | torque switches itself **off ~10 s after the last WRITE** — re-send the goal at least every 5 s to hold a position |

## Start here

| Document | What is in it |
|---|---|
| [00 Quick start](docs/00-quick-start.md) | wire it, scan it, move it — 10 minutes |
| [01 Overview](docs/01-overview.md) | what the servo is, specifications, variants, photos |
| [02 Hardware and wiring](docs/02-hardware-and-wiring.md) | pinout, USB-TTL adapters, logic levels, power, diagrams |
| [03 Protocol](docs/03-protocol.md) | packet format, instructions, quirks, timing, hex cheat sheet |
| [04 Register map](docs/04-register-map.md) | every register we understand, calibration, raw dump |
| [05 IDs and multi-servo](docs/05-ids-and-multi-servo.md) | **set IDs, connect many servos to one RX/TX pair**, sync moves |
| [06 Python](docs/06-python.md) | `kservo.py` library, command line, examples |
| [07 Arduino](docs/07-arduino.md) | sketch for any Arduino-compatible board, wiring per board |
| [08 Diagnosis](docs/08-diagnosis.md) | "nothing answers", brown-outs, wrong baud … symptom → cause → fix |
| [09 FAQ](docs/09-faq.md) | the questions everyone asks |
| [10 Research notes](docs/10-research-notes.md) | how it was identified, sources, dead ends, message to the seller |
| [11 Test log](docs/11-test-log.md) | raw measurements and the **open tests you can still run** |
| [12 Image gallery](docs/12-image-gallery.md) | every photo with the Chinese captions translated |

The same content as one printable file: **[KPOWER-Serial-Servo-Guide.pdf](KPOWER-Serial-Servo-Guide.pdf)**.

## Reading the status marks

Every claim in the documentation carries one of these:

* ✅ **verified** — measured on the real servo (date and method in [11](docs/11-test-log.md))
* 🔶 **inferred** — from photos, the seller's listing or a closely related KPOWER firmware; plausible but not proven
* ❓ **unknown / not tested** — listed as open tests in [11](docs/11-test-log.md)

## Repository layout

```
README.md                      this file
KPOWER-Serial-Servo-Guide.pdf  all documents in one PDF
docs/                          the documentation (Markdown) and docs/images
python/kservo.py               driver + command line tool (needs pyserial)
python/examples/               three short sample scripts
arduino/KServoBus/             Arduino sketch (works on any Arduino-compatible board) + protocol header
tools/probe.py                 "which protocol / baud does my servo speak?" auto-detector
tools/make_*.py, build_pdf.py  rebuild figures, charts and the PDF (check_links.py checks every link)
tools/pio/platformio.ini       compile-check of the sketch for several boards
tests/host_test.cpp            tests the Arduino protocol code on a PC against bytes captured from the real servo
images/                        the original photos and screenshots (raw)
```

## Quick commands

```powershell
pip install pyserial
python python/kservo.py scan                 # find servos            -> servos found at ID: [1]
python python/kservo.py info 1               # model, firmware, ID, baud, live status
python python/kservo.py move 1 0 --deg       # smooth move to the middle of the travel
python python/kservo.py sweep 1 --span 50    # swing 50° back and forth until Ctrl-C
python python/kservo.py set-id 1 2           # change the ID (connect ONE servo only)
python python/kservo.py selftest             # offline checks, no hardware needed
```

## Status of this project

Tested on **one** servo with a CH340 USB-TTL adapter on Windows 11. The Arduino sketch is compile-tested for AVR boards
(UNO, Nano, Mega, Leonardo) and its protocol code is tested on a PC against real bytes, but it has **not yet run on real
Arduino hardware**. Multi-servo wiring with the diode network is documented but **not yet tried with two servos**; whether
a changed ID survives a power cycle is **not yet verified**. Both are the first items in the open-tests checklist
([11](docs/11-test-log.md)) — please report results.

Photos in `images/` are low-resolution seller photos; clear photos can be dropped in under the same names in
`docs/images/` (see [images/README.md](images/README.md)) and the PDF rebuilt with `python tools/build_pdf.py`.
