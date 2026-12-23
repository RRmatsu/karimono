# ハードウェア設計

回路図、基板設計、部品ライブラリ、部品表を管理する。

- `schematic/`：KiCad回路図
- `pcb/`：プリント基板データ
- `library/`：部品・フットプリント等のライブラリ
- `bom/`：部品表
- `tests/`：接続表・ネットリスト・部品型番の自動検証、1キーHallセンサー測定記録テンプレート

## 現在の設計ファイル

- `schematic/rp2040-core-reference.kicad_sch`：RP2040最小構成のKiCad参考回路図（第三者設計、USB Micro-B版）
- `schematic/hall-mux-reference-20key.kicad_sch`：DRV5055A3系HallセンサーとCD74HC4067の20キー参考回路（CC0）
- `netlist-connection-plan.csv`：47キーHallセンサーと3個のMUXの端子接続
- `sensor-power-connection-plan.csv`：TPS22918によるUSB列挙後のセンサー電源制御
- `sensor-power-sequencing.md`：電源起動順序とUSB電流制限\n- `47key-power-budget-review.md`：47キー電源電流予算\n- `47key-power-architecture-review.md`：Buck方式の再設計検討
- `mcu-connection-plan.csv`：RP2040、USB-C、QSPI Flashの接続案
- `mcu-pin-assignment.csv`：RP2040 QFN-56のGPIO/物理端子番号
- `ic-pinout-reference.md`：DRV5055A3QDBZRとCD74HC4067の端子対応
- `karimono-sensor-netlist.xml`：センサー/MUX系統のKiCad XML形式ネットリスト草案
- `bom-candidate.csv`：部品候補表

## 次の設計工程

1. KiCadシンボルとフットプリントを確定する。
2. センサー/MUX、MCU/Flash、USB-C/電源の回路図シートを作成する。
3. ERCで未接続・電源フラグ・端子型を確認する。
4. 基板配置と配線を行い、DRCを通す。
5. Gerber、ドリル、BOM、実装座標を出力する。

部品型番・フットプリントは仕様照合が完了してから確定する。現在のXMLは接続確認用の草案であり、完成したKiCad回路図や製造データではない。
