# 02 · Hardware and wiring

## The four wires ✅

![Wire colours: black negative, red positive, white TX, yellow RX](images/fig-wire-colours.jpg)

*Seller's photo: 黑色负极 红色正极 白色TX 黄色RX = black negative, red positive, white TX, yellow RX.*

| Wire | Function | Connect to |
|---|---|---|
| **black** | GND | supply GND **and** adapter/Arduino GND |
| **red** | +5 V | 5 V supply (≥ 2 A), **not** the Arduino's 5 V pin |
| **white** | servo **TX** (the servo transmits here) | your **RX** pin |
| **yellow** | servo **RX** (the servo listens here) | your **TX** pin |

TX and RX are **crossed**, exactly like any UART. Verified: with white → adapter RXD and yellow → adapter TXD the servo answers
every packet (300/300 pings).

### Connector

Most units arrive with bare wires or with a **small red 4-pin plug** that is glued on and often broken (the seller notes the red
plug housings "mostly fell off"). The tested unit has the red plug and the author connected it with four dupont sockets:

![Dupont sockets pushed onto the servo's red plug](images/photo-dupont-to-servo-plug.jpg)

The pins of that plug are very close together; the sockets are a **loose fit**. Loose contact was the most likely cause of the
only unexplained failure so far: on day 1 nothing answered, after the author re-plugged the connector it answered
immediately ([08](08-diagnosis.md)). For permanent use **solder** the wires or use a proper 4-pin connector, and put heat-shrink
over the joints.

## The USB-TTL adapter used for all tests ✅

![CH340 USB TO TTL adapter, header GND RXD TXD 3V3 VCC 5V](images/photo-usb-ttl-adapter.jpg)

* Chip **CH340** (USB ID `1A86:7523`, Windows name `USB-SERIAL CH340 (COMx)`, service `CH341SER`).
* Header, left to right: `GND  RXD  TXD  3V3  VCC  5V`. The **yellow jumper bridges 3V3 and VCC**, i.e. the data pins run at
  **3.3 V** logic (move it to 5V for 5 V logic — **not** recommended for this servo, see below).
* The photo shows the servo's red wire on the `5V` pin: that is USB power, which is **too weak** for anything but tiny moves.
* `RXD` receives (connect the servo's white wire), `TXD` transmits (connect the yellow wire). Names are from the adapter's
  point of view.

Any 3.3 V UART adapter works the same way (CP2102, FT232 …) — baud rates around 117 kbaud are no problem for them. Round-trip
time through the CH340 on Windows was **4.4 ms** per packet pair ([11](11-test-log.md)); the wire time itself is only ≈ 1 ms.

## Logic level: the one big unknown

❓ The seller does not say whether the servo's UART is 3.3 V or 5 V, and the photos show a 32-bit MCU, a Schottky diode `SK34A` (D1)
in the supply path and no visible level shifter. Facts:

* ✅ **3.3 V from the adapter works** perfectly (the servo's RX accepts 3.3 V; 100 % reliable).
* ❓ The **voltage on the white wire** (servo TX) is not known: either ≈ 3.3 V or the servo's own supply (≈ 4.6 V on USB).
* ❓ Whether the yellow wire (servo RX) **tolerates 5 V** is not known.

**Measure it** (30 seconds, a multimeter is enough): power the servo, measure between the **white wire and black wire** while
the bus is idle. ≈ 3.3 V → 3.3 V logic. 4.3–5 V → logic is the supply voltage. Record the result in
[11 → T1](11-test-log.md#t1--logic-level-of-the-servo-tx-wire).

Until you have measured, use the **safe default** wiring:

| Your board | Arduino/adapter TX → servo **yellow** | servo **white** → Arduino/adapter RX |
|---|---|---|
| **3.3 V** board (ESP32, RP2040/Pico, STM32, Due, Zero/MKR, 3.3 V Pro Mini) | direct | direct only if you measured ≤ 3.6 V on the white wire; otherwise divider 1 kΩ + 2.2 kΩ to GND, or the diode network of [05](05-ids-and-multi-servo.md#wiring-several-servos-on-one-rxtx-pair) |
| **5 V** board (UNO, Nano, Mega, Leonardo, Micro) | **divider**: 1 kΩ in series, then 2 kΩ to GND from the servo side (5 V → 3.3 V). 1 kΩ alone is *probably* enough but unproven | direct (a 3.3 V or 4.6 V HIGH both read as HIGH on a 5 V board) |

```
   5 V Arduino TX ----[ 1 kΩ ]----+---------------- servo yellow (RX)
                                  |
                               [ 2 kΩ ]
                                  |
                                 GND
```

## Power ✅

### What was measured (USB 5 V through the adapter, 2026-12-02)

| Situation | Supply voltage read by the servo | Load register |
|---|---|---|
| at rest | **4.6–4.7 V** (USB 5 V minus the diode drop) | 0 … 2 |
| moving slowly (12 units / 40 ms) | 4.4–4.6 V, dips to **3.5 V** | 40 … 80 |
| start of a 30-unit step | down to **3.4 V**, spikes up to 6.3 V | peak ≈ 510 |
| start of a 50-unit step | down to **3.3 V**, spikes up to 6.8 V | peak ≈ **1200** |
| 80–100-unit step, or hitting the end of the travel | supply collapses; servo stops answering for ~130 ms, the move is **aborted** and the goal falls back; once the USB adapter itself dropped off the PC | — |

![Supply voltage during a 50-unit step](images/chart-step-voltage.svg)

![Load during a 50-unit step](images/chart-step-load.svg)

The **load register** is probably in mA ❓ (peak ≈ 1.2–1.5 A, a USB 2.0 port allows 0.5 A). Take KPOWER's M0600 figures as a
guide for the same mechanics 🔶: **stall current ≈ 2.8 A at 6 V**.

### What to do about it

1. Use a **separate 5 V supply**: ≥ **2 A** for one servo, plus ~1 A per extra servo that may move at the same time
   (stalls of all servos at once are rare, but a start-up of several is not).
2. **Common ground** between the supply, the servo and the adapter/Arduino.
3. A **470–1000 µF** electrolytic capacitor (≥ 10 V) across the servo's red/black wires **right at the servo**, plus 100 nF.
4. **Short, thick** power wires (≤ 30 cm of 0.5 mm² or thicker; the thin dupont wires are part of the problem).
5. Do **not** power the servo from the Arduino 5 V pin — USB limits that to 500 mA and the board's regulator is not meant
   for motors.
6. Until you have a proper supply: **move in small steps** (≤ 40 units ≈ 7° per write; the libraries here ramp automatically).
7. Voltage: stay at **5 V**. The servo's registers hold a 3.3 … 6.5 V window ❓ and KPOWER's M0600 is specified to 7.4 V, but
   nothing above 5.5 V was tested. **Never connect 9–12 V.** Never reverse the polarity: the Schottky diode `D1` (SK34A) may or
   may not protect against it ❓.

```
   5 V supply +  -----+----------------------------- servo red
                      |
                  [ 470-1000 µF ]  (+ 100 nF)  right at the servo
                      |
   5 V supply -  -----+----+------------------------ servo black
                           |
                           +------------------------ adapter / Arduino GND   (common ground)

   adapter RXD  <--------------------------------- servo white
   adapter TXD  --------------------------------> servo yellow          (adapter 5V pin not used)
```

## Cable length and noise

Not measured ❓. At 117 kbaud a few metres of ordinary cable normally work; keep the two signal wires away from the motor
power wires, keep the ground wire in the same cable, and keep the signal wires short while testing. Multi-servo harnesses:
see [05](05-ids-and-multi-servo.md).

## Inside the servo (teardown photos)

![Two controller boards, DC motor, cable entry](images/fig-internals-two-boards.jpg)

*"内部驱动有点区别 · 都是单片机串口" = the internal driver differs a little · all are microcontroller serial.*

![PCB with KPower PB120 marking, 9926A MOSFETs, five test pads](images/fig-pcb-kpower-pb120.jpg)

* The **`R C D + −` pads** (five round pads in a row) look like the programming header of the microcontroller 🔶
  (reset / clock / data / power / ground, i.e. SWD). Do not use them unless you know what you are doing — rewriting the firmware
  is not covered here.
* `9926A` is the marking of a dual-N-MOSFET package 🔶: two of them form the H-bridge that drives the motor.
![32-bit microcontroller board](images/fig-pcb-mcu-board.jpg)

*"32位单片机主控" = 32-bit microcontroller main control.*

## Waterproofing

The listing shows rubber O-rings at the output shaft and the case seam (green ring in the lid photo in [01](01-overview.md)).
No IP rating is given ❓. **The wire exit and the connector are not sealed** — protect the connection yourself (heat-shrink
with glue, potting) if the servo will get wet. Never power a wet servo with the connector exposed.
