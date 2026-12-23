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
フットプリント割当: [9キー試作フットプリント割当表](../9key-prototype-footprint-assignment.csv)

磁気干渉評価の主試作は9キー3×3テンキー配置です。中央の5を周囲8キーで囲み、周囲キーの単独・複数押下による中央センサー出力への影響を測定します。

### 回路設計ベースライン

- U1〜U9: DRV5055A3QDBZR（DBZ/SOT-23）
- U10〜U12: CD74HC4067M96（DW/SOIC-24）
- U13: TPS22919DCKR（DCK/SC-70-6、Hallセンサー電源スイッチ）
- GPIO2〜GPIO5: MUXアドレスS0〜S3
- GPIO6: MUX_EN（LOW有効）
- GPIO8: SENSOR_PWR_EN（HIGH給電）
- GPIO26/27/28: 各列MUX出力、ADC0/1/2
- MUXアドレスとADC読み出しは順次処理。RP2040のADCを同時変換として扱いません。

### 9キー統合回路図

- 外部RP2040接続境界: J1（GPIO2〜GPIO8、ADC0〜ADC2、3.3V、GND）。RP2040本体そのものではなく、外部基板の電気的インターフェースです。
- 回路図: [karimono-9key-sensor-mux.kicad_sch](./karimono-9key-sensor-mux.kicad_sch)
- ローカルシンボル: [karimono_9key.kicad_sym](./karimono_9key.kicad_sym)
- 9個のHallセンサー、3個のMUX、センサー電源スイッチ、デカップリング、MUX_ENプルアップを配置。
- U1〜U9、U10〜U12、U13にKiCad標準フットプリント候補を割り当てました。
- KiCadのシンボル端子番号とメーカー端子表の対応を検証コードで照合します。

電源予算: [9キー試作 電源予算](../9key-prototype-power-budget.md)

### メーカー図面とフットプリント照合（2026-12-23）

| 部品 | メーカー資料 | 確認したパッケージ・端子 | KiCad候補 |
|---|---|---|---|
| DRV5055A3QDBZR | [TI DRV5055-Q1 Rev.E](https://www.ti.com/lit/ds/symlink/drv5055-q1.pdf) | DBZ / SOT-23、1=VCC・2=OUT・3=GND | `Package_TO_SOT_SMD:SOT-23` |
| CD74HC4067M96 | [TI CD74HCx4067 Rev.D](https://www.ti.com/lit/ds/symlink/cd74hc4067.pdf) | DW / SOIC-24、15.4×10.3mm、1.27mmピッチ | `Package_SO:SOIC-24W_7.5x15.4mm_P1.27mm` |
| TPS22919DCKR | [TI TPS22919 Rev.B](https://www.ti.com/lit/ds/symlink/tps22919.pdf) | DCK / SC-70-6、2.1×2.0mm、0.65mmピッチ | `Package_TO_SOT_SMD:SOT-363_SC-70-6` |

上記3部品は、メーカー上面端子図とKiCad標準フットプリントのパッド番号・向きの対応を確認しました。これは候補フットプリントの照合であり、PCB上のランド寸法、製造業者の推奨ランド、実装公差、DRCの合格を意味しません。コンデンサ・抵抗の型番とフットプリントは未確定です。

### 現在の検証状態

- KiCad CLI 9.0.8で回路図を読み込み、ネットリストを書き出す検証を実施済み。
- ネットリスト接続検証とERC 0 Errors / 0 WarningsをActions #503で確認済み。ただし、後続コミットの状態は最新Actionsで再確認します。
- 9キー配置・BOM・シンボル端子・回路図構造のホスト側検証をCIで実行します。
- RP2040ファームウェアのUF2ビルドと成果物保存は、過去の成功実行で確認済みです。最新コミットでの再成功を別途確認します。

未実施：PCB配置・配線、PCB DRC、Gerber/ドリル/実装座標出力、実機の磁気干渉・電源測定。したがって現段階の成果物は電気設計検証用であり、製造用データとして使用しないでください。

センサー中心座標は磁石・KS-20系スイッチの具体的な派生型番と最新版図面との照合まで未確定です。センサーをキー中心直下と仮定した製造配置は行いません。

## RP2040コア参考回路

- ファイル: `rp2040-core-reference.kicad_sch`
- プロジェクト: `rp2040-core-reference.kicad_pro`
- KiCad version: 7系で作成された参考設計
- 参考元: https://github.com/janelia-kicad/RP2040_minimal
- ライセンス・帰属: [THIRD_PARTY_NOTICES](../THIRD_PARTY_NOTICES.md)

この回路図はRP2040、QSPI Flash、12MHz水晶、USB Micro-B、NCP1117系3.3V電源の最小構成を示す参考回路です。karimonoのUSB-Cコネクタや47個のHallセンサー、MUXはまだ統合していません。

## Hall/MUX参考シートの注意

`hall-mux-reference-20key.kicad_sch` は20個のDRV5055A3系センサーと2個のCD74HC4067SM（SSOP-24）を使うCC0参考設計です。karimonoのBOM候補はCD74HC4067M96（SOIC-24）なので、参考シートのMUXフットプリントをそのまま採用しません。

## 次の設計作業

1. コンデンサ・抵抗の型番、定格、実効容量、フットプリントを確定する。
2. KS-20系磁気式スイッチの具体的な注文型番と最新版機械図面を確定し、磁石位置・極性・移動軌跡を含む断面を作成する。
3. スイッチとセンサーの実装位置を確定してから9キーPCBを配置する。
4. 電源配線・アナログ信号配線・GNDリターンを設計し、PCB DRCとメーカー推奨ランドを照合する。
5. Gerber、ドリル、実装座標、BOMを相互照合し、試作発注用一式を作成する。
6. 試作基板で磁気干渉・電源・MUX整定時間・ADC取得条件を測定する。

参考回路をそのままkarimonoの製造用回路図として使用しないこと。


### Picoモジュールとの物理接続（2026-12-23追記）

既存の `karimono-9key-sensor-mux.kicad_sch` のJ1は、Pico実物の40ピンコネクタではなく、11信号の論理インターフェースです。Picoへ実装する場合の物理ピン対応表を [9key-pico-physical-pin-map.csv](./9key-pico-physical-pin-map.csv) に追加しました。接続レビューは [9key-pico-integration-review.md](./9key-pico-integration-review.md) を参照してください。

- GP2/3/4/5 = Pico物理4/5/6/7
- GP6 = Pico物理9（MUX_EN）
- GP8 = Pico物理11（SENSOR_PWR_EN）
- GP26/27/28 = Pico物理31/32/34（ADC0/1/2）
- 3V3(OUT) = Pico物理36
- USBデータ接続はPico基板上のMicro-USBコネクタを使用する。キャリア基板にUSB-Cを追加する設計ではありません。

Pico物理ピン表はCIで自動検証します。ただし、今回のピン対応表追加は既存KiCad回路図のJ1を物理40ピンコネクタに置換したことを意味しません。KiCad上の実コネクタ置換、回路図ネット接続、ERC再実行、PCB配置・配線・DRCは未完了です。


### Picoモジュール実装（2026-12-23更新）

- `MOD1` にPicoの物理40ピンを持つ専用シンボルを追加し、9キー回路と同一シートで接続した。
- J1の抽象RP2040_IO境界シンボルは削除し、Picoの実ピンをネットリスト検証対象にした。
- Pico 3V3(OUT) pin36から3V3、GND各ピンとAGND pin33をGNDへ接続。
- GP2/3/4/5、GP6、GP8、GP26/27/28を実ピン番号で接続。
- Picoの3V3_EN pin37は基板上でVSYSへ100kΩプルアップされるため、通常動作時は外部接続しない。ADC_VREF pin35もPico上でフィルタされた基準電源のため外部駆動しない。
- PicoのUSB Micro-USBコネクタを使用する。VBUS pin40とVSYS pin39はキャリア側では接続しない。
- Picoの機械フットプリントはKiCad標準の `Module:RaspberryPi_Pico_Common_THT` を割当。基板実装方式（Pico H/ヘッダー・ソケット構成）と実物の寸法照合はPCB作成前に確認する。
- CIでKiCad CLIによる回路図読み込み、ネットリスト接続検証、ERCを実行する。

Picoの電源ピン仕様は公式データシートを参照： https://pip-assets.raspberrypi.com/categories/610-raspberry-pi-pico/documents/RP-008307-DS-2-pico-datasheet.pdf
