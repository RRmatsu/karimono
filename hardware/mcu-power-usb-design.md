# RP2040・USB-C・電源 回路接続案 v0.1

更新日: 2026-12-22

この資料はRP2040裸チップを使う前提の電源・USB・クロック周辺の接続要求を整理したもの。KiCadの正式なシンボル接続・フットプリント・ERCは未作成であり、製造データではない。

## 電源ツリー

USB-C VBUS (5V)
  -> F1 リセッタブルヒューズ（定格は電流予算後に選定）
  -> +5V_PROTECTED
  -> U53 TPS62162DSGR（Buck候補）
  -> +3V3_MAIN
      -> RP2040 IOVDD / USB_VDD / ADC_AVDD / VREG_VIN
      -> QSPI Flash
      -> U54 TPS22918 load switch（GPIO8で制御）
          -> +3V3_SENSOR
              -> 47個のDRV5055A3
              -> 3個のCD74HC4067

RP2040 QFN-56電源端子（RP2040 Datasheet Release 13）:
- pin 1/10/22/33/42/49 IOVDD -> +3V3_MAIN
- pin 43 ADC_AVDD -> +3V3_MAIN
- pin 48 USB_VDD -> +3V3_MAIN
- pin 44 VREG_VIN -> +3V3_MAIN
- pin 45 VREG_VOUT -> +1V1_CORE
- pin 23/50 DVDD -> +1V1_CORE
- pin 19 TESTEN -> GND

RP2040内部コアレギュレータ:
- VREG_VOUTをDVDDへ接続し、+1V1_COREを構成する。
- VREG_VINとVREG_VOUTへ各1uFを近接配置。
- IOVDD x6、DVDD x2、USB_VDD、ADC_AVDDへ各100nFを近接配置（合計10個）。
- TESTENはGNDへ接続
- GND端子/露出パッドは推奨レイアウトに従う

## 電流予算の初期値

| 負荷 | 電流見積もり |
|---|---:|
| DRV5055A3 ×47 | 282mA typ / 470mA max |
| CD74HC4067 ×3 | データシートとスイッチング条件で積算 |
| RP2040 + Flash | 実動作条件で積算 |
| USB ESD/LED等 | 実装部品に応じて積算 |

従来のNCP1117ST33T3G LDO案は、Hallセンサーだけで最大470mA、5V→3.3V時の損失概算0.799Wとなるため採用しない。U53はTPS62162DSGR（3.3V固定、1A Buck）を暫定候補とし、入力10uF・出力22uF・2.2uHインダクタを初期候補とする。部品値・電流余裕・効率・温度・USB入力電流・ADCノイズを確認するまで確定しない。詳細は `47key-power-architecture-review.md` を参照。

## Hallセンサー電源制御

47個のDRV5055A3とCD74HC4067×3は、TPS22918DBVR（SOT-23-6）を通した+3V3_SENSORで給電する。TPS22918は1〜5.5V入力、2A連続電流、3.3V時typ 53mΩの候補。GPIO8でONを制御し、100kΩプルダウンによりUSB列挙前はOFFとする。詳細は `hardware/sensor-power-sequencing.md` を参照。

## USB-C USB 2.0 device

- USB-C receptacleのVBUS端子を+5V_USBへ。
- CC1とCC2にそれぞれ5.1kΩ RdをGNDへ。
- USB-CのA側/B側のD+をまとめUSB_DPへ、D−をまとめUSB_DMへ（コネクタの端子表に従って配線）。
- RP2040 USB_DP/USB_DMにそれぞれ27Ω直列抵抗を配置。
- D+/D−コネクタ近傍に低容量USB2.0 ESD保護を配置。
- D+/D−は差動ペアとして連続したGNDリファレンス面上に配線。
- VBUSをRP2040の3.3V電源へ直接接続しない。
- USBシェルのGND接続は筐体/EMC方針に合わせて決定。

## クロック・Flash・デバッグ

- XIN/XOUTにABM8-272-T3（12MHz、CL=10pF、ESR最大50Ω）を候補として接続する。
- Raspberry PiのRP2040ハードウェア設計例に従い、各側15pF C0G、XOUT側に1kΩ直列抵抗を初期候補とする。基板寄生容量を含め、発振起動・ドライブレベルを試作で確認する。
- QSPI_CS_N、QSPI_SCLK、QSPI_SD0〜SD3を外部QSPI NOR Flashへ接続。
- FlashはRP2040推奨回路と対応電圧の部品を選ぶ。容量はファームウェアと設定領域の見積後に決定。
- RUNにリセットスイッチ（またはテストパッド）を設ける。
- BOOTSELはFlashのQSPI_SS_Nを起動時にGNDへ引ける構成とし、押しボタンまたはテストパッドを設ける。
- SWDIO、SWCLK、GND、3V3のデバッグパッドを設ける。
- GPIO2〜GPIO6、GPIO26〜GPIO28は現行MUX割当を維持し、GPIO8をTPS22918のSENSOR_PWR_ENへ使用する。

## 設計の注意

RP2040のGPIO26〜GPIO28はADC0〜ADC2だが、内部ADCは1個の変換器をアナログMUXで切り替えて使う。3個のCD74HC4067出力を同時サンプルするわけではなく、ADC0/1/2をソフトウェアで順番に変換する。走査遅延は実測して評価する。

## 参照資料

- Raspberry Pi RP2040 datasheet: https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf
- RP2040 hardware design with RP2040: https://datasheets.raspberrypi.com/rp2040/hardware-design-with-rp2040.pdf

## 参照資料（部品選定）

- Raspberry Pi RP2040 Hardware Design: https://pip-assets.raspberrypi.com/categories/814-rp2040/documents/RP-008279-DS-2-hardware-design-with-rp2040.pdf
- Raspberry Pi RP2040 Datasheet: https://pip-assets.raspberrypi.com/categories/814-rp2040/documents/RP-008371-DS-2-rp2040-datasheet.pdf
