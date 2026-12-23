# KiCad回路図

## 6キー統合検証基板（次に作成する設計対象）

設計仕様: [6キー統合検証基板 設計仕様 v0.1](../6key-integrated-prototype-spec.md)  
キー/MUX割当: [6キー試作キー・MUX割当](../6key-prototype-key-mux-assignment.csv)  
接続表: [6キー試作ネットリスト](../6key-prototype-netlist.csv)

6キーは47キー配置のQ/W/E/R/T/Yを横一列に採用し、現行47キー割当のMUX1/2/3のCH4・CH5をそのまま使います。S0-S3とENは3個のMUXで共通、各MUX出力はRP2040 GPIO26/27/28へ接続します。RP2040のADC変換器は共用のため、3系統は順次変換します。

次に作成するKiCad成果物は、6個のHallセンサー・3個のCD74HC4067・3系統ADC・センサー電源制御を含む統合回路図とPCBです。現時点ではKiCad回路図/PCBの完成やERC/DRC合格を意味しません。

## RP2040コア参考回路

- ファイル: `rp2040-core-reference.kicad_sch`
- プロジェクト: `rp2040-core-reference.kicad_pro`
- KiCad version: 7系で作成された参考設計
- 参考元: https://github.com/janelia-kicad/RP2040_minimal
- ライセンス・帰属: `../THIRD_PARTY_NOTICES.md`

この回路図はRP2040、QSPI Flash、12MHz水晶、USB Micro-B、NCP1117系3.3V電源の最小構成を示す参考回路です。karimonoのUSB-Cコネクタや47個のHallセンサー、MUXはまだ統合していません。

## Hall/MUX参考シートの注意

`hall-mux-reference-20key.kicad_sch` は20個のDRV5055A3系センサーと2個のCD74HC4067SM（SSOP-24）を使うCC0参考設計です。karimonoのBOM候補はCD74HC4067M96（SOIC-24）なので、参考シートのMUXフットプリントをそのまま採用しません。ICの論理端子は同じでも、実装パッケージは発注型番と照合します。

## karimonoへの適用方針

1. RP2040 QFN-56、QSPI Flash、12MHzクロック、SWD/RESET/BOOTSELの基本構成を参照する。
2. USB Micro-BをUSB-C receptacleへ置換し、CC1/CC2の5.1kΩ Rd、ESD保護を追加する。
3. 3.3V電源を47個のDRV5055A3と3個のCD74HC4067の最大負荷で再評価する。
4. センサー/MUX回路図を別シートで作成し、RP2040 ADC/GPIOへ接続する。
5. ERCを実行し、参照回路のままではなくkarimono専用設計として完成させる。

参考回路をそのままkarimonoの製造用回路図として使用しないこと。
