# Hall Effectキーボード公開実績の比較とkarimono設計判断

更新日: 2026-12-23  
対象: karimono 9キー統合検証基板・47キー本設計  
状態: 公開資料に基づく設計レビュー。実機検証結果ではない。

## 1. 調査対象

| 公開プロジェクト | 公開されている構成・実績 | karimonoで参考にする点 | そのまま採用しない点 |
|---|---|---|---|
| [Hall Effect Macropad](https://sushidood.github.io/quartz/projects/hall-effect-macropad) | KiCad、RP2040、Hallセンサー、16:1 MUX。RP2040にADC変換器が1個しかないことを踏まえ、MUX出力を1つのADCへ接続。キーごとのデカップリングとMUX出力フィルター用コンデンサを検討。センサー特性評価を公開 | RP2040のADC共有制約、センサー近傍デカップリング、MUX出力のフィルター候補、磁気センサーの事前評価 | Gateron Jade Pro用の磁石・センサー位置をKS-20Uへ流用しない |
| [SplitHE](https://github.com/AnyuSHAN2004/SplitHE) | RP2040、Hall→MUX→RCフィルター→OPアンプバッファ→ADC、4層基板、内層GND、デジタル3.3Vからフェライトビーズ経由のアナログ電源 | アナログ電源分離、ADC前段のRC/バッファを比較候補にする。4層基板と連続GNDプレーンを優先候補にする | 作者自身が初回設計・試作段階と説明。安定性・性能が検証済みとは扱わない |
| [DBOARD 60%](https://github.com/nnalyd/dboard_pcb) | STM32G473、74HC4067、61 Hallセンサー、4 ADC入力、KiCadとGerber/BOM/Pick-and-Placeを公開 | 47キー規模のMUX分割、製造ファイル一式、配置・配線の比較 | STM32のADC/DMA構成をRP2040へそのまま移植しない。センサーSLSS49E-3もDRV5055と同一扱いしない |
| [Lucca-58HE](https://github.com/Maka8295/Lucca-58HE) | 58キー、RP2040 Zero、DRV5053、ADG732、KiCad PCB・プレート・ケースデータを公開 | 50キー超の実装密度、ケース・プレート・基板を一体で管理する考え方 | ADG732とDRV5053の仕様・フットプリントを現行BOMに混在させない |
| [SHEGO16](https://github.com/Charading/SHEGO16-QMK-Hall-Effect-Macropad) | RP2040/RP2350、DRV5055A4系、CD74HC4067SM、USB-C、KiCadとBOM | MCU・USB・MUX・Hallセンサーを一枚に統合した構成とBOM項目の抜け確認 | RGB等の大電流負荷や別MCUの構成を無条件に持ち込まない |
| [Wireless HE Macropad](https://github.com/mcskny/wireless-he-macropad) | 12キー、DRV5055、CD74HC4067、センサー電源をアイドル時OFFにする設計 | センサー電源ON/OFFの起動過渡、待機電流、逆給電の確認 | ワイヤレス用の電源制御をUSB有線47キーへそのまま適用しない |

## 2. karimonoに適用する設計判断

### 2.1 RP2040のADCは3入力同時変換ではない

RP2040はADC変換器を1個共有し、GPIO26〜29はアナログ入力の選択先である。GPIO26/27/28へ3つのMUX出力を接続しても3系統を同時に変換できない。ADC入力選択の切替・MUXアドレス切替の両方で整定時間を要する。

従って、既存の「3つのMUX出力をADC0/1/2へ接続する」構成は、3並列ADCとして説明・見積りしてはならない。ファームウェアは順次読み取りとし、入力切替後の破棄サンプル、整定時間、連続スキャン周期を実測で決定する。

### 2.2 47キーのMUX方式

47個を3バンク（16+16+15）へ分け、アドレスS0〜S3を共通化する。各バンクに独立ENを持たせ、同時に有効にするMUXは必ず1個だけにする。3つのMUX出力を共通アナログノードへ接続し、RP2040のADC入力1本へ入れる方式を第一候補とする。

この方式では、MUX出力同士の衝突をENで防ぎ、RP2040 ADC共有を前提に回路とファームウェアを簡素化できる。ただし、共通出力ノードの寄生容量、MUXオン抵抗、センサー出力インピーダンス、ADCサンプル保持容量を含む整定時間は計算・実測で決める。

比較対象として、MUX出力を複数ADC GPIOへ個別接続する現行方式も残し、配線長・取得時間・ノイズを比較する。いずれも同時サンプリングとは呼ばない。

### 2.3 アナログ信号経路

- Hallセンサー出力は短くし、MUXまでの配線を隣接デジタル信号やUSB差動線から離す。
- 各センサー電源ピンにローカルデカップリングを置く。
- MUX出力にRCフィルターを置く場合、抵抗値・容量値を固定せず、信号帯域、MUX整定、ADC取得時間のトレードオフを計算する。
- SplitHEのOPアンプバッファは候補として比較するが、必要性はADC入力負荷・信号源インピーダンス・MUX切替後の整定測定で決める。
- アナログ電源のフェライトビーズ分離は候補。ビーズのDC抵抗、電流定格、共振を確認し、電源安定性を損なわないこと。

### 2.4 PCB構成

47キー本基板は4層を第一候補とする。
- L1: スイッチ、Hallセンサー、MUX、短いアナログ信号
- L2: 連続GNDプレーン
- L3: 3.3V/5V電源と低速制御信号
- L4: USB・GPIO・補助配線

USB差動ペアのインピーダンス制御、コネクタ近傍ESD保護、GNDリターン経路、電源幅・ビア数を基板製造業者のスタックアップ条件に合わせて決める。2層基板の公開作例もあるが、47個のアナログ信号・電源・USBを詰め込む本設計では4層を優先する。

## 3. 設計へ反映する変更

1. 9キー試作のRP2040/USB回路をセンサー・MUX回路へ統合する。既存のJ1外部MCU境界を最終基板として残さない。
2. 9キー試作でもMUXを1個ずつ有効化する制御に改め、1ADC共通出力方式を比較検証する。
3. 47キーは3バンク16+16+15を基本案とし、MUX ENは3本を独立制御する。
4. MUX切替・ADC入力切替後の取得手順をファームウェアと回路設計書で同じ仕様にする。
5. 4層基板、連続GND、アナログ配線短縮、テストポイントを設計条件にする。
6. KS-20Uの磁石・スイッチ図面が確定するまではセンサーXY/高さを固定しない。

## 4. まだ証明されていないこと

- 47キー全体の磁気干渉が許容範囲であること
- KS-20UとDRV5055A3の組み合わせでストローク全域の線形性・飽和余裕が足りること
- MUX切替後の整定時間、ADCノイズ、サンプル周期
- 47キー全センサー動作時の3.3V電源余裕・温度・USB電流
- 4層基板の配線・熱・EMI・製造性
- スイッチ交換機構とセンサー位置の再現性

公開作例の存在は設計の参考根拠であり、karimonoの性能保証や試験合格を意味しない。

## 5. 参照リンク

- Hall Effect Macropad: https://sushidood.github.io/quartz/projects/hall-effect-macropad
- SplitHE: https://github.com/AnyuSHAN2004/SplitHE
- DBOARD: https://github.com/nnalyd/dboard_pcb
- Lucca-58HE: https://github.com/Maka8295/Lucca-58HE
- SHEGO16: https://github.com/Charading/SHEGO16-QMK-Hall-Effect-Macropad
- Wireless HE Macropad: https://github.com/mcskny/wireless-he-macropad
- RP2040 Datasheet: https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf
- RP2040 Hardware Design Guide: https://datasheets.raspberrypi.com/rp2040/hardware-design-with-rp2040.pdf
