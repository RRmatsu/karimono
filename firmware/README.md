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
