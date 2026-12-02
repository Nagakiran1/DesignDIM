# 07 · Arduino (any board)

`arduino/KServoBus/KServoBus.ino` + `KServoProto.h` talk to one or many servos from **any Arduino-compatible board** and give you a
Serial-Monitor console (`scan`, `move`, `setid`, `sweep` …). The protocol code is in `KServoProto.h`, which has **no Arduino
dependencies** and is unit-tested on a PC against bytes captured from the real servo.

> **Status**: compile-tested for UNO, Nano, Mega 2560, Leonardo and ESP32; protocol code tested on a PC ✅.
> **Not yet run on real Arduino hardware** ❓ — please report your result ([11 → T9](11-test-log.md#t9--arduino-on-real-hardware)).

## Which serial port does it use?

The servo needs a UART at 117 647 baud. The sketch picks one automatically:

| Board family | Servo port | Servo **white** wire → board RX | Servo **yellow** wire ← board TX | Compile-tested |
|---|---|---|---|---|
| **UNO, Nano, Pro Mini (ATmega328P)** — one UART, used by USB | `SoftwareSerial` | **D10** | **D11** | ✅ UNO, Nano |
| **Mega 2560** | `Serial1` | **19** (RX1) | **18** (TX1) | ✅ |
| **Leonardo, Micro (ATmega32U4)** | `Serial1` | **0** (RX) | **1** (TX) | ✅ Leonardo |
| **ESP32** | `Serial1` remapped | **GPIO16** | **GPIO17** | ✅ |
| Raspberry Pi **Pico / RP2040** (arduino-pico) | `Serial1` = UART0 | GP1 | GP0 | ❓ not compiled |
| **SAMD21** (Zero, MKR) | `Serial1` | Zero: D0 · MKR: D13 | Zero: D1 · MKR: D14 | ❓ |
| **STM32** (Blue Pill, STM32duino) | `Serial1` | PA10 | PA9 | ❓ |
| **Teensy** | `Serial1` | pin 0 | pin 1 | ❓ |

(Typical default pins; check your board's pinout. Change the pins with `SERVO_RX_PIN`, `SERVO_TX_PIN`, `ESP32_RX_PIN`,
`ESP32_TX_PIN` at the top of the sketch. The USB console always uses `Serial` at 115 200 baud.)

**Why not the UNO's pins 0/1?** They belong to the USB-serial chip; the Serial Monitor and the sketch upload would collide with the
servo. `SoftwareSerial` on D10/D11 keeps both worlds apart. **Caveat** ❓: SoftwareSerial at 115 200 baud on a 16 MHz AVR is at the
edge of what it can do; if you see timeouts on a UNO/Nano use a Mega/Leonardo/ESP32, or move the servo to the hardware UART
and give up the console.

## Wiring

* **Common ground** between board, servo and supply. **Servo power from its own 5 V supply** (≥ 2 A), 470–1000 µF at the servo
  ([02](02-hardware-and-wiring.md)). **Never** from the Arduino's 5 V pin.
* **5 V boards** (UNO/Nano/Mega/Leonardo): **1 kΩ + 2 kΩ divider** between the board's TX and the yellow wire (see
  [02](02-hardware-and-wiring.md#logic-level-the-one-big-unknown)); the white wire may go straight to RX.
* **3.3 V boards** (ESP32, RP2040 …): direct; measure the white wire's idle voltage first ([11 → T1](11-test-log.md#t1--logic-level-of-the-servo-tx-wire)).

```
   UNO / Nano                                     servo
   D11 (TX) ----[ 1 kΩ ]----+------------------- yellow
                            |
                         [ 2 kΩ ]
                            |
   GND ---------------------+--------------+---- black ---- supply GND
   D10 (RX) <---------------------------------- white
                                      supply +5 V ---- red      (470-1000 µF across red/black)
```

## Upload and use

1. Install the Arduino IDE 2.x (or `arduino-cli`). Open `arduino/KServoBus/KServoBus.ino` — keep the folder name, it contains `KServoProto.h`.
2. Select your board and port, **Upload**.
3. Open the Serial Monitor: **115200 baud**, line ending **Newline** (or "Both NL & CR").
4. Type commands:

| Command | Effect |
|---|---|
| `help` | list the commands |
| `scan [first last]` | ping IDs (default 1 … 250, ≈ 3 s), print the status of every servo found |
| `ping ID` · `status ID` · `pos ID` | presence · live status (torque, goal, position and degrees, load, volts, °C) |
| `move ID POS` | **smooth** move to POS (100 … 1279) and keep holding (goal re-sent every 3 s) |
| `deg ID DEG` | smooth move to DEG degrees from the middle (about −100 … +100) |
| `torque ID 0\|1` · `release ID` | torque off/on · hold the current position and torque off |
| `setid OLD NEW` | change an ID (unlock → write → ping the new ID → relock). **Connect ONE servo when OLD = 1** |
| `sync ID POS [ID POS …]` | move several servos at once (SYNC_WRITE, up to 10) |
| `sweep ID [span_deg]` | swing back and forth (default 50°), any character stops and releases |

A session:
```
> scan
ID 1  torque off  goal 799  pos 799 (19.3 deg)  load 0  4.6 V  32 C
1 servo(s) found
> deg 1 -40
ok
> setid 1 2
ID changed (power-cycle persistence: see docs/05)
> sync 1 500 2 900
sent
```

## Using the protocol in your own sketch

Copy `KServoProto.h` next to your sketch and `#include "KServoProto.h"`. It provides:

```cpp
kservo::build(out, id, inst, params, n)              // -> frame length; out needs n + 6 bytes
kservo::buildSyncGoals(out, ids, goals, count)       // SYNC_WRITE of the goal register (<= 10 servos)
kservo::checksum(p, n)                               // ~sum, p points at the ID byte
kservo::Parser parser; kservo::Reply reply;          // parser.feed(byte, reply) is true when a valid reply is complete
kservo::clampPos(pos)                                // limits a goal to 100 ... 1279
```
and the sketch shows the rest: `xfer()` (send, wait up to 12 ms, parse, retry), `readReg()`, `writeReg()`, `setGoal()`,
`setTorque()`, `setId()`, `smoothMove()`. Remember:

* **ramp** your goals (≤ 12 units per 40 ms) unless the supply is stiff;
* **re-send** goals every few seconds (10 s torque timer);
* **read back** anything important — a reply does not prove a write was executed ([03](03-protocol.md)).

## Resource use (from the compile check)

| Board | RAM | Flash |
|---|---|---|
| UNO / Nano | 589 B of 2 KB (28.8 %) | 10 894 B (33.8 % of 32 KB) |
| Mega 2560 | 629 B of 8 KB | 9 830 B |
| Leonardo | 612 B of 2.5 KB | 12 142 B |
| ESP32 | 23 424 B of 320 KB | 289 945 B |

## Tests you can run

```powershell
# 1. protocol code on the PC, against real servo bytes (any C++ compiler; or: pip install ziglang)
g++ -std=c++11 -I arduino/KServoBus tests/host_test.cpp -o host_test && ./host_test      # -> all host tests passed
python -m ziglang c++ -std=c++11 -I arduino\KServoBus tests\host_test.cpp -o host_test.exe

# 2. compile for several boards without hardware
pip install platformio
pio run -d tools/pio                 # uno, nano, mega, leonardo, esp32 (downloads toolchains once)
```
`tests/host_test.cpp` checks the frames (`PING`, `READ`, `ACTION`, two `SYNC_WRITE` frames), the parser (split packets, garbage
in front, corrupt checksum, back-to-back packets, implausible lengths, the 34-byte maximum reply) with byte sequences captured
from the real servo.
