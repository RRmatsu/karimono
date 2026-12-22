# karimono PC更新ツール 仕様・使い方 v0.1

## 目的

GitHub Releasesから最新ファームウェアを確認し、UF2を取得してSHA-256を検証する。基板適合性が確認されるまでは、ツールが書き込みを止める安全設計とする。

## 実装範囲

- GitHub Releasesの最新安定版を取得
- manifest.jsonとUF2の取得
- manifestに記録されたSHA-256との照合
- RP2040 BOOTSELドライブの識別（INFO_UF2.TXTの存在確認）
- 適合性が「確認済み」で、基板リビジョンが範囲内の場合のみUF2を書き込む
- 現在インストール済みのファームウェア版をデバイスから取得する機能は未実装
- GUI、Windows実行ファイル化、実機での更新試験は未実装

## 使い方

Python 3.10以降を用意し、リポジトリのルートで実行する。

```sh
python tools/karimono_updater.py check
python tools/karimono_updater.py download
```

基板適合性が確認済みになった後に限り、BOOTSELドライブを指定して書き込む。

```sh
python tools/karimono_updater.py install --hardware-revision A --bootsel-path E:/
```

Windowsではドライブ文字、macOS/Linuxではマウント先を指定する。BOOTSELドライブにはINFO_UF2.TXTが必要。

## 安全条件

- SHA-256不一致の場合は処理を中止する。
- Releaseのhardware.compatibility_statusが「確認済み」以外の場合は書き込まない。
- 対応リビジョン範囲が未定義、または範囲外の場合は書き込まない。
- BOOTSELドライブ以外への書き込みを防ぐためINFO_UF2.TXTを確認する。
- 初期のReleaseマニフェストは適合性「要実機確認」、リビジョン「未確定」であり、現状では書き込みは必ず拒否される。
- 書き込み開始後はUF2転送完了までUSBケーブルを抜かない。

## 現在の制限

ファームウェアに正式なバージョン情報・基板リビジョン識別情報を返す機能がないため、インストール済み版との比較はできない。また、現状のReleaseは未作成であり、最新Release確認はRelease公開後に利用可能となる。
