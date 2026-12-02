# 10 · Research notes — how it was identified

The goal: find out what this undocumented servo speaks, using only photos, the seller's Chinese listing, Chinese and English web
sources, and a USB-TTL adapter on a PC. Dates are 2026-12-01 / 12-02.

## What the evidence said

| Evidence | Conclusion |
|---|---|
| Listing photos: wires **black negative, red positive, white TX, yellow RX**, text "serial bus servo", "5 V", "protocol available on request" | 4-wire UART servo, 5 V, separate TX/RX |
| Photos of the boards: 32-bit MCU board `DS-P005A`, `KPower PB120` | microcontroller firmware, not a fixed chip protocol |
| Label with `kpower.com` | KPOWER (伟创动力) |
| KPOWER site: serial servos listed with "PWM / UART-TTL / RS-485"; a **KPCD** protocol (CDBUS-based, default address `FE`) | first candidate protocol → **tested, silent** |
| Community teardown of a KPOWER **HB200T** servo ([CS200_reverce](https://github.com/Googloplex/CS200_reverce)): **Dynamixel-1.0 framing**, AX-12-style registers, baud `2 000 000 / (N + 1)`, default ID 1, broadcast `0xFE` | second candidate → **answered** |
| On the bench: `FF FF 01 02 01 FB` (ping ID 1) → `FF FF 01 02 00 FC` at 115 200 **and** 117 647 baud | confirmed ✅ |

The decisive step was writing **one table-driven script** (`tools/probe.py`) that tries *every* known protocol at *every* baud
rate and *every* ID, read-only, in ≈ 2.5 minutes. On the first evening everything was silent (a loose connector, see
[08](08-diagnosis.md)); after re-plugging, the Dynamixel-1.0 ping answered on the first run. Everything else in this repository
was then measured directly ([11](11-test-log.md)).

## Protocol families tried (all read-only)

| Family | Frame | Result |
|---|---|---|
| **Dynamixel 1.0 / DS v4.01 request / Feetech / KPOWER-HB200T style** | `FF FF ID LEN INST … CHK` | **answers** at 115 200 and 117 647 |
| KPOWER KPCD (CDBUS: `src dst len payload crc16`) | binary, CRC-16/MODBUS, address 0x00–0xFF | silent |
| LX-16A / Hiwonder | `55 55 ID LEN CMD … CHK` | silent |
| Dynamixel 2.0 | `FF FF FD 00 ID … CRC16` | silent |
| Modbus RTU (8N1, 8E1, 8N2) | `ID 03 …` | silent (one stray 8N2 hit did not reproduce in 3 retries) |
| FashionStar UART | `12 4C …` | silent |
| ASCII `#000PVER!`, `#1PRAD\r\n` … | text | silent |
| Passive listen (nothing sent) | — | silent: the servo never talks on its own |

Baud rates tried: 115 200, 1 000 000, 921 600, 460 800, 230 400, 57 600, 38 400, 19 200, 9 600, 2 000 000, 500 000,
250 000, 128 000, 117 647, 76 800, 4 800 (only 115 200 and 117 647 answer).

## Sources (what each gave us)

| Source | Use |
|---|---|
| KPOWER — KPCD protocol, <https://www.kpower.com/servos/8144.html> | KPOWER's own bus protocol (CDBUS-based; default device `FE`; 115 200 baud power-up window) — **not** this servo's protocol |
| KPOWER — serial-servo driving guide, <https://www.kpower.com/insight_driver/7408.html> | generic hints (115 200 8N1; `0x55 0x55 …` and `#1P1500T1000\r\n` examples) — generic, not this servo |
| KPOWER — M0600 servo, <https://www.kpower.com/m0600_servo> | probable mechanical twin: 40.9 × 19.9 × 37.4 mm, 60 g, 25T Φ5.88 mm spline, 2 BB, potentiometer, stall 2.8 A @ 6 V |
| KPOWER — servo list, <https://www.kpower.com/servo> | KPOWER's serial servos list "PWM · UART-TTL · RS-485" |
| KPOWER — EM / EH / EPS protocol, <https://www.kpower.com/servos/8147.html> | binary protocol with Primary / Intermediate / Advanced memory tables (other family) — **PDFs linked there are an open lead, see below** |
| CS200_reverce — KPOWER **HB200T** teardown, <https://github.com/Googloplex/CS200_reverce> | **Dynamixel-1.0 framing, AX-12-style register map, baud 2 000 000/(N+1), ID 1, broadcast 0xFE** — the key to this servo |
| CDBUS / CDNET (dukelec), <https://github.com/dukelec/cdbus>, <https://github.com/dukelec/cdnet/wiki/CDNET-Intro-and-Demo> | frame `src dst len payload crc16-MODBUS(LE)`, L0 ports 1 (info) and 5 (registers) — implemented in `tools/probe.py` for the KPCD test |
| DS (德晟) bus-servo protocol v4.01 PDF, <https://offer-product.oss-cn-beijing.aliyuncs.com/product/offer/attachment/980823028/file/subPdf_132702_60865_20211102-184406278.pdf> | same ping bytes as ours but replies start `FF F5`, big-endian registers → **not** this servo; its register ideas helped interpret the table |
| Waveshare servo protocol, <https://docs.waveshare.com/Servo_Communication_Protocol> | Feetech-style framing for comparison |
| FashionStar UART protocol, <https://wiki-fashionstar.pages.dev/servo/uart/protocols/uart-rs485-protocol> | tested as a candidate |
| Robotis Dynamixel Protocol 2.0, <https://emanual.robotis.com/docs/en/dxl/protocol2/> | tested as a candidate (CRC-16 frame) |
| Robotis AX-12A manual, <https://emanual.robotis.com/docs/en/dxl/ax/ax-12a/> | control table of the servo this one imitates (general knowledge; not fetched) |
| The Taobao listing | the 11 images in `images/`; all captions translated in [12](12-image-gallery.md) |

## Dead ends (so you do not repeat them)

* **Typing in PuTTY** — binary protocol ([09](09-faq.md)).
* **KPCD / CDBUS** — documented on KPOWER's site but not what this servo speaks. Its default-address and baud-window details do not apply.
* **KPOWER protocol PDFs** — the files on KPOWER's cloud storage (`en-kpower.oss-us-west-1.aliyuncs.com/…`) answered **HTTP 403** to
  automated downloads; see the open lead below.
* **Hex-checksum examples copied from other vendors' PDFs** — the DS v4.01 PDF's own SYNC_WRITE example has a checksum that does not match its own formula
  (`0x8B` instead of `0xBA`); always compute checksums.

## Open leads (best next steps)

1. **Download KPOWER's protocol PDFs in a normal browser** (they 403 for scripts). The pages
   <https://www.kpower.com/servos/8144.html> (KPCD) and <https://www.kpower.com/servos/8147.html> (EM/EH/EPS: "Servo Communication
   Protocol" and "Servo Primary Memory Table") link them. The *memory table* may document the registers marked ❓ in [04](04-register-map.md)
   — compare with the dump there.
2. **Ask the seller** for the protocol document (message below) and for the exact model name.
3. **Run the open tests** in [11](11-test-log.md) — especially ID persistence, the logic level and the two-servo bus.
4. Try **Dynamixel Wizard / SDK** at 117 647 baud.

## Message to the seller (copy-paste)

中文：
> 老板你好，我买了你家库存拆机的防水串口总线舵机（60g，25T，标签 W2116 V21 / W2440 V25，白线TX 黄线RX，5V供电）。
> 请发一下通讯协议资料：波特率、数据帧格式和校验、默认ID、读写位置的指令示例，以及寄存器（内存）表；
> 另外 TX/RX 的信号电平是3.3V还是5V？改ID之后断电会保存吗？型号全称是什么？谢谢！

English:
> Hello, I bought your stock waterproof serial bus servos (60 g, 25T spline, labels W2116 V21 / W2440 V25, white = TX, yellow = RX, 5 V).
> Please send the communication protocol document: baud rate, frame format and checksum, default ID, example commands for reading and writing the
> position, and the register (memory) table. Also: is the TX/RX signal level 3.3 V or 5 V? Is a changed ID kept after power-off?
> What is the full model name? Thank you!

## What we still do not know

* The exact **model name** and manufacturer part number; the exact **MCU**.
* **Logic level** of TX/RX ([T1](11-test-log.md#t1--logic-level-of-the-servo-tx-wire)).
* **ID persistence** across a power cycle ([T2](11-test-log.md#t2--does-a-changed-id-survive-a-power-cycle)).
* Meaning of many registers (`0x10–0x13`, `0x1A–0x1D`, `0x30–0x7F`) and of the two extra bytes in WRITE replies.
* Whether baud-rate writes follow `2 000 000 / (N + 1)` (never tested), what RESET does (never tested).
* Behaviour of the **steel-gear 360° version**.
* Stall current, current vs voltage, temperature under load, durability.
