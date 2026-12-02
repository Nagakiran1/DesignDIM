# 01 · Overview — what this servo is

![Waterproof serial bus servo, ~60 g](images/fig-servo-overview.jpg)

*The seller's photo: "防水型串口通讯总线舵机 · 重约60克 · 全金属齿轮 滚珠轴承 大扭矩串口舵机" = waterproof serial-communication
bus servo, about 60 g, all-metal gears, ball bearings, high-torque serial servo.*

## In one paragraph

A small **brushed-DC-motor servo** with a metal gearbox, a position sensor and a **32-bit microcontroller board**. Instead of
the usual PWM pulse it is controlled over a **serial bus**: you send small binary packets (position target, torque on/off …)
and read back position, load, supply voltage and temperature. Each servo has an **ID**, so many servos can share one cable.
It was sold as unused "stock, taken from a machine" (库存拆机), so the original connector is missing and there is **no datasheet**.
The packets turned out to be **Dynamixel-1.0 / AX-12 style** ✅ ([03](03-protocol.md)).

Not a stepper motor: the internal motor is a DC can motor with two wires (visible in the teardown photos below), and
there is position feedback.

## Specifications

| Property | Value | Status |
|---|---|---|
| Brand marking | **KPOWER** (label with `kpower.com`) | ✅ photo ([12](12-image-gallery.md)) |
| Label codes | `W2116 V21` and `W2440 V25` (partly blurred in the photos) | 🔶 |
| Boards inside | `KPower PB120` (main board) and `DS-P005A V1.0 2024-08` (MCU board) | ✅ photo |
| Controller | 32-bit MCU in a small QFN package (marking unreadable), dual-MOSFET H-bridge (`9926A` marking) | 🔶 photo |
| Motor | brushed DC can motor, two wires | ✅ photo |
| Weight | ≈ 60 g | 🔶 listing |
| Body | 40.5 × 37.5 mm footprint, **19.6 mm** thick | 🔶 listing drawing |
| Output spline | **25 teeth, Ø 6 mm**, M3 threaded hole in the centre (horn screw M3) | 🔶 listing |
| Gears | all metal — brass, steel, or half-brass/half-steel depending on variant | 🔶 listing |
| Bearings | ball bearing on the output shaft front **and** rear | 🔶 listing |
| Sealing | rubber O-rings at the output shaft and the case seam ("waterproof"); no IP rating given | 🔶 listing photo |
| Supply voltage | **5 V** (listing). Works at the 4.6–4.7 V it gets from a USB port; registers hold a 3.3 … 6.5 V window | ✅ / ❓ |
| Interface | 4-wire UART: separate TX and RX wires, **117 647 baud**, 8N1 | ✅ |
| Protocol | Dynamixel-1.0-style packets, ID 1 by default, ID range 1 … 250 | ✅ |
| Feedback | position, speed(?), load, voltage, temperature | ✅ |
| Position resolution | **0.175° per unit** (≈ 2048 units per turn) | ✅ camera-calibrated |
| Travel of the tested unit | positions 100 … 1279 = **≈ 207°** (seller: "about 180°" for brass versions, "none" for steel) | ✅ / 🔶 |
| Step response | 50 units (8.8°) in ≈ 90 ms at full power | ✅ |
| Repeatability | end positions repeat within ±1–2 units over 500+ cycles | ✅ |
| Speed / torque setting | none — the registers exist but **ignore writes** | ✅ |
| Safety | torque auto-off ≈ 10 s after the last WRITE | ✅ |

### Probably the same mechanics as KPOWER's M0600 🔶

KPOWER's public product page for the **M0600** ("6 kg plastic-cased metal-geared brushed standard servo") lists
40.9 × 19.9 × 37.4 mm, 60 g, 25T spline, 2 ball bearings, metal gears, brushed DC motor, potentiometer, 4.8–7.4 V,
stall torque 8 kg·cm and stall current 2.8 A at 6 V, **PWM only** — that matches this servo's body, weight and spline. The
serial version is probably the same mechanics with a different controller board. Treat the M0600 numbers as indicative only;
none of them was measured on this servo. (<https://www.kpower.com/m0600_servo>)

## Variants

The seller's listing says the batch contains several versions, shipped at random unless you ask:

| Feature | Variants | Picture |
|---|---|---|
| Gears / spline | **steel** (360° no limit) · **brass** (≈180° with a mechanical limit pin) · half brass / half steel. "Now basically all brass-spline versions." | ![](images/fig-brass-vs-steel.jpg) |
| Limit pin | two versions have the pin, one has none | ![](images/fig-limit-pin-variants.jpg) |
| Case label | different stickers, same size | ![](images/fig-variant-labels.jpg) |
| Controller board | `PB120` or `DS-P005A` — "the internal driver differs a little, all are microcontroller serial" | ![](images/fig-internals-two-boards.jpg) |
| Connector | a red 4-pin plug was glued on; on most units it has fallen off | ![](images/fig-connector-glue.jpg) |

The tested unit has the **brass spline** and a travel of ≈ 207° ✅ (so "about 180°" is only approximate). A steel-gear
servo with no limit pin may behave differently at the ends of the position range ❓ — see the open tests in [11](11-test-log.md).

### Which one do I have?

1. Look at the output spline: golden = brass, silver = steel.
2. `python python/kservo.py info 1` — the tested unit reports model **12**, firmware **24**, ID 1, baud register 16.
3. Measure the travel with [the procedure in 11](11-test-log.md#t3--measure-the-travel-of-your-variant).

## Photos that show the details

| | |
|---|---|
| ![](images/fig-spline-25t.jpg) | **Output spline**: "6 mm diameter spline shaft · 25 teeth · 3 mm thread in the middle". |
| ![](images/fig-oring-seal.jpg) | **Sealing**: "the 25T output shaft and the body seam both have rubber sealing rings — waterproof" (the green O-ring in the lid). Brass gear train inside. |
| ![](images/fig-dimensions.jpg) | **Size**: body thickness 19.6 mm; 37.5 mm and 40.5 mm as drawn. |
| ![](images/fig-pcb-diode-tx-rx.jpg) | **Power/signal pads**: diode `D1` marked **SK34A** (a 3 A Schottky diode) next to the pads silk-screened **TX** and **RX**. |

More photos, with all captions translated, are in [12 Image gallery](12-image-gallery.md).

## Relationship to other products

* **Dynamixel AX-12**: same packet format, same baud-rate formula (2 000 000 / (N + 1), N = 16 → 117 647), model number **12** (= AX-12
  in Robotis' table) and the same register addresses for torque, goal, present position, speed, load, voltage, temperature and
  lock. The *scale* differs (0.175°/unit instead of 0.29°) and several defaults differ. 🔶 ([03](03-protocol.md#compatibility-with-dynamixel-ax-12))
* **KPOWER HB200T** drone servo: a community teardown documents Dynamixel-1.0 framing on its single signal wire — the same
  family of firmware. 🔶 ([10](10-research-notes.md))
* **KPOWER "KPCD" protocol** (CDBUS-based): **not** what this servo speaks — tested, silent ✅.
