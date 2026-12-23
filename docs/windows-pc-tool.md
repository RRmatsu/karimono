# Windows版karimono PCツール

## 自動作成

GitHub Actionsの「Windows版PCツール作成」ワークフローで、Windows向けの単一実行ファイル `karimono.exe` を作成する。

- Python 3.12
- hidapi（USB HID通信）
- PyInstaller（単一EXE化）
- Tkinter（GUI）

ワークフローが成功したら、Actions実行ページのArtifactsから `karimono-windows-pc-tool` を取得する。EXEと同じ成果物に `karimono.exe.sha256` を含め、取得後にSHA-256を照合する。

## 起動

1. `karimono.exe` をWindows PCへ保存する。
2. karimonoをUSB接続する。
3. `karimono.exe` を起動する。
4. 起動時にGitHubの最新安定版Release確認を行う。
5. 機器情報タブで現在版・基板リビジョンを確認する。

## USBアクセス

- 開発用VID/PIDは0xCAFE/0x4010。
- WindowsでHIDアクセスが拒否される場合は、他のHID管理ツールを終了し、再接続して確認する。
- 通常のキーボード入力はUSB HIDとして動作し、設定通信はFeature Report ID 2を使用する。

## 配布前に必要な確認

- 実機でUSB HID設定通信が正常に動くこと。
- Windows Defender / SmartScreenでの検出状況と署名要否。
- BOOTSEL自動移行、RPI-RP2ドライブ検出、UF2書き込み、更新後の版数確認。
- 失敗時の復旧手順。
- Releaseに添付するEXEのSHA-256生成と配布物検証。

タグから正式Releaseを作成するワークフローでは、Windows EXEとSHA-256をUF2・マニフェストと一緒に添付する。現時点のActions成果物は開発・検証用であり、署名済みの正式配布版ではない。
