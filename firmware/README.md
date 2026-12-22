# karimono ファームウェア初期実装

RP2040、CD74HC4067×3、アナログHallセンサー×47を想定した初期コードです。

## 実装範囲
- 47キーのMUX/チャンネル割当（レイアウトCSVとセンサー割当CSVに準拠）
- MUXアドレスとEN制御
- ADC0〜ADC2入力の逐次サンプリング（RP2040のADC変換器は1系統）
- キーごとのraw min/max正規化
- 押下点とRapid Triggerの押下/解放差分
- TinyUSB標準HIDキーボード出力
- RIGHT1/RIGHT2は未割当

## ビルド
Pico SDKとTinyUSB統合が必要です。PICO_SDK_PATHを設定した環境で実行します。

    cmake -S firmware -B build -DPICO_BOARD=pico
    cmake --build build

## 未完了・未検証
- 実機未検証。センサー極性、校正値、MUX整定時間は未確定。
- Rapid Triggerは初期状態機械。ノイズ対策、デバウンス、校正UI、設定保存は未実装。
- HIDはBoot Keyboard 6KRO。6キーを超える同時押しにはNKRO対応が必要。
- Pico SDK/TinyUSBのバージョンによりAPI調整・ビルド確認が必要。
- RIGHT1/RIGHT2のキーコードは未割当。
- 製造用ファームウェアではない。
