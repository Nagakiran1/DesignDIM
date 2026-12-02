# 12 · Image gallery — every photo, with the Chinese captions translated

All figures were cut from the seller's long Taobao listing images (low resolution) and from the author's own photos. The Markdown
and the PDF refer to them by the names below, so a **clearer photo saved under the same name in `docs/images/` replaces it
everywhere** (see [`images/README.md`](../images/README.md)). The unmodified originals are in `images/`.

## The seller's listing text (`fig-listing-text`)

![Listing text](images/fig-listing-text.jpg)

> 库存新的机器拆机60g串口总线舵机，全金属齿轮，输出轴25T，前后滚珠轴承，机身外壳输出轴都有密封胶圈，防水型舵机，做工用料很好，舵机有3款规格，一款钢制齿轮，一款铜齿轮，还有一款半铜半钢齿轮，2款铜输出齿轮款转动轴约180度限位，钢齿轮款转动轴360度无限位，现在这批基本都是铜花键轴输出款了，拆机舵机线上面的红色插头很多掉了。舵机是串口通讯的，目前有驱动通讯协议资料，舵机供电电压5V，需要资料可以联系店主。舵机重约60克。

**Translation**: *Stock-new, machine-disassembled 60 g serial bus servo. All-metal gears, output shaft 25T, ball bearings front and rear,
rubber sealing rings on the body and the output shaft — a waterproof servo, very good workmanship and materials. The servo comes in
**3 versions**: one with steel gears, one with brass gears and one half brass / half steel. The **two brass-output versions rotate about
180° (limit)**, the **steel version rotates 360° with no limit**. This batch is now basically all brass-spline versions. The red plugs on the
wires of the disassembled servos have mostly fallen off. The servo communicates serially; **protocol/driver documents exist**; the servo's
**supply voltage is 5 V**; contact the shop owner if you need the documents. The servo weighs about 60 g.*

## Figures

| Figure | Original captions → translation | What it tells us |
|---|---|---|
| ![](images/fig-wire-colours.jpg) **fig-wire-colours** | 黑色负极 红色正极 白色TX 黄色RX → *black negative · red positive · white TX · yellow RX* | the pinout; TX/RX are separate wires ([02](02-hardware-and-wiring.md)) |
| ![](images/fig-gears-brass-steel.jpg) **fig-gears-brass-steel** | 金属齿轮 输出轴25T花键前后滚珠轴承 → *metal gears; output shaft 25T spline, front and rear ball bearings* | brass train (left, golden) and steel train (right, silver, with yellow grease) |
| ![](images/fig-limit-pin-variants.jpg) **fig-limit-pin-variants** | 左边2款带限位销子 右边1款不带限位销 → *the 2 versions on the left have a limit pin; the 1 on the right has none* | three gear variants |
| ![](images/fig-pcb-kpower-pb120.jpg) **fig-pcb-kpower-pb120** | (no caption) | board marking **KPower PB120**; two `9926A` MOSFET packages; five pads `R C D + −` (programming header 🔶); the red/black/white wires soldered to the board |
| ![](images/fig-pcb-mcu-board.jpg) **fig-pcb-mcu-board** | 32位单片机主控 → *32-bit microcontroller main control* | the QFN MCU board `DS-P005A V1.0 2024-08`; a Schottky diode on the other board |
| ![](images/fig-internals-two-boards.jpg) **fig-internals-two-boards** | 内部驱动有点区别 / 都是单片机串口 → *the internal driver differs a little / all are microcontroller serial* | two board versions side by side; the DC motor with red/black wires; the 4 wires leaving through the case |
| ![](images/fig-servo-overview.jpg) **fig-servo-overview** | 防水型串口通讯总线舵机 / 重约60克 / 全金属齿轮 滚珠轴承 大扭矩串口舵机 → *waterproof serial-communication bus servo / about 60 g / all-metal gears, ball bearings, high-torque serial servo* | the servo with its long horn |
| ![](images/fig-spline-25t.jpg) **fig-spline-25t** | 6mm直径花键轴 / 25T齿数 / 中间3mm螺纹 → *6 mm diameter spline shaft / 25 teeth / 3 mm thread in the middle* | brass output spline, M3 horn screw |
| ![](images/fig-oring-seal.jpg) **fig-oring-seal** | 25T输出轴/机身接缝都有密封胶圈防水 → *the 25T output shaft and the body seam both have rubber sealing rings — waterproof* | the green O-ring in the lid; brass gear train |
| ![](images/fig-pcb-diode-tx-rx.jpg) **fig-pcb-diode-tx-rx** | (no caption; truncated in the source) | diode **D1 = SK34A** next to pads silk-screened **TX** and **RX** |
| ![](images/fig-variant-labels.jpg) **fig-variant-labels** | 舵机外面标签不同 / 大小一样随机发货 → *the labels on the servos differ / same size, shipped randomly* | housing variants |
| ![](images/fig-dimensions.jpg) **fig-dimensions** | 机身厚度19.6mm / 37.5mm / 40.5mm → *body thickness 19.6 mm / 37.5 mm / 40.5 mm* | dimensions; label `W2116 V21` with a QR code |
| ![](images/fig-brass-vs-steel.jpg) **fig-brass-vs-steel** | 全金属齿轮 / 铜齿款的限位约180度 / 钢齿款的无限位 → *all-metal gears / brass version: limit about 180° / steel version: no limit* | brass spline (left) vs steel spline (right) |
| ![](images/fig-two-variants.jpg) **fig-two-variants** | 舵机有2款规格 / 没有要求就随机发货了 → *the servo has 2 versions / shipped at random if you do not specify* | steel (left) and brass (right) servos with horns |
| ![](images/fig-connector-glue.jpg) **fig-connector-glue** | 拆机胶水固定的 / 红色插头外壳很多掉了 → *fixed with glue when disassembled / the red plug housings have mostly fallen off* | the red 4-pin plug, present on one servo and gone on the other |
| ![](images/fig-labels-back.jpg) **fig-labels-back** | (no caption; truncated in the source) | rear labels: `W2116 V21`-style and a **KPOWER / kpower.com** label with `W2440 V25` |
| ![](images/fig-stock-batch.jpg) **fig-stock-batch** | 库存拆机 / 金属齿轮防水串口总线舵机 → *stock, machine-disassembled / metal-gear waterproof serial bus servos* | six servos from the batch, red plugs on some |

## The author's photos and screenshots

| Image | What it shows |
|---|---|
| ![](images/photo-usb-ttl-adapter.jpg) `photo-usb-ttl-adapter.jpg` | the CH340 adapter used for all tests; header `GND RXD TXD 3V3 VCC 5V`, yellow jumper on 3V3/VCC, dupont wires to the servo |
| ![](images/photo-dupont-to-servo-plug.jpg) `photo-dupont-to-servo-plug.jpg` | four dupont sockets pushed onto the servo's red plug, hot glue behind it |
| ![](images/shot-taobao-detail.jpg) `shot-taobao-detail.jpg` | the Taobao detail page: "25T output shaft / body seam both have rubber rings — waterproof"; **black negative, red positive, white TX, yellow RX**; the board with TX/RX pads and `SK34A`; brass vs steel gear trains |
| ![](images/shot-lens-translation-1.jpg) `shot-lens-translation-1.jpg` | Google Lens translation of the listing: "Internal drivers are a bit different · They are all microcontroller serial ports · Waterproof serial communication bus servo · Weighs approximately 60 grams · All metal gears · Ball shaft, ball bearing · High-torque serial servo motor" |
| ![](images/shot-lens-translation-2.jpg) `shot-lens-translation-2.jpg` | the same with "32-bit microcontroller main control" |
| ![](images/photo-camera-view.jpg) `photo-camera-view.jpg` | what the Astra RGB camera sees: the servo body at the bottom, the horn rising from the left |
| ![](images/calibration-arc-overlay.jpg) `calibration-arc-overlay.jpg` | the tracked horn-tip positions (yellow), the fitted circle (green) and the two extreme angles |

## Original files (`images/`) → figures

| Original | Used for |
|---|---|
| `tb_image_share_1796064450963.png` | fig-wire-colours · fig-gears-brass-steel · fig-limit-pin-variants · fig-pcb-kpower-pb120 |
| `tb_image_share_1796064460416.png` | fig-pcb-mcu-board · fig-internals-two-boards · fig-servo-overview |
| `tb_image_share_1796064469325.png` | fig-spline-25t · fig-oring-seal · fig-pcb-diode-tx-rx |
| `tb_image_share_1796064477294.png` | fig-variant-labels · fig-dimensions · fig-brass-vs-steel |
| `tb_image_share_1796064484532.png` | fig-two-variants · fig-connector-glue · fig-labels-back |
| `tb_image_share_1796064491787.png` | fig-listing-text · fig-stock-batch |
| `IMG-20261201-WA0003.jpg`, `IMG-20261201-WA0004.jpg` | photo-dupont-to-servo-plug · photo-usb-ttl-adapter |
| `Screenshot_20261201_000704.jpg`, `…001701_Google.jpg`, `…001717_Google.jpg` | shot-taobao-detail · shot-lens-translation-1 / 2 |
