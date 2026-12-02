# 09 · FAQ

### What is this thing? A stepper motor?
No. It is a **brushed-DC-motor servo** with a metal gearbox, a position sensor and a microcontroller, controlled over a **serial
bus** instead of PWM. You give it a target *position*; it moves there and holds. Details in [01](01-overview.md).

### Who makes it and is there a datasheet?
The label says **KPOWER** (伟创动力, kpower.com). The servo was sold as unused "stock taken from a machine" (库存拆机) without any
document. The seller says they have a protocol document and will send it on request; this repository was built without it —
the protocol is **Dynamixel-1.0 style** ([03](03-protocol.md)). A message to send the seller is in [10](10-research-notes.md).

### Why does PuTTY (or any terminal) show nothing?
The servo speaks a **binary** protocol: it answers only to a packet that starts with `FF FF`, has the right ID and a valid
checksum — it never echoes and ignores text. PuTTY can only send typed characters. Use `kservo.py` / the Arduino sketch, or a
terminal that can send **hex bytes** and send `FF FF 01 02 01 FB`.

### Which baud rate?
**117 647** (the servo's native rate); **115 200 works** too (within ±2 %). A 16 MHz Arduino's `Serial.begin(115200)` is exactly 117 647.
Anything more than ±3 % off fails ([03](03-protocol.md#serial-parameters)).

### What is the default ID? How do I change it?
**1.** Change it with `python python/kservo.py set-id 1 2` (one servo on the bus!) or `setid 1 2` in the Arduino console.
The ID register is locked after every power-up, so a hand-written write is silently ignored unless you write `0x2F = 0` first
([05](05-ids-and-multi-servo.md)).

### Does a new ID survive a power cycle?
❓ Not verified yet — the first open test ([11 → T2](11-test-log.md#t2--does-a-changed-id-survive-a-power-cycle)).

### How do I connect several servos to one RX/TX pair?
Unique IDs, all yellow (servo RX) wires in parallel to your TX, and all white (servo TX) wires joined through **one Schottky diode
each** with a pull-up — never tied directly. Wiring diagram and reasons in [05](05-ids-and-multi-servo.md). ❓ Not yet tried with two servos.

### How many servos can I connect?
IDs go up to 250; the limits are electrical (supply current, voltage drop, wiring). 8–16 per supply branch is a sensible plan.

### Can I power it from the USB-TTL adapter or the Arduino?
For tiny test moves, yes; for real use **no**. A hard start pulls ≈ 1.2–1.5 A (the load register peaks there ✅); USB gives
0.5 A. The supply collapses to 3.3 V, the move is aborted and the adapter may even drop off USB. Use a **separate 5 V ≥ 2 A**
supply with a **470–1000 µF** capacitor and a **common ground** ([02](02-hardware-and-wiring.md)).

### What voltage? Can I use 6 V, 7.4 V, 12 V?
**5 V** is what the seller states and what was tested (4.6–5 V). The registers hold a 3.3–6.5 V window ❓ and the KPOWER M0600
(same mechanics?) is specified 4.8–7.4 V 🔶, but nothing above 5.5 V was tested. **Never 9–12 V.**

### Is it 3.3 V or 5 V logic?
Unknown ❓. 3.3 V from the adapter works. Measure the white wire's idle voltage ([11 → T1](11-test-log.md#t1--logic-level-of-the-servo-tx-wire));
until then use a divider on 5 V TX lines ([02](02-hardware-and-wiring.md)).

### Can I set the speed?
No ✅. The speed register (`0x20`) and the torque-limit register (`0x22`) accept writes but ignore them. The servo always moves at
full power. Get smooth, slow motion by **ramping the goal** (`Bus.move()`: 12 units per 40 ms ≈ 47°/s).

### How fast is it?
A 50-unit (8.8°) step takes ≈ 90 ms, a 30-unit step ≈ 85 ms ✅ at full power on USB. Faster sweeps than the ramp need a stiffer supply.

### How do I hold a position?
Keep **writing**: torque drops ≈ 10 s after the last executed write ([03](03-protocol.md#the-10-second-torque-timer)). Re-send the goal every ≤ 5 s.
Reads and pings do not count. `Bus.hold()` and the Arduino sketch do it for you.

### Why did the servo let go by itself?
The 10 s torque timer — a safety feature: if your program dies, the horn goes limp after 10 s.

### How accurate is it?
The position register has 0.175° resolution; the horn settles ≈ 0.8° above the goal when approaching from below; end
positions repeat within ±1–2 units (±0.3°) over 500+ cycles ✅. The read-back position tells the truth.

### What is the travel?
Positions **100 … 1279 ≈ 207°** on the tested (brass-spline) unit ✅; the seller says "about 180°" for brass and "none" for steel
versions. Measure yours ([11 → T3](11-test-log.md#t3--measure-the-travel-of-your-variant)).

### Can it rotate continuously (wheel mode)?
Unknown ❓. The listing says the steel-gear version has no limit (360°); no wheel/continuous mode register was found. Not tested.

### How do I convert positions to degrees?
`angle = 0.1754 × position − 126.4`, i.e. **0.1754° per unit**; `kservo.py` uses degrees from the middle (position 689): `pos_to_deg()`,
`deg_to_pos()`.

### Does it have a built-in LED or buzzer?
Nothing observable was found; the LED register of the AX-12 table (`0x19`) was not exercised ❓.

### The write says "OK" but nothing changed. Why?
Because **a reply is not proof of execution**: the servo answers an empty "OK" to bad checksums, unknown instructions, locked
registers and ignored registers. Always read back ([03](03-protocol.md#replies-what-a-reply-does-not-tell-you)).

### Can I use Dynamixel software or libraries?
Probably, at 117 647 baud with Protocol 1.0 — the framing, baud formula, model number (12) and register addresses match the
AX-12 ✅ — but it is **not tested**, and the position scale differs ❓ ([03](03-protocol.md#compatibility-with-dynamixel-ax-12)).

### What does RESET (instruction 0x06) do? Should I send it?
Untested ❓ — **don't**. In the Dynamixel standard it restores factory defaults (ID, baud rate …) and could make the servo
unreachable.

### Can I change the baud rate?
The baud register is `0x04`; the formula is 2 000 000 / (N + 1) 🔶. **Never tested** — a wrong value can lock you out;
if you try, write only values you can also set on your adapter, and have `tools/probe.py all` ready.

### Is it waterproof?
Rubber O-rings seal the output shaft and the case seam (photos in [01](01-overview.md)); no IP rating is given ❓. The **cable exit
and the connector are not sealed** — seal them yourself and keep the electronics dry.

### Which adapter do I need?
Any **3.3 V** USB-UART adapter (CH340, CP2102, FT232). Check that the logic voltage jumper is on 3.3 V.

### Does it work on Linux / macOS / Raspberry Pi?
The Python tool uses plain pyserial (`--port /dev/ttyUSB0`), so it should ❓ — untested. On a Raspberry Pi use the 3.3 V UART
(`/dev/serial0`) or a USB adapter.

### Where do I buy more?
Taobao, search *库存拆机 串口总线舵机 防水 金属齿轮* ("stock disassembled serial bus servo waterproof metal gear"). The batch
is mixed: steel/brass gears, two board versions, random labels — **ask for the brass-gear / limit-pin version if you need
a known 180° travel**.

### I found something new. Where do I put it?
Add it to [11 Test log](11-test-log.md) (with date and method) and mark it ✅/🔶/❓ in the relevant chapter.
