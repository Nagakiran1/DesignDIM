# 05 · IDs and several servos on one RX/TX pair

A bus servo is addressed by its **ID**. Because every servo listens to the same wire and **only the one whose ID matches
answers**, you can control many servos with a single TX/RX pair — if each has its own ID and the wiring is right.

## The rules ✅

* Every servo leaves the factory with **ID 1** (verified on the tested unit; the same is expected for all of the batch ❓).
* **IDs 1 … 250** are valid (2, 5, 100, 200 and 250 were tested; 0 does not answer; 251–253 untested). **254 = broadcast**: write-type commands reach every
  servo and **nobody answers**.
* **Never put two servos with the same ID on one bus** — both answer at once and the replies collide. So brand-new servos must
  get their IDs **one at a time**, alone on the bus.
* The ID register is **protected by the lock register `0x2F`**: it is **1 after every power-up**, and while it is 1 a write to
  the ID register is **silently ignored** (the servo even answers "OK"). Write `0x2F = 0` first. ✅
* A new ID takes effect **immediately** (no restart); the **reply to the ID write still carries the old ID**. ✅
* Whether the new ID **survives a power cycle** is ❓ **not yet verified** — the first thing to test
  ([11 → T2](11-test-log.md#t2--does-a-changed-id-survive-a-power-cycle)).

## Procedure: give each servo its own ID

Wire **one** servo to the adapter/Arduino ([02](02-hardware-and-wiring.md)), then:

**Python** (the tool refuses if other servos answer on the bus):
```powershell
python python/kservo.py scan                 # servos found at ID: [1]
python python/kservo.py set-id 1 2           # ID 1 -> 2 done.
python python/kservo.py scan                 # servos found at ID: [2]
```
**Arduino** (Serial Monitor):
```
scan
setid 1 2
scan
```
**Raw bytes** (any terminal that sends hex; the checksums are in the cheat sheet in [03](03-protocol.md)):
```
FF FF 01 04 03 2F 00 C8      unlock         (lock = 0)
FF FF 01 04 03 03 02 F2      set ID 1 -> 2  (the reply carries ID 01!)
FF FF 02 02 01 FA            ping ID 2 -> must answer
FF FF 02 04 03 2F 01 C6      lock again (optional)       <- checksum for ID 2: ~(02+04+03+2F+01) = C6
```
Then **label the servo** (tape with the ID), unplug it, and repeat for the next one with the next ID. Suggested numbering:
1, 2, 3 … in the order of the joints.

What `set-id` does internally ([`Bus.set_id`](06-python.md)): refuse if the new ID already answers → read the lock → write
`0x2F = 0` → write the new ID → **ping the new ID** (fails loudly if the write was ignored) → restore the lock.

### If you lose a servo

* `python python/kservo.py scan` covers 1 … 250. Nothing found → wrong baud rate or wiring: [08](08-diagnosis.md), `tools/probe.py all`.
* Two servos on the same ID → unplug one, change the other.
* You cannot reach a servo at all → connect it alone and run the scan.

## Wiring several servos on one RX/TX pair

**(a) host TX and the power: everything in parallel**

```
   host TX ──┬──────────── yellow (servo 1 RX)
             ├──────────── yellow (servo 2 RX)         every servo RX on the same host TX line
             └──────────── yellow (servo N RX)

   +5 V ─────┬──────────── red (servo 1)               supply >= 2 A + 1 A per extra servo,
   supply    ├──────────── red (servo 2)               thick wires, 470-1000 uF across red/black
             └──────────── red (servo N)               at every servo

   GND ──────┬──────────── black (servo 1)             supply GND = host GND = every black wire
             ├──────────── black (servo 2)
             └──────────── black (servo N)
```

**(b) the servos' TX wires: one diode each, one pull-up**

```
   Vlogic (3.3 V) ──[ 4.7 kΩ ]──┬── host RX
                                ├──|>|── white (servo 1 TX)
                                ├──|>|── white (servo 2 TX)
                                └──|>|── white (servo N TX)

   |>| = Schottky diode (1N5819, BAT54 ...), bar (cathode) on the SERVO side
```

* **The servos' RX (yellow) wires go in parallel to the host TX.** One output driving many high-impedance inputs is fine.
* **The servos' TX (white) wires must NOT be tied together directly.** All servos' TX outputs are probably push-pull
  ❓ (not measurable here with one servo): the one that answers drives the line low while the idle ones drive it high — a
  short circuit between outputs and a corrupted signal. The **diode network** in (b) makes the shared line "wired-AND":
    * a servo that outputs **low** conducts through its diode and pulls the line down (≈ 0.3 V with a Schottky diode);
    * a servo that outputs **high** (or idles) is blocked by its diode; the **pull-up** keeps the line high;
    * it works for any number of servos, only the addressed servo talks, and it also **protects a 3.3 V input** from a
      servo that idles at 4.6 V.
* **Pull-up voltage** = the lower of *your board's logic voltage* and *the servo's TX idle level* (measure it,
  [02](02-hardware-and-wiring.md)). If unknown use **3.3 V**. For a 5 V Arduino take the 3.3 V pin of the board (UNO: 50 mA) —
  a 5 V pull-up could push current *into* a servo output that idles at 3.3 V.
* **5 V host TX → servos' RX**: use the 1 kΩ / 2 kΩ divider from [02](02-hardware-and-wiring.md) once, in front of the parallel connection.
* **Power**: a **star** (each servo on its own short pair from a distribution block) or a thick bus with a capacitor at
  every servo. The voltage drop on thin wires makes the servos at the end of a chain misbehave. Common ground is a must.
* **Parts**: one Schottky diode per servo (1N5819 / 1N5817 / BAT54 / SS14), one 4.7 kΩ, optionally 1 kΩ + 2 kΩ.
* ❓ **Not yet tried with two real servos** — [11 → T4](11-test-log.md#t4--two-servos-on-one-bus) is the test. If you try it,
  start with the servos **unpowered motors-wise** (just scan), then move one at a time.

### How many servos?

IDs go to 250. The practical limits are electrical, not protocol: supply current (each servo can pull ≈ 1–1.5 A at start and
more when stalled — [02](02-hardware-and-wiring.md)), voltage drop in the wiring, and the capacitance of a long TX diode
network. Plan for **8–16 servos per supply branch** and test as you grow ❓. The `scan` of 250 IDs takes ≈ 1 s in Python, ≈ 3 s on the Arduino.

## Moving many servos together

### SYNC_WRITE — one packet, many servos ✅

```powershell
python python/kservo.py sync 1=500 2=900 3=700
```
```
FF FF FE LEN 83 1E 02  01 F4 01   02 84 03   03 BC 02  CHK        LEN = 3 × N + 4
```
Each servo takes **its own** `[ID lo hi]` entry; nobody answers. Verified with a two-entry list (the servo with ID 1 took its
entry, ID 2 was absent). Up to ≈ 80 servos fit in one packet (`LEN` is one byte). In Python: `bus.sync_goto({1: 500, 2: 900})`;
Arduino: `sync 1 500 2 900`.

### REG_WRITE + ACTION — "prepare, then start together" ✅

`reg_goto(id, pos)` for each servo (stored, nothing moves), then `action()` (broadcast `FF FF FE 02 05 FA`): all stored goals
start at the same time. Verified: after `REG_WRITE` the goal register stayed unchanged; after `ACTION` it took the new value.

### Smooth multi-servo motion

The servo has **no speed setting** ([03](03-protocol.md)), so a big jump runs at full power. Move all servos together in
small steps: compute intermediate goals for every servo and send one `sync_goto` every 40 ms (`examples/02_sweep_demo.py`
does this). On a USB-powered test setup keep each step ≤ 40 units (7°).

### Keep-alive ⚠️

Every servo drops torque ≈ 10 s after **its** last executed WRITE ([03](03-protocol.md#the-10-second-torque-timer)). Verified ✅:
a **broadcast WRITE** and a **SYNC_WRITE that contains the servo's ID** both keep it alive (14 s test); a SYNC_WRITE that lists
**only other IDs**, a stored REG_WRITE without ACTION, reads and pings do **not**. So: to hold a pose, re-send a `sync_goto`
that **includes every held servo** every **3–5 s** (the Arduino sketch re-sends each held goal individually every 3 s).

## Multi-servo problems and what they look like

| Symptom | Likely cause |
|---|---|
| Garbled replies, random timeouts, only when two particular servos are connected | **same ID** on both |
| Everything works with one servo, fails when a second one is wired | TX lines tied directly (no diode network), or the second servo's ground/power missing |
| Servos at the end of the cable twitch or reset when another moves | supply voltage drop: thicker wires, capacitors, separate supply branch |
| One servo does not answer to scan | its ID is not what you think: scan 1–250 with only that servo connected |
| A moved servo relaxes after ≈ 10 s | no keep-alive write |
| Scan finds all, but commands to one servo fail only sometimes | long/loose wiring; noise; reduce length, add pull-up, twist signal with ground |
