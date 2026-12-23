# 電気設計の基本方針

更新日: 2026-12-23

## 1. 対象と設計状態

- 正本レイアウト：`docs/key-layout-draft.csv`
- キー数：47キー（USB-Cコネクタを除く）
- スイッチ：Gateron KS-20系磁気式スイッチを候補とする。White/Orange等の製品バリエーションと注文型番は未確定。
- センサー：1キーにつき線形アナログHallセンサー1個を配置する案。
- MCU：RP2040。
- MUX：CD74HC4067を3個使用し、47個のセンサー出力を3系統へ集約する案。
- 接続：USB Type-C USB 2.0 Device。
- 必須機能：押下位置検出、キーごとの校正、可変アクチュエーション、Rapid Trigger、USB HID。

本書は電気設計の基準案であり、回路図・PCB製造データではない。部品候補の確定と製造リリースにはメーカー資料照合、電源計算、実測、ERC/DRCが必要。

## 2. 磁気式スイッチ

### Gateron KS-20系（候補）

KS-20系を対象候補とする。現時点でWhite/Orange等の製品バリエーションが資料間で混在しているため、色名や磁束仕様を確定値として扱わない。

確定前にメーカーの該当注文型番の資料から、次を照合する。
- 外形寸法、端子・接点寸法、プレート適合寸法
- 磁石の位置、極性、磁束方向
- 全ストローク、初期位置と底打ち位置の磁束情報
- 推奨PCB・プレート条件
- スイッチを交換可能にする接点・保持構造

磁気式スイッチ用のホットスワップ機構は、通常のMX接点用ソケットがそのまま使えると仮定しない。電気接点と機械保持を分けて設計する。

## 3. Hallセンサー

### TI DRV5055A3（暫定候補）

詳細回路案 `docs/circuit-design-v0.1.md` と端子表 `hardware/ic-pinout-reference.md` ではDRV5055A3DBZRを候補としている。以前の初期案にはA4の記載も残っていたため、本書ではA3を設計検討上の暫定候補に統一する。ただし、採用確定ではない。

確認事項：
- 実際のスイッチ磁石とセンサー間距離で出力が飽和しないこと。
- センサーの検出軸と磁束方向が一致すること。
- 47個の出力がRP2040 ADC入力範囲内に収まること。
- 3.3V電源時の最大電流を47個分積算し、MUX・MCU・Flash等を加えた電源予算を満たすこと。
- センサーの発注型番、パッケージ、フットプリント、向きを照合すること。

A3/A4の最終選択は、メーカー資料と実測に基づいて決める。

## 4. MCU・アナログ入力

### RP2040 + CD74HC4067 ×3

暫定構成：
- MCU：RP2040裸チップ。
- MUX：TI CD74HC4067 16:1を3個。
- センサー：47個。
- MUX入力：48ch中47ch使用、1ch未使用。
- MUXアドレス線S0〜S3は3個で共有。
- 各MUXのCOMMON出力をRP2040 GPIO26/ADC0、GPIO27/ADC1、GPIO28/ADC2へ接続。
- 3系統のADC変換は同時ではなく、RP2040内部ADCを順次切り替えて取得する。

現在の割当正本：
- キーとMUXチャンネル：`hardware/sensor-mux-assignment.csv`
- MCU GPIO・QFN端子：`hardware/mcu-pin-assignment.csv`
- MUX端子番号：`hardware/ic-pinout-reference.md`

MUX切替後の整定時間、ADCノイズ、クロストーク、全47キー走査周期は実機測定で確定する。ADC前段RC値はフットプリントを用意する暫定値であり、測定前に固定値として扱わない。

## 5. 電源・USB

現行の接続案：
- USB-C VBUSから+5V_USBを取得。
- PTC等の入力保護を経て3.3Vレギュレータで+3V3_MAINを生成。
- TPS22918で+3V3_SENSORをスイッチし、HallセンサーとMUXへの給電を制御する。
- USB-C CC1/CC2には各5.1kΩのRdを設ける。
- USB D+/D−にはRP2040リファレンスに基づく直列抵抗と低容量ESD保護を設ける。
- USBデータ線は差動ペアとして短く配線し、リターンパスを確保する。

未確定事項：
- 47センサー、MUX、RP2040、Flash、USB周辺を含む最大負荷電流。
- LDOの損失・温度上昇・入力電圧条件。
- USBホストからの許容電流と起動時突入電流。
- PTC、ESD保護素子、USB-Cコネクタの正確な注文型番。
- センサー電源の起動・停止時にADCやGPIOへ逆流しないこと。

## 6. ファームウェア

PMKを本機の採用ファームウェアとして扱わない。リポジトリにはRP2040向けの専用ファームウェアがあり、以下のソフトウェア機能を実装済み。
- センサー走査・校正の基盤
- 可変アクチュエーションとRapid Trigger処理
- USB HID入力
- USB Feature Reportによる設定取得・変更
- PC GUIからの校正、Rapid Trigger、キーマップ設定
- Flashへの設定保存とschema v2からv3への互換読み込み

ホストテストとRP2040 UF2ビルドはActions #278で成功。ただし、実基板でのセンサー生値・走査周期・ノイズ・校正・Rapid Trigger・USB設定通信・Flash実書込みは未検証。ファームウェアのビルド成功を実機動作保証とみなさない。

## 7. 回路図・PCBの現状

- `hardware/schematic/rp2040-core-reference.kicad_sch` はRP2040コアの参考回路であり、karimono専用の完成回路図ではない。
- `hardware/schematic/hall-mux-reference-20key.kicad_sch` は20キーの参考回路であり、47キー用の完成回路図ではない。
- `hardware/karimono-sensor-netlist.xml` はセンサー/MUXの接続検討用ネットリストであり、完全なKiCad回路図や製造データではない。
- karimono専用の全回路図、PCB、Gerber、ドリル、部品実装データは未完成。

## 8. 回路図作成・製造前の必須検証

1. KS-20の正確な注文型番、外形、磁石位置・極性、端子寸法を確定。
2. 磁気式スイッチに適合するホットスワップ接点・保持構造を確定。
3. DRV5055A3/A4の選択、検出軸、センサー高さ・XY位置を実測。
4. 47センサーと周辺回路の電流予算、LDO損失・熱設計を確定。
5. RP2040、Flash、USB-C、保護回路をメーカー推奨回路と照合。
6. MUX切替後の整定時間、ADCノイズ、全キー走査周期を測定。
7. KiCadシンボル・フットプリントと発注型番を照合し、ERC/DRCを実行。
8. 試作基板で全47キー、校正、Rapid Trigger、USB通信、Flash保存・復元を検証。

## 9. 参照資料

- キー配置：`docs/key-layout-draft.csv`
- 回路接続案：`docs/circuit-design-v0.1.md`
- 部品候補：`hardware/bom-candidate.csv`
- MCU端子割当：`hardware/mcu-pin-assignment.csv`
- センサー/MUX割当：`hardware/sensor-mux-assignment.csv`
- IC端子対応：`hardware/ic-pinout-reference.md`
- KiCad資料の状態：`hardware/schematic/README.md`
