# karimono 技術設計判断（2026-12-22）

## 目的

46キーのGateron磁気式スイッチを個別にアナログ検出し、可変アクチュエーションとRapid Triggerを実現する。回路・基板・ファームウェアは本プロジェクト内で設計し、外注対象は製造・実装・実機試験を中心とする。

## 今回の公開実装調査で確認した事実

### 1. PMKの走査方式は参考にするが、ファームウェアをそのまま採用しない

対象ソース：
- https://github.com/Charading/pmk/blob/f457485ba4244568f793008a5ccb39eed75e709d/api/hallscan.c
- https://github.com/Charading/pmk/blob/f457485ba4244568f793008a5ccb39eed75e709d/api/hallscan_config.h

確認事項：
- 16chアナログMUXを複数個使い、MUXのアドレス線を共有してADC入力ごとに読み取る構成。
- チャンネル選択後に100µs待機してADCを読む。
- 初期校正では追加待機と複数回サンプリングを行う。
- 押下判定は起動時ベースラインから一定割合下がったかどうかの固定閾値方式。
- デフォルトのデバウンス値は50ms。
- 公開ソースのこの実装には、押し込み・戻りのピークを逐次追跡するRapid Trigger処理はない。

判断：
- MUX走査の構造は参考にする。
- 50msデバウンスと固定閾値判定はRapid Trigger用として採用しない。
- PMKのコードをそのまま土台にせず、走査層とキー判定層を分離した専用ファームウェアを設計する。PMKのライセンスファイルは今回確認できなかったため、コードのコピーは保留する。

### 2. Rapid Triggerの状態機械はminipadの公開説明を参考に独自実装する

対象ソース：
- https://github.com/minipadKB/minipad-firmware/blob/master/src/handlers/key_handler.cpp
- https://github.com/minipadKB/minipad-firmware/blob/master/LICENSE

確認事項：
- キーごとに押下状態、Rapid Triggerゾーン内かどうか、移動量のピークを保持する方式。
- 押し込み側感度と戻り側感度を別々に設定する。
- 通常RTとContinuous RTを区別する。
- minipadのライセンスはGPL-3.0。

判断：
- 動作仕様・アルゴリズムの考え方を参考にする。
- GPLコードをコピーせず、karimono用に独立した状態機械として実装する。
- 0.01mm単位の設定値を採用するか、センサーの実効分解能を評価して決める。

### 3. DRV5055とCD74HC4067の実装例

対象資料：
- https://github.com/gkanwar/unchat-keeb/blob/main/unchat_keeb_v2/production/bom.csv
- https://github.com/gkanwar/unchat-keeb/blob/main/unchat_keeb_v2/switches.kicad_sch
- https://github.com/gkanwar/unchat-keeb/blob/main/LICENSE

確認事項：
- Unchat-40のBOMにはDRV5055が40個、CD74HC4067SMが4個記載されている。
- 回路図のセンサー部品はDRV5055A3系として記載されている。部品説明は25mV/mT、±85mT。
- 2024年版はRP2040とアナログMUXを使用する構成。
- リポジトリはCC0 1.0を明示している。

判断：
- DRV5055の各キー配置、MUX接続、電源・デカップリングの具体的な回路を読み解き、karimonoの単板46キーに再構成する。
- 現在の仮候補DRV5055A4とUnchatのA3系は感度・測定範囲が異なる。型番を混同しない。
- Unchatの回路があることは、Gateron KS-20との磁気的な適合を証明しない。KS-20との距離・向き・全ストローク出力範囲は試作で確認する。

## 暫定ハードウェア構成

| 機能 | 暫定構成 | 状態 |
|---|---|---|
| キー数 | 46 | 現行CSVに基づく |
| 磁気スイッチ | Gateron KS-20 Magnetic White | 初期候補 |
| Hallセンサー | TI DRV5055系 | A3/A4を比較中。未確定 |
| マイコン | RP2040 | 第一候補 |
| アナログMUX | CD74HC4067 ×3 | 48ch中46ch使用案 |
| USB | USB Type-C有線、USB HID | 要回路詳細化 |
| Rapid Trigger | キーごとのピーク追跡状態機械 | 新規実装 |

MUXは3個のアドレス線を共有し、各MUXの共通端子をRP2040のADC入力へ個別接続する案とする。MUXの電源電圧、アナログ入力範囲、センサー出力範囲、ADC入力保護・フィルタは回路図で確定する。

## ファームウェア構成案

1. sensor_scan：MUX切替、ADC取得、チャンネルごとの生値取得
2. sensor_filter：ノイズ低減。遅延を増やしすぎないフィルタを選定
3. calibration：キーごとの上端・下端検出、異常値検出、校正状態管理
4. travel_estimator：生値をキー移動量へ正規化
5. rapid_trigger：キーごとの押下・リリース、上下感度、RT有効/無効、Continuous RT
6. keymap：46キーのキーコード・レイヤー割り当て
7. usb_hid：PCへのUSB HIDキーボードレポート
8. config：設定値の保存とUSB経由の設定手段

## 走査周期の設計目標

- 目標：46キー全体を1ms〜2ms程度で更新できる構成を目指す。
- これは設計目標であり、現時点で達成済みの実測値ではない。
- 3個のMUXを同時に同じアドレスへ切り替える場合、1アドレスにつき最大3キー分を並列にADC取得できる。16アドレスで全48chを走査する構成を検討する。
- MUX切替後の整定時間、ADC取得時間、フィルタ遅延、USBレポート周期を合算して判断する。
- PMKの100µs待機をそのまま16回適用すると、待機だけで1.6ms/フレームとなる。専用回路・センサー・MUXの条件に合わせて整定時間を設計する。

## 未確定事項と実機検証項目

- KS-20の磁石の極性・向きとDRV5055の検出軸の整合。
- DRV5055A3/A4のどちらがKS-20の全ストロークで飽和せず、十分な分解能を得られるか。
- センサーと磁石の距離、基板厚、プレート厚、スイッチソケットとの干渉。
- CD74HC4067の切替後整定、チャンネル間クロストーク、ADCの入力条件。
- 46キー同時走査時の更新周期とUSB HIDレイテンシ。
- USB-CのCC抵抗、ESD保護、電源保護、デカップリング。
- キーごとの校正、温度ドリフト、長時間使用時の安定性。

## 次の設計成果物

1. 46キーのセンサー/MUXチャンネル割当表
2. KiCad回路図（センサー、MUX、RP2040、USB-C、電源・保護回路）
3. 部品表（メーカー型番・パッケージ・調達候補）
4. KiCad PCB（キー位置CSVと機械配置に整合）
5. RP2040向けファームウェアのビルド可能な初期実装
6. Rapid Triggerの単体テストと走査周期の計測手順

この文書は設計判断の記録であり、回路図・PCB・実機動作が完成したことを意味しない。
