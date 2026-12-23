# Picoモジュール接続統合の設計確認

更新日: 2026-12-23
対象ブランチ: `hardware/9key-magnetic-interference-test`

## 1. 既存KiCadデータの現状

既存の `hardware/schematic/karimono-9key-sensor-mux.kicad_sch` は9個のDRV5055、3個のCD74HC4067、TPS22919、デカップリング、MUX_ENプルアップを含むHall/MUX回路図である。KiCadシンボル上のJ1は `RP2040_IO` という11信号の論理インターフェースで、Pico実物の40ピンフットプリントではない。

したがって、既存の回路図を「RP2040本体・USBまで統合済み」とは扱わない。今回作成した `9key-pico-physical-pin-map.csv` は、この論理J1信号をPicoの物理ピンへ割り当てるための接続表である。

## 2. Pico物理ピンの割当

| Pico物理ピン | 信号 | karimonoネット |
|---:|---|---|
| 4 | GP2 | MUX_S0 |
| 5 | GP3 | MUX_S1 |
| 6 | GP4 | MUX_S2 |
| 7 | GP5 | MUX_S3 |
| 9 | GP6 | MUX_EN |
| 11 | GP8 | SENSOR_PWR_EN |
| 31 | GP26 / ADC0 | ADC0_GPIO26 |
| 32 | GP27 / ADC1 | ADC1_GPIO27 |
| 34 | GP28 / ADC2 | ADC2_GPIO28 |
| 36 | 3V3(OUT) | 3V3 |
| 3, 8, 13, 18, 23, 28, 33, 38 | GND | GND |

全40ピンはCSVに記載し、未使用ピンを予約扱いとして明示した。

## 3. 配線上の重要な訂正

前回追加した `9key-integrated-carrier-netlist.csv` は、既存回路図の部品番号と配置表に対するセンサー参照が一部逆になっていた。また、U1をPicoとセンサーの両方に使うような参照番号衝突があった。今回の改訂で以下に統一した。

- U1〜U9: Hallセンサー（SW1〜SW9に対応）
- U10〜U12: CD74HC4067
- U13: TPS22919
- J1: 既存KiCad図面上のRP2040_IO論理コネクタ
- Pico物理ピンは別CSVで明示

MUXチャンネルとキーの対応は既存配置表・ファームウェアに合わせる。

| MUX | CH0 / pin9 | CH1 / pin8 | CH2 / pin7 | COM / pin1 |
|---|---|---|---|---|
| U10 / ADC0 | key7 / U1 | key4 / U4 | key1 / U7 | GP26 |
| U11 / ADC1 | key8 / U2 | key5 / U5 | key2 / U8 | GP27 |
| U12 / ADC2 | key9 / U3 | key6 / U6 | key3 / U9 | GP28 |

## 4. 次のKiCad作業

1. 既存J1の11信号論理インターフェースを、Picoの2×20ヘッダーに対応する回路図シンボル/コネクタへ置換するか、別の2×20コネクタを追加して信号名を接続する。
2. Picoモジュールの実寸・ヘッダー方向・USBコネクタ突出量を公式図面と照合する。
3. 3V3(OUT)、GND、VBUS、VSYSの電源経路を確認し、USB VBUSを3V3へ誤接続しない。
4. 既存Hall/MUX回路図のネット名と新しいPicoコネクタのネット名を一致させる。
5. KiCad CLIで回路図読み込み、ネットリスト出力、ERCを実行し、J1の全使用信号が正しいPicoピンへ接続されたことを確認する。
6. その後にPCB配置・配線へ進む。

## 5. 製造可否

このCSVと文書はピン割当を明確化した設計資料であり、KiCad回路図の置換・ERC・PCB DRCを完了したものではない。製造発注はまだ不可。


## 6. Picoモジュールを回路図へ統合（更新）

`MOD1` として40ピンのRaspberry Pi Picoシンボルを追加し、抽象コネクタJ1を削除した。Pico物理ピンのうち、使用するGPIO/ADCと電源/GNDを実ネットへ接続し、未使用ピンはno-connectで明示した。ネットリスト検証スクリプトはMOD1の実ピン番号を直接検証する。

| Pico物理ピン | 信号 | 接続先 |
|---:|---|---|
| 4, 5, 6, 7 | GP2, GP3, GP4, GP5 | MUX_S0〜S3 |
| 9 | GP6 | MUX_EN |
| 11 | GP8 | SENSOR_PWR_EN |
| 31, 32, 34 | GP26/ADC0, GP27/ADC1, GP28/ADC2 | U10/U11/U12 COM |
| 36 | 3V3(OUT) | +3V3 |
| 3, 8, 13, 18, 23, 28, 33, 38 | GND/AGND | GND |

Picoの3V3_EN pin37はVSYSへ100kΩで内部プルアップされているため、通常動作では外部配線しない。ADC_VREF pin35はPico基板上で3V3からフィルタされる。USBはPico上のMicro-USBコネクタを使用し、VBUS pin40とVSYS pin39はキャリア側で未接続とする。<Cite refs={["turn953180search24","turn953180search25"]}/>

フットプリントはKiCad標準 `Module:RaspberryPi_Pico_Common_THT` を割り当てた。Pico H等の実装方式、ヘッダー/ソケットの実物寸法、USBコネクタ外周クリアランスをPCB配置前に照合する。基板配置・配線・DRCは未完了。
