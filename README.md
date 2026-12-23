# karimono

Gateron磁気式スイッチを採用した47キーのカスタムキーボードを開発するプロジェクトです。

## プロジェクト概要

- 用途：PC向け汎用キーボード
- キー数：47キー
- 配列：US配列をベースにした独自レイアウト
- スイッチ：Gateron KS-20磁気式Hall Effectスイッチ候補
- キー検出：アナログHallセンサー方式（DRV5055A3候補）
- 取り付け：磁気式スイッチ用ホットスワップ機構（適合部品の確認中）
- 接続：USB Type-C有線
- USB端子位置：ESCキー・数字列の上側
- 設置方法：机に平置き（テンティングなし）
- Rapid Trigger：キーごとの調整と有効／無効切替を目標とする
- トラックボール：搭載しない

## 現在の設計状況

| 項目 | 状態 |
|---|---|
| キー配置 | 47キーCSVを基準データとして管理 |
| センサー/MUX割当 | 47入力の割当済み |
| センサー・MUX端子表 | TI公式データシートに基づく候補 |
| RP2040走査コード | 初期実装 |
| Rapid Trigger状態機械 | 初期実装・単体テスト成功 |
| RP2040/USB/電源回路 | 接続仕様案・RP2040参考KiCad回路を取り込み |
| USB列挙後センサー電源制御 | TPS22918とGPIO8の初期実装 |
| KiCad回路図・PCB | RP2040/Hall-MUX参考回路あり。karimono本体の統合回路図・PCBは未作成 |
| USB HID・US配列キーマップ | 初期実装・ホスト側テスト成功。校正値保存と実機検証は未完了 |
| KS-20/センサー/ソケット適合 | 実機確認待ち |
| ケース設計・製造データ | 未作成 |

## 設計方針

- キー配置の正本は `docs/key-layout-draft.csv` とする。
- MUX割当の正本は `hardware/sensor-mux-assignment.csv` とする。
- 部品型番や回路方式は、メーカー資料と設計検証を行ってから確定する。
- 未検証の候補を製造確定部品として扱わない。
- 実機試作・測定前に、完成品・動作確認済みとは表現しない。

## PCツールとファームウェア更新

- GUIは `tools/karimono_pc.py`、機器情報・Release処理は `tools/karimono_update.py`、開発用校正CLIは `tools/karimono_calibrate.py` です。GUIにはキーごとの校正画面と47キー校正ウィザードがあり、キーID 0〜46を順番に測定し、解放位置・底打ち位置のADC差確認、校正値の設定・読み戻し確認、Flash保存・読み込み操作ができます。ウィザード追加後のCI #160でホストテストとRP2040 UF2ビルドは成功しました。GUI操作・USB実機通信・Flash電源断復元は未検証です。
- WindowsではPythonを用意し、リポジトリのルートで `python -m pip install -r tools/requirements.txt` を実行してから、`python tools/karimono_pc.py` でGUIを起動します。校正タブで各キーを設定後、「47キーの校正値をFlashへ保存」を実行します。GUIはUSB機器情報の取得とGitHub安定版Releaseの確認を行います。
- コマンドラインでは `python tools/karimono_update.py device-info` でUSB機器情報を取得し、`python tools/karimono_update.py check --device` で接続機器の現在版と最新版を比較できます。
- ファームウェア更新はPCツールを主体とし、GitHub Releasesを正式な配布元にする方針です。`v*`タグの公開時にUF2・SHA-256・配布マニフェストを生成してGitHub Releaseへ添付するワークフローを追加しました（実際のRelease公開は未検証）。
- UF2の取得には `python tools/karimono_update.py download --hardware-revision A` を使用します。ただし現行Releaseは基板適合性が未確認のため、ツールはダウンロードを拒否します。
- GUI・CLIともにUSB実機通信は未検証です。校正値はFeature ReportのSAVE_SETTINGSでFlashへ保存し、起動時に復元するコードを追加しました。2スロット・CRC32方式で、候補BOMのW25Q128JV（16MiB）を基準にFlash末尾8KiBをリンカーで予約します。専用ボード定義 `firmware/boards/karimono.h` に容量を記載しています。Flash書込み・電源断復元は実機未検証です。BOOTSELへの移行とUF2書き込みはまだ手動です。
- 詳細仕様：`docs/pc-tool-firmware-update-spec-v0.1.md`
- 実装管理：GitHub Issue [#2](https://github.com/RRmatsu/karimono/issues/2)

## ディレクトリ構成

- `docs/`：要件、設計判断、設計資料
- `hardware/`：回路接続表、部品表、KiCadデータ
- `firmware/`：RP2040ファームウェア
- `tools/`：PC側の開発・校正ツール
- `case/`：ケース設計データ
- `manufacturing/`：製造用データ
- `images/`：参考画像・設計図

## 記録方針

設計変更はGitのコミット履歴に残します。説明・設計資料は日本語で記載します。
