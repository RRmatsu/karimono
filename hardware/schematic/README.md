# KiCad回路図

## 9キー統合検証基板

設計仕様: [9キー統合検証基板 設計仕様 v0.2](../6key-integrated-prototype-spec.md)  
電気設計: [9キー試作 電気設計 v0.1](../9key-prototype-electrical-design.md)  
GPIO割当: [9キー試作 GPIO割当表](../9key-prototype-gpio-assignment.csv)  
BOM: [9キー試作 暫定部品表](../9key-prototype-bom.csv)  
スキャン仕様: [9キー試作 ADCスキャン仕様](../9key-prototype-scan-sequence.md)  
磁気干渉ログ: [9キー測定ログテンプレート](../tests/9key-magnetic-interference-log-template.csv)  
キー/MUX割当: [9キー試作キー・MUX割当](../6key-prototype-key-mux-assignment.csv)  
接続表: [9キー試作ネットリスト](../6key-prototype-netlist.csv)  
シンボル端子表: [9キー試作シンボル端子対応表](../9key-prototype-symbol-pin-map.csv)  
実寸配置: [9キー試作配置表](../9key-prototype-placement.csv)  
フットプリント候補: [9キー試作フットプリント割当表](../9key-prototype-footprint-assignment.csv)

磁気干渉評価の主試作は9キー3×3テンキー配置です。中央の5を周囲8キーで囲み、周囲キーの単独・複数押下による中央センサー出力への影響を測定します。

### 回路設計ベースライン

- U1〜U9: DRV5055A3QDBZR
- U10〜U12: CD74HC4067
- U13: TPS22919DCKR（SC-70 6ピン）（Hallセンサー電源スイッチ）
- GPIO2〜GPIO5: MUXアドレスS0〜S3
- GPIO6: MUX_EN（LOW有効）
- GPIO8: SENSOR_PWR_EN（HIGH給電）
- GPIO26/27/28: 各列MUX出力、ADC0/1/2
- MUXアドレスとADC読み出しは順次処理。RP2040のADCを同時変換として扱わない。

### 9キー統合回路図

- 外部RP2040接続境界: J1（GPIO2〜GPIO8、ADC0〜ADC2、3.3V、GND）。RP2040本体そのものではなく、外部基板の電気的インターフェースを表すシンボルです。
- ローカルシンボルライブラリは `sym-lib-table` に登録し、プロジェクト設定ファイルも追加しました。

- 回路図: [`karimono-9key-sensor-mux.kicad_sch`](./karimono-9key-sensor-mux.kicad_sch)
- ローカルシンボル: [`karimono_9key.kicad_sym`](./karimono_9key.kicad_sym)
- 9個のHallセンサー、3個のMUX、センサー電源スイッチ、デカップリング、MUX_ENプルアップを配置。
- KiCadのシンボル端子番号に対応するラベルを配置し、未使用MUX入力は未接続指定。

### 現在の完成状態（2026-12-23）

- KiCad CLI 9.0.8で回路図を読み込み、ネットリストを書き出せることをGitHub Actionsで確認済み。
- ネットリストの接続検証は成功。
- ERCは **0 Errors / 0 Warnings** を確認済み（Actions #496）。
- ホスト側の9キー配置・BOM・シンボル端子・回路図構造検証は成功。
- RP2040ファームウェアのUF2ビルドと成果物保存は成功。
- IC 3種のフットプリント候補を一覧化したが、メーカー外形図とKiCadランド寸法・ピン1方向の照合は未完了。

未実施：PCB配置・配線、PCB DRC、フットプリント最終照合、Gerber/ドリル/実装座標出力、実機の磁気干渉・電源測定。したがって現段階の成果物は電気設計検証用であり、製造用データとして使用しないでください。

センサー中心座標は磁石・KS-20U最新版図面との照合まで未確定です。センサーをキー中心直下と仮定した製造配置は行いません。

## RP2040コア参考回路

- ファイル: `rp2040-core-reference.kicad_sch`
- プロジェクト: `rp2040-core-reference.kicad_pro`
- KiCad version: 7系で作成された参考設計
- 参考元: https://github.com/janelia-kicad/RP2040_minimal
- ライセンス・帰属: `../THIRD_PARTY_NOTICES.md`

この回路図はRP2040、QSPI Flash、12MHz水晶、USB Micro-B、NCP1117系3.3V電源の最小構成を示す参考回路です。karimonoのUSB-Cコネクタや47個のHallセンサー、MUXはまだ統合していません。

## 9キー試作用シンボルライブラリ

`karimono_9key.kicad_sym` にDRV5055A3QDBZR、CD74HC4067M96、TPS22919DCKR、汎用コンデンサのシンボル定義を追加しました。MUXはSOIC-24用フットプリントを未割当とし、TPS22919は端子配置を独自定義しています。KiCadでの読込・ERC検証はまだ実施していません。

## Hall/MUX参考シートの注意

`hall-mux-reference-20key.kicad_sch` は20個のDRV5055A3系センサーと2個のCD74HC4067SM（SSOP-24）を使うCC0参考設計です。karimonoのBOM候補はCD74HC4067M96（SOIC-24）なので、参考シートのMUXフットプリントをそのまま採用しません。

## 次の設計作業

1. KiCad上で9キー統合回路図を作成し、上記GPIO・電源・MUX設計を回路接続へ反映する。
2. CD74HC4067M96、DRV5055A3QDBZR、TPS22919DCKR（SC-70 6ピン）のシンボル・フットプリント・端子番号を照合する。
3. センサー出力の電圧範囲、MUX整定時間、ADC取得条件をデータシートと実測で確認する。
4. ERCを実行し、未接続・電源・ピン種別の警告を一件ずつ処理する。
5. センサーの機械配置確定後にPCBを作成し、DRCと製造データ照合を行う。

参考回路をそのままkarimonoの製造用回路図として使用しないこと。
