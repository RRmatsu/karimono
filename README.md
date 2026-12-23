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

- PC側の開発用校正CLIは `tools/karimono_calibrate.py`、Release確認・UF2取得ツールは `tools/karimono_update.py` です。後者はRelease情報の確認、USB HID経由の機器情報取得、UF2取得、SHA-256検証まで実装しています（USB実機通信は未検証）。
- ファームウェア更新はPCツールを主体とし、GitHub Releasesを正式な配布元にする方針です。
- `v*`タグの公開時に、UF2・SHA-256・配布マニフェストを生成してGitHub Releaseへ添付するワークフローを追加しました（実際のRelease公開は未検証）。
- `python -m pip install -r tools/requirements.txt` でHIDライブラリを導入し、`python tools/karimono_update.py device-info` でUSB接続中の機器情報を読み取れます。`python tools/karimono_update.py check --device` なら、USBから現在のファームウェア版を読み取り、その版とGitHub Releaseの最新版を比較します。`python tools/karimono_update.py check --current-version 0.1.0` で最新版を確認し、`python tools/karimono_update.py download --hardware-revision A` で対象リビジョンのUF2を取得・検証できます。現行Releaseは基板適合性が未確認のため、ツールはダウンロードを拒否します。
- 初期段階ではRP2040のBOOTSELモードへの手動移行を案内します。通常動作中からの自動移行は実機検証後に対応します。
- BOOTSELへの移行とUF2書き込みはまだ手動です。PC更新ツールは `tools/tests/test_karimono_update.py` で安全条件をテストします。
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
