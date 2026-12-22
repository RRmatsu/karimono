# karimono ファームウェア初期実装

RP2040、CD74HC4067×3、アナログHallセンサー×47を想定した初期コードです。

## 実装済み
- 47キーのMUX/チャンネル割当
- MUXアドレスとEN制御
- ADC0〜ADC2の逐次サンプリング
- キー別Rapid Trigger状態機械（正規化済み移動量を入力）

## 未実装・未検証
- センサー校正とraw ADC値から移動量への変換
- USB HIDキーボード出力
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

このファームウェアはセンサー極性・磁石距離を仮定しません。HID未実装のため、現時点ではUSBキーボードとして動作しません。
