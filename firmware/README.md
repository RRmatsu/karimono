# karimono ファームウェア初期実装

RP2040、CD74HC4067×3、アナログHallセンサー×47を想定した初期コードです。

## 実装済み
- 47キーのMUX/チャンネル割当
- MUXアドレスとEN制御
- ADC0〜ADC2の逐次サンプリング
- キー別Rapid Trigger状態機械（正規化済み移動量を入力）
- キー別センサー校正（解放値・底打ち値から0〜1000へ正規化。出力極性はキーごとに自動対応）
- TinyUSBによるUSB HIDキーボードレポート送信
- USB configuration完了後にGPIO8でHallセンサー電源を投入するシーケンス
- 47キーのUS配列初期キーマップ（右側2キーは未割当）

## PC側校正ツール

`tools/karimono_calibrate.py` はUSB HID経由で情報・状態・ADC値を取得し、47キーの校正値を登録する開発用コマンドラインツールです。Python 3と`hid`パッケージ（hidapi）が必要です。

```sh
python -m pip install hid
python tools/karimono_calibrate.py info
python tools/karimono_calibrate.py status
python tools/karimono_calibrate.py raw --key 0
python tools/karimono_calibrate.py calibrate
```

校正時は画面の指示に従い、各キーの解放位置と底打ち位置を採取します。各位置は9回読み取りの中央値を使用します。現行ファームウェアでは校正値はRAM上のみで、電源断で失われます。WindowsでHIDデバイスを開けない場合は、HIDアクセス権限・ドライバー・VID/PIDを確認してください。

## 9キー磁気干渉試験用ロガー

karimono_9key_adc_logger.uf2 は9キー試作ネットリスト専用のUSB CDCロガーです。USB CDC接続後にセンサー電源を投入し、key1〜key9の校正前ADC生値をCSVで出力します。通常の47キーHIDファームウェアとは別のUF2です。割当・使用方法・制約は firmware/9key-adc-logger.md を参照してください。

## 未実装・未検証
- 校正値の保存・読み出しとユーザー向け校正手順
- raw ADC値から校正値への初回登録インターフェース
- USB HIDのVID/PIDを正式な割当へ変更
- 校正値の保存・読み出し、初回校正手順
- 右側2キーのキーマップ設定・保存
- キーマップ設定・保存
- Rapid Trigger設定の永続化
- 実機での磁束、ノイズ、走査周期、応答遅延の測定

## 自動ビルド

`.github/workflows/firmware-build.yml` により、ファームウェア関連の変更時にGitHub ActionsでRP2040向けUF2のビルドを実行します。

## ビルド
Pico SDKを用意し、環境変数 `PICO_SDK_PATH` を設定します。

```sh
cmake -S firmware -B firmware/build -DPICO_BOARD=pico
cmake --build firmware/build
```

USB HIDは初期実装です。USB VID/PIDは開発用仮値（0xCAFE / 0x4010）であり、製品配布前に正式な割当へ変更します。センサー校正値が未登録のキーは誤入力防止のため解放扱いとなるため、現段階では校正データ保存・初回校正UIが必要です。
