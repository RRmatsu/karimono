#!/usr/bin/env python3
"""karimono ファームウェア更新補助ツール。標準ライブラリのみで動作する。"""

import argparse
import hashlib
import json
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPOSITORY = "RRmatsu/karimono"
API_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
PC_TOOL_VERSION = "0.1.0"
USER_AGENT = f"karimono-updater/{PC_TOOL_VERSION}"


class UpdateError(RuntimeError):
    pass


def read_url(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read()
    except (urllib.error.URLError, TimeoutError) as exc:
        raise UpdateError(f"GitHubから情報を取得できません: {exc}") from exc


def latest_release():
    data = json.loads(read_url(API_URL).decode("utf-8"))
    assets = {asset["name"]: asset["browser_download_url"] for asset in data.get("assets", [])}
    for required in ("manifest.json", "karimono_firmware.uf2"):
        if required not in assets:
            raise UpdateError(f"Releaseに必要なファイルがありません: {required}")
    manifest = json.loads(read_url(assets["manifest.json"]).decode("utf-8"))
    return data, manifest, assets


def verify_firmware(data, manifest):
    expected = manifest.get("firmware", {}).get("sha256", "").lower()
    if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
        raise UpdateError("マニフェストのSHA-256値が不正です")
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        raise UpdateError(f"SHA-256が一致しません。期待値={expected} 実際={actual}")
    return actual


def download_release(output_dir):
    release, manifest, assets = latest_release()
    firmware = read_url(assets["karimono_firmware.uf2"])
    digest = verify_firmware(firmware, manifest)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "karimono_firmware.uf2"
    target.write_bytes(firmware)
    return release, manifest, target, digest


def compatibility_problem(manifest, revision):
    hardware = manifest.get("hardware", {})
    if hardware.get("model") != "karimono-rp2040":
        return "対象ハードウェアモデルがkarimono-rp2040ではありません"
    if hardware.get("compatibility_status") != "確認済み":
        return "ファームウェアの実機適合性が未確認のため、書き込みを禁止しました"
    minimum = hardware.get("revision_min")
    maximum = hardware.get("revision_max")
    if not minimum or not maximum:
        return "対応基板リビジョンがマニフェストに定義されていません"
    if not minimum <= revision <= maximum:
        return f"基板リビジョン{revision}は対応範囲{minimum}〜{maximum}の対象外です"
    return None


def install_to_bootsel(firmware_path, mount_path):
    mount = Path(mount_path)
    if not mount.is_dir() or not (mount / "INFO_UF2.TXT").is_file():
        raise UpdateError("指定先にRP2040 BOOTSELドライブが見つかりません")
    destination = mount / Path(firmware_path).name
    shutil.copy2(firmware_path, destination)
    return destination


def main(argv=None):
    parser = argparse.ArgumentParser(description="karimono ファームウェア更新補助")
    parser.add_argument("command", choices=("check", "download", "install"))
    parser.add_argument("--output", default="karimono-update", help="UF2保存先フォルダー")
    parser.add_argument("--hardware-revision", help="基板に印字されたリビジョン")
    parser.add_argument("--bootsel-path", help="RP2040 BOOTSELドライブのパス")
    args = parser.parse_args(argv)

    try:
        release, manifest, assets = latest_release()
        version = manifest.get("release_version", release.get("tag_name", "不明"))
        print(f"最新Release: {version}")
        print(f"配布ページ: {release.get('html_url', '')}")
        print("現在インストール中のファームウェア版は、デバイスから取得する機能が未実装です。")

        if args.command == "check":
            print("更新確認が完了しました。")
            return 0

        firmware, manifest, target, digest = download_release(args.output)
        print(f"ダウンロード完了: {target}")
        print(f"SHA-256検証成功: {digest}")

        if args.command == "download":
            print("UF2は保存済みです。基板への書き込みは行っていません。")
            return 0

        if not args.hardware_revision or not args.bootsel_path:
            raise UpdateError("installには --hardware-revision と --bootsel-path が必要です")
        problem = compatibility_problem(manifest, args.hardware_revision)
        if problem:
            raise UpdateError(problem)
        destination = install_to_bootsel(target, args.bootsel_path)
        print(f"BOOTSELドライブへ書き込みました: {destination}")
        print("書き込み完了後、ドライブが消えるまでUSBケーブルを抜かないでください。")
        return 0
    except (UpdateError, json.JSONDecodeError, OSError, KeyError) as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
