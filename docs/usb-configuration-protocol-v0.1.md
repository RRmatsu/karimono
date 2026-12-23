# karimono USB設定通信仕様 v0.1

## 目的

PC側ツールからセンサー診断、47キー校正、Rapid Trigger設定、キーマップ設定を行うための通信仕様を定義する。初期実装はUSB HIDのFeature Reportを使用し、通常のキーボードInput Reportとは分離する。

## インターフェース

- USB HIDインターフェースは現行のキーボードインターフェースを維持する。
- HID Report ID 2をkarimono設定用Feature Reportとして追加する。
- Feature Reportのデータ部は64バイト固定。Report IDはHID上のIDとして別に扱う。
- PC側ツールはVID/PID 0xCAFE/0x4010を開発用識別子として使用する。製品配布前に正式なVID/PIDへ変更する。
- Little-endian。未使用バイトは0で送信する。
- コマンド処理は同期・単一要求応答とし、PCは応答を受け取ってから次の要求を送る。

## Feature Reportデータ部（64 bytes）

| Offset | Size | Field | 説明 |
|---:|---:|---|---|
| 0 | 1 | command | コマンド番号 |
| 1 | 1 | status | 要求時0。応答時は結果コード |
| 2 | 1 | sequence | PCが設定する連番。応答で同じ値を返す |
| 3 | 1 | key_id | 0〜46。全キー対象コマンドでは0xFF |
| 4 | 2 | value1 | コマンド別パラメータ |
| 6 | 2 | value2 | コマンド別パラメータ |
| 8 | 2 | value3 | コマンド別パラメータ |
| 10 | 54 | reserved | GET_INFOでは機器情報拡張領域として使用。その他は0 |

## コマンド

| Command | 名前 | 要求パラメータ | 応答 |
|---:|---|---|---|
| 0x01 | GET_INFO | なし | value1=protocol version、value2=key count、value3=capability flags。offset 10以降に機器情報 |
| 0x02 | GET_RAW | key_id | value1=最新ADC raw値 |
| 0x03 | SET_CALIBRATION | key_id、value1=rest raw、value2=bottom raw | statusと登録値 |
| 0x04 | GET_CALIBRATION | key_id | value1=rest raw、value2=bottom raw、value3=calibrated(0/1) |
| 0x05 | SAVE_SETTINGS | key_id=0xFF | Flash保存結果 |
| 0x06 | LOAD_SETTINGS | key_id=0xFF | Flash読込結果 |
| 0x07 | GET_STATUS | なし | value1=校正済みキー数、value2=センサー電源状態、value3=firmware status flags |
| 0x08 | GET_RT_CONFIG | key_id | value1=作動点、value2=固定リセット点、value3=Rapid Trigger幅、offset 10 bit0=有効 |
| 0x09 | SET_RT_CONFIG | key_id、value1=作動点、value2=固定リセット点、value3=Rapid Trigger幅、offset 10 bit0=有効 |
| 0x0A | ENTER_BOOTSEL | なし | RP2040 ROM BOOTSELへの移行要求。PCは要求送信後、RPI-RP2ドライブの出現を待つ。\n| 0x0B | GET_KEYMAP | key_id | offset 4のusage、offset 6のmodifierを返す（各1 byte、上位byteは0）\n| 0x0C | SET_KEYMAP | key_id、offset 4のusage、offset 6のmodifier | 設定を反映し、PCはGET_KEYMAPで読み戻し照合する

### GET_INFO 機器情報拡張（Little-endian uint16）

| Offset | 項目 | 値 |
|---:|---|---|
| 10 | firmware version major | CMakeのプロジェクト版から生成 |
| 12 | firmware version minor | CMakeのプロジェクト版から生成 |
| 14 | firmware version patch | CMakeのプロジェクト版から生成 |
| 16 | hardware model code | 0x0001 = karimono-rp2040 |
| 18 | hardware revision code | 0x0000 = 未確定 |
| 20 | USB VID | 開発用 0xCAFE |
| 22 | USB PID | 開発用 0x4010 |

基板リビジョンは現時点で確定していないため、ファームウェアは0（未確定）を返す。PCツールは0を特定リビジョンとして扱ってはならず、更新互換性の判定には使用しない。将来のコード割当は1=A、2=B、…、26=Zとし、未割当値は不明として扱う。

GET_INFOのcapability flags（offset 8）はビットフラグとする。bit 0は生ADC値取得・RAM校正、bit 1はFlash設定保存・読み込み、bit 2はRapid Trigger設定の読み書き、bit 3はRP2040 ROM BOOTSELへのソフトウェア移行、bit 4はキーマップ読み書きを示す。現行実装は0x001Fを返す。

## Statusコード

- 0x00: OK
- 0x01: UNKNOWN_COMMAND
- 0x02: INVALID_KEY
- 0x03: INVALID_ARGUMENT
- 0x04: NOT_CALIBRATED
- 0x05: FLASH_ERROR
- 0x06: BUSY
- 0x07: SENSOR_NOT_READY

## キーマップ設定

- `usage`は0（未割当）またはHID Keyboard/Keypad Usage 0x04〜0x73。
- `modifier`は8ビットのビットマスク。bit 0=左Ctrl、bit 1=左Shift、bit 2=左Alt、bit 3=左GUI、bit 4=右Ctrl、bit 5=右Shift、bit 6=右Alt、bit 7=右GUI。
- SET_KEYMAPはusageとmodifierをRAM上へ反映する。永続化はSAVE_SETTINGSで明示的に行う。
- 起動時は標準US配列を初期化した後、Flashに有効なschema v3設定があればキーマップを復元する。
- schema v2の保存データは校正値・Rapid Trigger設定を維持し、キーマップのみ標準US配列としてschema v3へ移行する。

## 校正フロー

1. PCがGET_INFOとGET_STATUSを実行する。
2. センサー電源が安定した状態で、各キーのGET_RAWを複数回実行し、解放位置の代表値を取得する。
3. ユーザーが対象キーを底まで押し、GET_RAWを複数回実行して底打ち位置の代表値を取得する。
4. PCがSET_CALIBRATIONでrest rawとbottom rawを登録する。
5. 全キー登録後、GET_CALIBRATIONで47キー分を読み戻して照合する。
6. SAVE_SETTINGSでFlashへ保存する。
7. 再起動後にGET_CALIBRATIONで復元を確認する。

## 校正値の妥当性

- ADC rawは0〜4095。
- 解放値と底打ち値の絶対差は32以上。
- 出力極性はキーごとに自動判定する。
- 0〜1000への正規化は既存sensor_calibrationモジュールで行う。
- 未校正キーはキー入力を発生させない。
- PC側は各位置で複数サンプルを取得し、外れ値を除外した中央値を使用する。中央値処理はPC側責務とする。

## Flash保存データ（初期実装）

- Flash末尾の2セクター（各4KiB、合計8KiB）を二重スロットとして使用し、アプリケーションコード領域と重複させない。
- 各スロットの先頭3ページ（768 bytes）に1レコードを保存する。新しいスロットの検証が完了するまで、直前の有効スロットを消去しない。
- ヘッダーにmagic、schema version、key count、sequenceを含め、レコード末尾にCRC32を含める。
- CRCまたはスキーマが不正なスロットは無効として扱い、連番が新しい有効スロットを読み込む。
- 47キー分のrest raw、bottom raw、校正フラグ、各キーの作動点・固定リセット点・Rapid Trigger幅・有効フラグ、およびHID usage・modifierを保存する。
- 書込み前にRAM上で全データを検証し、Flash消去・書込みはUSB処理の安全なタイミングで実行する。
- `firmware/boards/karimono.h` で候補QSPI NORを16MiBとして定義し、CMakeでリンカーのアプリ領域を16MiB-8KiBに制限する。Flash API側の `PICO_FLASH_SIZE_BYTES` は16MiBのまま維持する。
- CIはkarimono専用ボード定義でビルドする。BOMのW25Q128JVSIQは候補部品のため、採用型番が変わる場合はボード定義・リンカー容量・UF2配置を同時に更新する。
- 設定レコードは768 bytes（256-byteページ3枚）、schema version 3とする。schema version 2（校正値・Rapid Trigger設定のみ）は読み込み時に標準USキーマップを補完してv3へ移行する。version 1の校正専用レコードは未対応として無効化する。

## 実装上の注意

- HIDレポート記述子にはキーボードInput ReportとReport ID 2の64バイトFeature Reportを定義する。PC側の送受信長とOS別の動作は実機で確認する。
- TinyUSBのtud_hid_get_report_cb / tud_hid_set_report_cbでFeature Reportを処理する。コールバックのbuffer長とReport IDの扱いをTinyUSBの採用バージョンで確認する。
- GET_RAWはsensor_scan_readの最新フレームから返す。センサー電源OFFまたはUSB未mount時はSENSOR_NOT_READY。
- SET_CALIBRATIONはRAM上の値を更新する。永続化はSAVE_SETTINGSで明示的に行う。
- 起動時にLOAD_SETTINGS相当の復元処理を実行する。保存レコードが無効・未作成の場合は未校正状態で起動する。
- Rapid Trigger設定はコマンド0x08/0x09でキーごとに読み書きする。キーマップ設定はコマンド0x0B/0x0Cでキーごとに読み書きする。両設定は校正値と同じFlash二重スロットレコードに保存する。ENTER_BOOTSEL受信後、メインループは250ms待機してから`reset_usb_boot(0, 0)`を呼び出す。

## 未確定・検証事項

- HID Feature Reportの実際のOS別アクセス方法（Windows / macOS / Linux）とPC側ライブラリ互換性。
- TinyUSBがFeature Reportをコールバックへ渡す際のbuffer長・Report IDの具体的挙動。
- Flash保存領域の確保方法とUF2への影響。
- Flash保存・読み込み処理の電源断耐性、CRC破損時の旧スロット復旧、量産基板のFlash容量との整合。
- 47センサー接続時のADC値、ノイズ、温度変化、磁石・センサー位置公差。
- 実機での全キー校正と再起動後の復元。

この文書は通信仕様の初版であり、実装完了や実機検証完了を意味しない。
