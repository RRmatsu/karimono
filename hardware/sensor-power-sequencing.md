# Hallセンサー電源のUSB列挙後シーケンス

更新日: 2026-12-22

## 目的

USB 2.0の列挙完了前に47個のDRV5055A3を一斉に給電すると、センサーだけで最大188mAとなり、列挙前のバス電流上限100mAを超える可能性がある。そこでRP2040本体だけを先に起動し、USB configuration完了後にHallセンサーとMUXの電源を投入する。

## 電源構成

- `+3V3_MAIN`: RP2040、QSPI Flash、USB周辺回路
- `+3V3_SENSOR`: TPS22918経由で供給するDRV5055A3 ×47とCD74HC4067 ×3
- TPS22918: `TPS22918DBVR`（SOT-23-6）候補

## TPS22918端子接続

| pin | 信号 | 接続 |
|---:|---|---|
| 1 | VIN | +3V3_MAIN |
| 2 | GND | GND |
| 3 | ON | RP2040 GPIO8 / SENSOR_PWR_EN |
| 4 | CT | 立上り時間設定。初期試作ではデータシートに従って値を決める |
| 5 | QOD | pin 6 VOUTへ接続し、出力放電を有効化する案 |
| 6 | VOUT | +3V3_SENSOR |

- GPIO8はRP2040 QFN-56 pin 11。
- ONはActive High。100kΩでGNDへプルダウンし、リセット中・USB列挙前は必ずOFF。
- VIN-GND間に47uF X7R 10Vを2個近接配置する初期案（TIはVIN側容量をVOUT側より十分大きくし、約10:1を推奨）。実効容量は3.3V DCバイアスで確認する。
- VOUT側に1uFを配置し、47個の100nFセンサー近傍コンデンサと3個のMUXデカップリングを合わせた容量を考慮する。
- CT-GND間に470pF C0Gを初期候補とする。TIの代表値では3.3V時の立上りは約0.85ms。電源降下・突入電流を実測して調整する。
- QODをVOUTへ直結すると内部放電抵抗が有効になる。TIは内部QODのみの場合、総負荷容量を200uF以下とするよう注意している。センサー47個の100nF、MUX3個の100nF、出力1uFを合わせた約6uFはこの上限内。
- 47個のセンサーと3個のMUXのVCCはすべて+3V3_SENSORへ接続。
- MUX_ENは+3V3_SENSOR側へプルアップして、電源投入直後は無効状態にする。RP2040 GPIO6が安定してからLOWへしてMUXを有効化する。

## 起動シーケンス

1. USB VBUSで+3V3_MAINを起動する。GPIO8の外付けプルダウンでセンサー電源はOFF。
2. RP2040がTinyUSBを初期化し、USB HID deviceとして列挙する。
3. `tud_mounted()` がtrueになったことを確認する（USB configuration完了）。
4. GPIO8をHIGHにし、TPS22918をON。
5. +3V3_SENSORの立上りを待つ。
6. MUX_ENをLOWにしてMUXを有効化し、ADC走査を開始する。
7. USBが切断されたらMUXを無効化してからGPIO8をLOWにし、センサー電源をOFFにする。

## USB Configuration Descriptor

USB 2.0 bus-powered deviceとして、列挙後の最大消費電流を500mAで申告する。実際の合計電流（RP2040、Flash、47センサー、MUX、負荷スイッチ等）は500mA未満に収める。列挙前はセンサー電源をOFFにし、100mA以内で起動すること。

## 参照

- TI TPS22918 product page: https://www.ti.com/product/TPS22918
- TI TPS22918 datasheet: https://www.ti.com/lit/ds/symlink/tps22918.pdf

本回路は候補設計。実機でUSB電流、立上り、センサー電圧降下、発熱を測定してから確定する。
