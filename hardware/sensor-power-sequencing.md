# Hallセンサー電源のUSB列挙後シーケンス

更新日: 2026-12-23

## 目的

USB 2.0の列挙完了前に47個のDRV5055A3を一斉に給電しない。TI DRV5055-Q1 Rev.Eの3.0〜3.63V条件では1個あたり6mA typ / 10mA maxであり、47個では282mA typ / 470mA maxとなる。列挙前のバス電流上限100mAを超えるため、RP2040本体だけを先に起動し、USB configuration完了後にHallセンサーとMUXの電源を投入する案を記録する。

## 電源構成

- `+3V3_MAIN`: RP2040、QSPI Flash、USB周辺回路
- `+3V3_SENSOR`: TPS22918経由で供給するDRV5055A3 ×47とCD74HC4067 ×3
- TPS22918: `TPS22918DBVR`（SOT-23-6）候補。これは47キー版の旧電源案であり、9キー試作のTPS22919DCKRとは別部品・別回路。相互に読み替えない。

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

USB 2.0 bus-powered deviceとして、列挙後の最大消費電流を500mAで申告する。Hallセンサーだけで282mA typ / 470mA maxを消費する。470mA max時に500mA枠へ残るのは30mAであり、RP2040、Flash、MUX、負荷スイッチ等の電流を含めると成立しない可能性が極めて高い。現時点でUSB 500mA以内に収まる設計とは判定しない。47キー版は総負荷の実測・積算とUSB給電条件の再設計が完了するまで電源方式未承認とする。列挙前はセンサー電源をOFFにし、100mA以内で起動すること。

## 参照

- TI TPS22918 product page: https://www.ti.com/product/TPS22918
- TI TPS22918 datasheet: https://www.ti.com/lit/ds/symlink/tps22918.pdf

## 47キー版の3.3V電源方式（2026-12-23更新）

従来のNCP1117ST33T3Gを5Vから3.3Vへ直接降圧するLDO案は、47個のDRV5055最大電流だけで約0.799Wの損失となるため、採用未承認とする。最小サイズパッド条件のSOT-223熱抵抗は160°C/Wであり、実装基板の放熱条件が未評価のまま使用しない。

47キー版はUSB-C VBUSから3.3V Buckで+3V3_MAINを生成し、RP2040とFlashを起動する構成を第一候補として評価する。暫定候補はTI TPS62162DSGR（3.3V固定、最大1A、WSON 2mm×2mm）。候補であって確定部品ではない。

- +3V3_MAIN: Buck出力。RP2040、QSPI Flash等へ供給。
- +3V3_SENSOR: +3V3_MAINからTPS22918経由で供給。USB configuration完了後に有効化。
- TPS22918は47キー版の旧案を継続評価する。9キー試作TPS22919DCKRとは別部品。
- Buckの出力電流、効率、温度、USB入力電流、ADCへのスイッチングノイズ影響を実測するまで電源設計は未承認。
- 詳細は [47キー版 電源方式の再設計検討](47key-power-architecture-review.md) を参照。

