# karimono 回路設計案 v0.1

更新日: 2026-12-22

## 1. 設計の位置づけ

本書は47キー磁気式キーボードの回路を、KiCad回路図へ移すための電気的な接続仕様として定義する。部品候補と接続方針を具体化した段階であり、製造データではない。KS-20とセンサーの距離・向き・実測出力、ホットスワップ機構の実装寸法は試作で確定する。

## 2. 全体構成

- MCU: RP2040（裸チップ実装を前提とする候補）
- アナログ磁気センサー: TI DRV5055A3候補 ×47
- アナログMUX: TI CD74HC4067 ×3
- USB: USB Type-C USB 2.0 device
- 電源: USB VBUS 5Vから3.3Vを生成
- キー数: 47
- 走査: MUXのアドレス線4本を共有し、3個のMUXを並列に選択。1アドレスあたり最大3センサーの信号をMUX出力へ同時に出すが、RP2040のADC変換は3入力を順番に行う。

## 3. センサー部

### 3.1 候補部品

| 項目 | 候補 |
|---|---|
| スイッチ | Gateron KS-20 Dual-rail Magnetic Orange HE |
| Hallセンサー | TI DRV5055A3 |
| センサー電源 | 3.3V |
| センサー出力 | 各キーごとにMUXの1入力へ接続 |
| デカップリング | 各センサーのVCC-GND間に100nFを近接配置する案 |

Gateronの製品仕様では、KS-20は磁気式キーボード用で、N極をPCB側へ向ける仕様。全ストロークの磁束値は初期75±15Gs、底打ち700±80Gsとされる。

DRV5055は3.3V/5V動作、VCC/2を静止出力とするアナログHallセンサー。TIデータシートの3.3V条件でA3の代表感度は15mV/mT（規格値14.3〜15.8mV/mT）、線形磁界範囲は±88mT。A3のDBZ/SOT-23-3端子はpin 1=VCC、pin 2=OUT、pin 3=GND。KS-20の公称磁束をそのままセンサー位置での磁束とみなすことはできないため、A3は初期候補であって確定部品ではない。

### 3.2 センサー配線

各キーのDRV5055:
- VCC → +3V3_SENSOR
- GND → GND
- VOUT → 対応するCD74HC4067のCx入力

センサーの向きは検出軸とKS-20の磁束方向が一致するようにする。パッケージの向き・基板面からの高さ・スイッチ中心からのXY位置は、実寸図と実測で決定する。

## 4. アナログMUX部

### 4.1 部品と接続

CD74HC4067 ×3（24ピン版の端子番号は `hardware/ic-pinout-reference.md` 参照）:
- pin 24 VCC → +3V3_SENSOR（各ICに100nFを近接配置）
- pin 12 GND → GND
- pin 10 S0 / pin 11 S1 / pin 14 S2 / pin 13 S3 → 3個共通のMCU GPIO
- pin 15 E → 3個共通のMUX_EN信号（HIGHで無効、LOWで有効）
- pin 1 COMMON I/O → MCU ADCへ個別接続
- I0〜I15 → 各HallセンサーOUTへ接続

| MUX | SIG接続 | 使用入力 |
|---|---|---:|
| MUX1 | RP2040 GPIO26 / ADC0 | 16 |
| MUX2 | RP2040 GPIO27 / ADC1 | 16 |
| MUX3 | RP2040 GPIO28 / ADC2 | 15 |

CD74HC4067のHCタイプの推奨電源範囲は2〜6Vであり、3.3V動作に対応する。ENはHIGHで全チャネルが無効になる。MUXとセンサーはTPS22918経由の+3V3_SENSORで給電し、USB列挙完了後に電源投入する。アナログ信号がRP2040 ADCの電源レールを超えないようにする。

### 4.2 MUX制御

- S0 → GPIO2
- S1 → GPIO3
- S2 → GPIO4
- S3 → GPIO5
- MUX_EN → GPIO6

ENはアクティブHIGHで全スイッチ無効となるため、10kΩで+3V3_SENSORへプルアップし、センサー電源が入った直後も無効状態にする。USB列挙前はセンサー電源自体をOFFにする。ファームウェア初期化後にGPIO6をLOWにして有効化する。S0〜S3は各10kΩでGNDへプルダウンし、起動中のアドレスを安定させる。

MUX1 ch0〜15、MUX2 ch0〜15、MUX3 ch0〜14を使用する。未使用MUX3 ch15は割り当てない。

### 4.3 ADC入力周辺

各SIGからADCピンまでの配線を短くし、3系統を互いに分離して引き回す。ADC直前に小容量のRCフィルタ用フットプリントを設ける（初期実装候補: 100Ω直列、1nF対GND）。実際の容量と走査待ち時間は、MUX切替後の整定波形とADCノイズを測定して決める。大きなコンデンサを初期値で固定しない。

## 5. MCU / USB / 電源

### 5.1 MCU候補

RP2040裸チップを使用する場合、以下を回路に含める:
- RP2040本体
- QSPI NOR Flash（容量候補2〜16MB。ファームウェア容量を見て確定）
- 12MHz水晶振動子と負荷容量（データシート推奨回路に従う）
- VDD/VDD_USB/VREG_VIN/VREG_VOUTの電源接続と各デカップリング
- RUNリセット回路
- BOOTSEL用スイッチまたはテストパッド
- SWDIO/SWCLK/GNDテストパッド

RP2040 QFN-56ではUSB_DM=pin 46、USB_DP=pin 47。各データ線に27Ω直列抵抗を配置し、USB-Cコネクタ側に低容量ESD保護を置く。USB D+/D−のコネクタA/B端子をそれぞれまとめ、MCUとコネクタの間に直列抵抗を入れる。

### 5.2 USB Type-C

USB 2.0 deviceとして接続:
- USB-C A4/A9/B4/B9相当のVBUS → +5V_USB
- GND端子 → GND
- CC1 → 5.1kΩ → GND
- CC2 → 5.1kΩ → GND
- D+端子はA側/B側を適切にまとめてUSB_DPへ
- D−端子はA側/B側を適切にまとめてUSB_DMへ
- シェルは筐体/基板GNDへの接続方針をEMC設計で決定
- D+/D−は差動ペアとして短く、等長に近づけ、分岐・スタブを避ける

USB-Cコネクタはユーザー指定どおりESC・数字列の上側に置く。

### 5.3 電源

- VBUS 5Vに入力保護（リセッタブルヒューズ候補）を設ける。
- 5Vから3.3V LDOで+3V3_MAINを生成する。
- TPS22918DBVRを+3V3_MAINと+3V3_SENSORの間に置き、GPIO8でセンサー/MUX電源を制御する。
- USB列挙完了前はセンサー電源をOFFにし、`tud_mounted()`確認後にONにする。GPIO8には100kΩプルダウンを設ける。
- TPS22918のVIN-GND間に1uF以上を配置。VOUT側の容量とCT端子は立上り時間・突入電流を考慮して決める。
- DRV5055A3は3.3V時にtyp 2mA、max 4mAのため、47個分で約94〜188mA。これにMUX3個、RP2040、Flash、USB周辺回路の消費を加算する。LDOはセンサー47個、MUX3個、RP2040、Flashを含む負荷電流と熱損失を満たすものを選ぶ。500mAクラスを初期候補とするが、全負荷・USB供給条件を積算して最終決定する。
- +3V3_MAINはMCU/Flashへ分配し、+3V3_SENSORは47個のセンサーと3個のMUXへ分配する。各IC近傍にデカップリングを配置する。
- USB VBUSと3.3Vを混同しない。ADC入力へ5Vを入れない。

RP2040 QFN-56の実端子番号は `hardware/mcu-pin-assignment.csv` に記載。GPIO2〜GPIO6はpin 4〜8、GPIO26〜GPIO28はpin 38〜40。RP2040のADCは単一変換器を内部MUXで切り替える方式であり、GPIO26〜28の3入力を同時変換するものではない。

## 6. MCU GPIO割当案

| RP2040 GPIO | 機能 |
|---|---|
| GPIO2 | MUX S0 |
| GPIO3 | MUX S1 |
| GPIO4 | MUX S2 |
| GPIO5 | MUX S3 |
| GPIO6 | MUX_EN |
| GPIO7 | ステータスLED（任意） |
| GPIO8 | SENSOR_PWR_EN（TPS22918 ON） |
| GPIO8 | SENSOR_PWR_EN（TPS22918 ON） |
| GPIO26 / ADC0 | MUX1 SIG |
| GPIO27 / ADC1 | MUX2 SIG |
| GPIO28 / ADC2 | MUX3 SIG |
| GPIO24 | 予備入力/基板識別（未使用可） |
| GPIO25 | 予備GPIO（未使用可） |

USBはRP2040専用USB端子を使う。GPIO割当はRP2040裸チップの候補であり、モジュール採用へ変更する場合はモジュールの引き出し端子に合わせて再割当する。

## 7. 初期BOM候補

| Ref | 部品 | 数量 | 状態 |
|---|---|---:|---|
| U1 | RP2040 | 1 | 候補 |
| U2 | QSPI NOR Flash (W25Q128JVSIQ候補) | 1 | 128Mbit候補。正式採用前に電圧・パッケージ確認 |
| Y1 | ABM8-272-T3 12MHz crystal | 1 | Raspberry Pi推奨候補。15pF×2、1kΩ直列抵抗も候補 |
| U3-U5 | CD74HC4067 | 3 | 候補確定 |
| Cmux | 100nF X7R | 3 | 各MUXのVCC-GND間に配置 |
| U6-U52 | DRV5055A3 | 47 | 磁束/配置試験前の候補 |
| J1 | USB Type-C receptacle | 1 | USB2.0 device対応 |
| U53 | NCP1117ST33T3G 3.3V LDO | 1 | 1A SOT-223候補。熱設計を要確認 |
| U54 | TPS22918DBVR load switch | 1 | USB列挙後に+3V3_SENSORを投入 |
| D1 | USB D+/D− ESD protector | 1 | 低容量品 |
| F1 | Resettable fuse | 1 | 電流定格未確定 |
| Rcc1/Rcc2 | 5.1kΩ | 2 | CC pull-down |
| Rusb1/Rusb2 | 27Ω | 2 | USB直列 |
| Rmux_en | 10kΩ | 1 | +3V3_SENSORへのMUX_EN pull-up |
| R_PWR_EN | 100kΩ | 1 | GPIO8 pulldown、電源起動時OFF |
| Rs0-Rs3 | 10kΩ | 4 | MUXアドレスpull-down |
| Radc1-Radc3 | 100Ω | 3 | ADCフィルタ候補 |
| Cadc1-Cadc3 | 1nF | 3 | ADCフィルタ候補 |
| Csensor | 100nF | 47 | +3V3_SENSORの各センサー近傍 |
| C_PWR_IN | 47uF X7R 10V | 2 | TPS22918 VIN近傍。DCバイアス後の実効容量を確認 |
| C_PWR_OUT | 1uF X7R | 1 | +3V3_SENSOR出力。センサー近傍容量と合算して評価 |
| C_PWR_CT | 470pF C0G | 1 | TPS22918 CT立上り時間設定候補 |
| Cdec | 各種 | 複数 | MCU/Flash/LDOの推奨値に従う |
| SW1 | BOOTSEL | 1 | 実装またはテストパッド |
| SW2 | RESET | 1 | 実装またはテストパッド |

## 8. 製造前に解決する項目

1. KS-20の実寸・端子配置・磁石位置をメーカー図面で確定する。
2. KS-20対応のホットスワップソケット/接点部品の型番とフットプリントを確定する。一般的なMX機械式スイッチ用ソケットが使えるとは仮定しない。
3. DRV5055A3の検出軸とKS-20の磁束方向、距離、ストローク全域の出力を実測する。A3/A4等の選択を確定する。
4. 47個のセンサー電流を積算し、LDOの熱・USB列挙前後の電流予算を確定する。
5. MUX切替後の整定時間、ADCノイズ、全キー走査周期を試作で測定する。
6. KiCadシンボル/フットプリントとERC/DRCを確認し、製造用Gerberを生成する。

## 9. 参照資料

- Gateron KS-20製品仕様: https://www.gateron.com/products/gateron-ks-20-dual-rail-magnetic-orange-switch-sat
- TI DRV5055データシート: https://www.ti.com/lit/ds/symlink/drv5055.pdf
- IC端子番号対応表: `hardware/ic-pinout-reference.md`
- TI CD74HC4067製品情報/データシート: https://www.ti.com/product/CD74HC4067
- RP2040データシート: https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf

電源シーケンス詳細: `hardware/sensor-power-sequencing.md`。
