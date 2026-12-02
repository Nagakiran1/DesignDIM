# 00 · Quick start (10 minutes)

## What you need

| Item | Notes |
|---|---|
| The servo | four wires: black, red, white, yellow |
| USB-TTL adapter with **3.3 V** logic | CH340, CP2102, FTDI … The one used here is a CH340 board with the jumper on **3V3** ([photo](02-hardware-and-wiring.md)) |
| **5 V power supply, ≥ 2 A** | plus a 470–1000 µF capacitor. The adapter's own USB 5 V pin is enough for tiny moves only |
| 4 jumper wires, a PC with Python 3.8+ | `pip install pyserial` |

## 1 · Wire it

```
   USB-TTL adapter (3.3 V logic)                                Servo
   +-----------------------------+
   | GND  ---------------------------------+------------------- black   GND
   | RXD  <--------------------------------------------------- white   servo TX
   | TXD  ---------------------------------------------------> yellow  servo RX
   | 5V   (leave unconnected when you use a separate supply)
   +-----------------------------+
                                              5 V supply
                                         +  ------------------- red     +5 V   (470-1000 uF across red/black)
                                         -  ----+-------------- black   GND  (same GND as the adapter!)
```

* **TX and RX are crossed**: the servo's *TX* (white) goes to the adapter's *RXD*; the servo's *RX* (yellow) goes to the adapter's *TXD*.
* **All grounds connected together** (servo, supply, adapter). No common ground = no communication.
* For a first test you may take +5 V from the adapter's `5V` pin (red wire), but only tiny moves will work on USB power
  ([why](08-diagnosis.md)).

## 2 · Install

```powershell
pip install pyserial
```
The CH340 adapter needs the WCH driver on older Windows; Windows 10/11 usually installs it automatically and the adapter
appears as `USB-SERIAL CH340 (COMx)` in Device Manager.

## 3 · Talk to it

```powershell
python python/kservo.py ports          # COM3  1A86:7523  USB-SERIAL CH340 (COM3)
python python/kservo.py scan           # servos found at ID: [1]
python python/kservo.py info 1         # model 12, firmware 24, ID 1, baud register 16 (= 117647 baud) ...
python python/kservo.py move 1 0 --deg # smooth move to the middle of the travel (torque switches on)
python python/kservo.py move 1 -40 --deg --release
python python/kservo.py sweep 1 --span 50    # swing 50 degrees back and forth; Ctrl-C stops and releases
```
If you have several ports, add `--port COM5`. All commands are described in [06](06-python.md).

What a healthy `scan` looks like:
```
servos found at ID: [1]
  ID   1  pos  799 ( +19.3 deg)  4.6 V  32 C  torque off
```
`4.6 V` is normal on USB power (5 V minus a protection diode); `torque off` means the horn turns freely until you
command a move.

## 4 · Arduino instead of a PC

1. Open `arduino/KServoBus/KServoBus.ino` in the Arduino IDE (the folder must keep its name; it contains `KServoProto.h`).
2. Wire the servo to the board as in [07](07-arduino.md) (UNO/Nano: white → D10, yellow ← D11 through a 1 kΩ + 2 kΩ divider; Mega: RX1/TX1; ESP32: GPIO16/17).
3. Upload, open the Serial Monitor at **115200 baud**, line ending **Newline**, and type `scan`, then `move 1 689`, `sweep 1`.

## 5 · It does not answer?

Work through [08 Diagnosis](08-diagnosis.md), or run the auto-detector which tries every protocol and baud rate:

```powershell
python tools/probe.py all        # about 2.5 minutes, read-only, moves nothing
```
The two most common causes found so far: a **loose contact** in the dupont sockets on the small servo plug (the servo
started answering only after being re-plugged) and **TX/RX not crossed**.

## 6 · Next

* Several servos on one RX/TX pair → [05 IDs and multi-servo](05-ids-and-multi-servo.md)
* Your own code → [03 Protocol](03-protocol.md) has a hex cheat sheet; [06](06-python.md) shows a 15-line program without the library
* The servo drops torque after ~10 s of silence — see [03](03-protocol.md#the-10-second-torque-timer)
