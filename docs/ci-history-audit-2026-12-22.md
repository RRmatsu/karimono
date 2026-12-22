# GitHub Actions 過去失敗の監査記録（2026-12-22）

## 監査範囲

GitHub Actions の workflow run 一覧をページ1・2から取得し、確認できた全111件（run #1〜#111）を対象にした。各失敗runについてジョブ一覧を確認し、失敗したジョブとステップを集計した。代表的な失敗ログは run #1、#12、#40、#64、#99、#101 で照合した。

## 集計

| 状態 | 件数 |
|---|---:|
| 成功 | 10 |
| 失敗 | 99 |
| 実行中のまま残っている古いrun | 2 |
| 合計 | 111 |

- 失敗した99件は、すべて `rp2040` ジョブの「RP2040 UF2ビルド」ステップで失敗していた。
- run #6〜#101 のうち、ホスト側テストジョブが存在する94件はすべて成功していた。
- 初期のrun #1〜#5には、現在の `host-tests` ジョブ自体がまだ存在しなかった。
- run #11（ID: `50998488786`）とrun #63（ID: `50999784484`）は、監査時点で「ビルドツール導入」ステップが実行中のまま残っていた。失敗としては数えていない。現在の最新runとは別の古い実行である。

## 失敗原因の分類

### 1. Pico SDK import path の誤り

代表例：run #1（ID: `50996790537`）、#12（ID: `50998503398`）、#40（ID: `50999289149`）。

- `firmware/CMakeLists.txt` の SDK import ファイル読み込み先が正しくなく、`/external/pico_sdk_import.cmake` を見つけられなかった。
- 続く `pico_sdk_init()` も成立せず、CMake configure が中断した。
- 後続コミットで `PICO_SDK_PATH` の受け渡しを整理し、この問題を解消した。

### 2. TinyUSB の二重追加

代表例：run #64（ID: `50999807708`）、#99（ID: `51000984684`）。

- Pico SDK 初期化時点で TinyUSB は SDK 側から認識されていた。
- それにもかかわらず `firmware/CMakeLists.txt` から `lib/tinyusb` を追加で `add_subdirectory` しようとしていた。
- 対象ディレクトリに独立した `CMakeLists.txt` がなく、CMake configure が失敗した。
- Pico SDK 標準の TinyUSB ターゲットを使う構成に変更した。

### 3. TinyUSB HID コールバックのリンク漏れ

代表例：run #101（ID: `51001174773`）。

- TinyUSB の HID 実装から呼び出される `tud_hid_get_report_cb` と `tud_hid_set_report_cb` がアプリケーション側に定義されておらず、リンク時に undefined reference となった。
- `firmware/src/usb_hid.c` に両コールバックを実装した。
- HID 入力レポートを標準の8バイト形式に統一し、ホスト側回帰テストにもコールバック存在確認を追加した。

## 修正後の確認

- run #102〜#111 の直近10件は連続して成功している。
- 最新 run #111（ID: `51002048539`、コミット `db5a9861651f9bfd9fb9ec03efff35bd52e1ce7d`）では、`host-tests` と `rp2040` の両ジョブが成功した。
- run #105（ID: `51001782145`）でも HID コールバック修正後の RP2040 ビルド成功を確認した。

## 残る課題と判定

この監査で確認した99件の失敗は、現時点で再発している99個の不具合ではない。SDK import、TinyUSBの二重追加、HIDコールバック未定義という、修正過程で連続して発生したビルド障害に分類できる。直近10件の連続成功により、これらのビルド障害は現在のコードで解消したと判断する。

ただし、これは GitHub Actions 上のコンパイル・リンク・ホスト側テストの結果であり、実機でのキー入力動作を保証しない。キー別センサー校正、設定保存、実センサー値での入力判定、USB実機試験、回路図・PCBの電気的検証は別途必要である。特に、ビルド成功を「キーボードとして完成」と扱わないこと。

## 参照

- [GitHub Actions 最新run #111](https://github.com/RRmatsu/karimono/actions/runs/51002048539)
- [run #101：HIDコールバック未定義](https://github.com/RRmatsu/karimono/actions/runs/51001174773)
- [run #99：TinyUSB二重追加](https://github.com/RRmatsu/karimono/actions/runs/51000984684)
- [run #64：Pico SDK import後のTinyUSB追加エラー](https://github.com/RRmatsu/karimono/actions/runs/50999807708)
- [run #1：SDK import path エラー](https://github.com/RRmatsu/karimono/actions/runs/50996790537)
