# 08 · Diagnosis and troubleshooting

## Five-minute checklist

1. **Power**: servo powered with **5 V**, **ground shared** with the adapter/Arduino? (Measure red-black with a multimeter: ≥ 4.5 V while idle.)
2. **TX/RX crossed**: servo **white → your RX**, servo **yellow ← your TX**.
3. **Contacts**: re-seat every connector. The small dupont sockets on the servo's plug are a **loose fit** — the servo on the author's
   bench was silent on day 1 and answered the moment it was re-plugged ✅.
4. **Baud 117 647 or 115 200, 8N1** (nothing else works), **one program** on the COM port (close PuTTY / Serial Monitor).
5. **Binary protocol**: typing text in a terminal never gets an answer ([09](09-faq.md)). Use `kservo.py scan` or the Arduino console.

If that does not help, run the auto-detector (read-only, moves nothing):
```powershell
python tools/probe.py all     # ~2.5 min: every protocol x baud x ID; prints WORKING APPROACH or a checklist
python tools/probe.py loop    # adapter self-test: jumper TXD to RXD first -> LOOPBACK OK
```

## Decision tree: "nothing answers"

```
scan finds nothing
 │
 ├─ 1. python tools/probe.py loop        (jumper the adapter's TXD to its RXD first)
 │       LOOPBACK FAIL ─► adapter / driver / wrong COM port / port busy: fix that first
 │       LOOPBACK OK   ─► next
 │
 ├─ 2. is there 5 V (>= 4.5 V) between the servo's red and black wires?
 │       no  ─► power: supply, polarity, broken wire, common ground
 │       yes ─► next
 │
 ├─ 3. swap the white and yellow wires and scan again
 │       answers ─► TX/RX were not crossed
 │       silent  ─► next
 │
 ├─ 4. re-seat or solder the four connections, wiggle test
 │       answers ─► contact problem (the day-1 failure)
 │       silent  ─► next
 │
 ├─ 5. python tools/probe.py all
 │       WORKING APPROACH ─► baud / ID / protocol differs: use what it printed
 │       all silent       ─► next
 │
 └─ 6. other jumper position, a second adapter, a second servo
         still nothing ─► suspect the servo (end of this page)
```

## Symptom table

| Symptom | Probable cause | How to check | Fix |
|---|---|---|---|
| `error: no reply from ID n` | wrong ID, no power, wiring, baud | `scan`; measure 5 V | decision tree above |
| `scan` finds the servo, `move` does nothing | torque off and the goal never written; or the goal is outside 100…1279 | `status`: `torque 0`? | `move` writes the goal, which switches torque on; keep the goal inside the travel |
| Moves a little, then **goes back / stops halfway / torque off** | step too big for the supply — see the next section | watch `volt` in `status`; use `move` instead of `goto` | separate 5 V supply + capacitor; smaller steps |
| Holds for a few seconds, then **relaxes** | **10 s torque timer**: no write for ≈ 10 s | `status` shows `torque 0` | re-send the goal every ≤ 5 s ([03](03-protocol.md)) |
| The **COM port disappears** from Windows during a move | the USB adapter browned out (hard start or stall) and re-enumerated | Device Manager flickers; Python raises `ClearCommError … Access is denied` | separate 5 V supply, thick wires, capacitor; reconnect and re-run |
| `set-id` "works" (no error) but the ID did not change | **lock register = 1**: ID writes are ignored silently | `info`: `lock 1` | `kservo.py set-id` unlocks for you; by hand write `0x2F = 0` first ([05](05-ids-and-multi-servo.md)) |
| Scan finds servos at wrong IDs | two servos with the same ID were configured together | scan with one servo at a time | change IDs one at a time |
| Garbage replies / random timeouts | baud rate off by > 3 %; two servos with the same ID; noise | read raw bytes (below); try 115200 | use 117 647 / 115 200; 16 MHz Arduino; short wires |
| Works at 115 200 on the PC but not on an Arduino | 8 MHz board, or SoftwareSerial too slow | UNO/Nano: use a Mega/Leonardo/ESP32 | see [07](07-arduino.md) |
| Position reads fine but the horn is **0.8° off** the goal | steady-state error (+4 units) | compare goal and `pos` | normal ✅ — correct the goal if needed |
| Position values jump or the horn judders at the ends | at the electronic end of the travel (≈ 100 / ≈ 1279) | | keep goals inside 100 … 1279 |
| Every write answers "OK" but nothing changes | bad checksum, wrong LEN, locked or read-only register: all answered with an *empty OK* | read the register back | check the frame ([03](03-protocol.md)); `kservo.py` does this for you |
| Servo gets **hot** | stalled against a mechanical stop, or driven continuously into a load | `status` → `temp` (normal 31–37 °C) | `release`; check the mechanics |
| Nothing happens with PuTTY | binary protocol; PuTTY cannot send raw bytes | | use the tools here or a hex-capable terminal ([09](09-faq.md)) |

## The servo stops halfway / goes back / shows torque off

Seen on the bench with USB power (✅ measured, cause of the abort not proven): a goal **50 units (8.8°) away** is reached in ≈ 90 ms;
a goal **80–100 units away** at full power is **aborted** — for ≈ 130 ms the servo does not answer, then it reports the **old
goal / torque off** and the horn is back near where it started. During these moves the supply reading collapses to **3.3 V**
and rings up to **6.8 V**, and the load register peaks at ≈ 1200–1500. The servo's own voltage window is 3.3 … 6.5 V
([04](04-register-map.md)), and a USB port can supply only 0.5 A, so the supply is the prime suspect 🔶. In the worst case the
whole USB adapter re-enumerates.

What fixes it: a **separate ≥ 2 A 5 V supply**, **470–1000 µF at the servo**, **thick short power wires** — and, regardless of the
supply, **ramping the goal** (`Bus.move()`, Arduino `move`/`deg`). The servo has **no speed or torque setting** ✅.

## Procedures

### A · Is the adapter alive? (loopback)
Connect the adapter's **TXD to its RXD** with one jumper, nothing else, and run `python tools/probe.py loop` → `LOOPBACK OK`.
`LOOPBACK FAIL`: wrong COM port, port in use, driver problem, or a dead adapter.

### B · Read the raw bytes
```python
import serial
s = serial.Serial("COM3", 117647, timeout=0.1)
s.write(bytes.fromhex("FF FF 01 02 01 FB"))      # ping ID 1
print(s.read(16).hex(" "))                        # expect: ff ff 01 02 00 fc
```
* Nothing → power / wiring / ID / baud.
* The same bytes you sent → TXD and RXD are shorted (the loopback jumper is still there) — the servo is not answering.
* Other bytes → wrong baud or a different device on the wire.

### C · Measure the servo
| Measurement | Expected | Meaning |
|---|---|---|
| red-black, idle | 4.8–5.2 V from a supply, ≈ 4.7 V from USB | power OK |
| red-black while moving | stays above ≈ 4.2 V with a proper supply | below that → supply problem |
| white wire to GND, idle | 3.3 V **or** ≈ 4.6 V ❓ (note it: [11 → T1](11-test-log.md#t1--logic-level-of-the-servo-tx-wire)) | logic level |
| yellow wire to GND, idle | ≈ the level your TX idles at | |
| Is the horn held? | resists by hand after a `move` (torque on) | torque on |

### D · Voltage and temperature from the servo itself
```powershell
python python/kservo.py scan          # ... 4.6 V  32 C
```
`volt` is the supply the servo sees; `temp` is normally 31–37 °C in light use.

### E · The servo went silent after a "stall" or a long run
Disconnect power for 5 s and reconnect. The configuration (ID …) should be unchanged ❓ (persistence not verified); run `scan`.

## Failure signatures seen during the bring-up (all ✅ real events)

| What happened | Explanation |
|---|---|
| **Silent for the whole first evening**, then answered after the connector was re-plugged | contact in the dupont-on-plug connection |
| First 500-unit jump: the USB adapter **dropped off the PC** (`ClearCommError … Access is denied`), the servo rebooted | supply collapse during a hard start / the horn at its end |
| Steps of 80–100 units on USB power ended at the **old position** with `goal = pos`, `torque 0` | see above |
| After a script was killed, the servo **released torque by itself** ≈ 10 s later | 10 s torque timer |
| `set-id` attempt in a hand-written script: reply "OK", servo still at ID 1 | lock register was 1 |
| `torque` and `goal` registers fine, but `moving` (`0x2E`) always 0 | it is not a moving flag — compare positions instead |
| A background task that ran the sweep ended without error message after ≈ 15 minutes | the *host program* was killed; the servo showed no fault |

## Windows / Arduino specifics

* **Port busy / access denied**: one program per COM port. Close PuTTY, the Arduino Serial Monitor, and other Python sessions.
* **COM number changed**: `python python/kservo.py ports`.
* **CH340 driver**: Device Manager → Ports → `USB-SERIAL CH340`; if it shows with a warning install the WCH CH341SER driver.
* **PowerShell and `python -c "…"`**: quotes get eaten; use a script file.
* **Arduino Serial Monitor shows nothing**: baud 115200 and line ending *Newline*.
* **Mega/Leonardo/ESP32**: nothing happens → check you wired the *Serial1* pins, not 0/1 (Mega) — table in [07](07-arduino.md).
* **UNO/Nano upload fails**: nothing should be on pins 0/1 during upload (the sketch does not use them; D10/D11 are free).
* **SoftwareSerial timeouts on UNO**: use another board ([07](07-arduino.md)).

## Reference: what "normal" looks like ✅

| Quantity | Value |
|---|---|
| Ping reply | `FF FF 01 02 00 FC` |
| Round trip via CH340 / Windows | ≈ 4.4 ms |
| Idle supply reading | 4.6–4.7 V on USB |
| Temperature | 31–37 °C |
| Load at rest | 0–2 |
| Settling | +4 units above the goal; 90 ms for a 50-unit step |
| Travel | 100 … 1279 (≈ 207°) |
| Torque after power-up | **off**; goal = present position |
| Lock after power-up | **1** |

## When to suspect a dead servo

Power verified (≥ 4.5 V at the servo), loopback OK, TX/RX tried both ways, connectors soldered, `tools/probe.py all` silent, and a
second adapter or the second servo behaves the same → then the servo's electronics (or a broken wire inside the cable) is the
suspect. A servo that gets **hot with no commands**, smells, or draws more than its normal current is damaged — remove power.
