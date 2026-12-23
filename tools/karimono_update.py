#!/usr/bin/env python3
"""karimono GitHub Release確認・安全なUF2取得ツール（初期版）。

このツールはRelease情報の確認、UF2の取得・SHA-256検証、
USB HID経由の機器情報取得、WindowsのRPI-RP2ドライブ検出、UF2書き込みを行います。
BOOTSELボタン操作は手動で、更新後の版数確認が必要です。
"""

import argparse
import ctypes
import hashlib
import json
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPOSITORY = "RRmatsu/karimono"
LATEST_RELEASE_API = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
USER_AGENT = "karimono-pc-tool/0.1.0"
PRODUCT = "karimono"
HARDWARE_MODEL = "karimono-rp2040"
USB_VID = 0xCAFE
USB_PID = 0x4010
FEATURE_REPORT_ID = 2
FEATURE_REPORT_SIZE = 64
CMD_GET_INFO = 0x01
CMD_ENTER_BOOTSEL = 0x0A


class UpdateError(RuntimeError):
    """更新確認・取得時のエラー。"""


def http_get(url):
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.read()
    except (urllib.error.URLError, TimeoutError) as exc:
        raise UpdateError(f"通信に失敗しました: {exc}") from exc


def parse_version(value):
    match = re.fullmatch(r"v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:[-+]([0-9A-Za-z.-]+))?", value)
    if not match:
        raise UpdateError(f"バージョン形式が不正です: {value}")
    return tuple(int(match.group(i)) for i in range(1, 4))


def _read_u16(data, offset):
    return data[offset] | (data[offset + 1] << 8)


def decode_device_info(data):
    """64バイトのFeature Reportデータ部を機器情報へ変換する。"""
    if len(data) != FEATURE_REPORT_SIZE:
        raise UpdateError(f"機器情報応答の長さが不正です: {len(data)}")
    if data[0] != CMD_GET_INFO:
        raise UpdateError("機器情報応答のコマンド番号が一致しません")
    if data[1] != 0:
        raise UpdateError(f"機器情報取得に失敗しました（状態コード: 0x{data[1]:02X}）")
    model_code = _read_u16(data, 16)
    revision_code = _read_u16(data, 18)
    return {
        "protocol": f"{_read_u16(data, 4) >> 8}.{_read_u16(data, 4) & 0xFF}",
        "key_count": _read_u16(data, 6),
        "capabilities": _read_u16(data, 8),
        "firmware_version": (
            f"{_read_u16(data, 10)}."
            f"{_read_u16(data, 12)}."
            f"{_read_u16(data, 14)}"
        ),
        "hardware_model": "karimono-rp2040" if model_code == 1 else f"不明（0x{model_code:04X}）",
        "hardware_model_code": model_code,
        "hardware_revision": (chr(64 + revision_code) if 1 <= revision_code <= 26 else None),
        "hardware_revision_code": revision_code,
        "vid": _read_u16(data, 20),
        "pid": _read_u16(data, 22),
    }


def read_device_info(device_factory=None):
    """開発用VID/PIDのHID機器からGET_INFOを読み取る。"""
    if device_factory is None:
        try:
            import hid
        except ImportError as exc:
            raise UpdateError(
                "HIDライブラリがありません。python -m pip install -r tools/requirements.txt を実行してください"
            ) from exc
        device_factory = hid.device

    device = device_factory()
    try:
        device.open(USB_VID, USB_PID)
        request = bytearray(FEATURE_REPORT_SIZE)
        request[0] = CMD_GET_INFO
        request[2] = 1  # sequence
        request[3] = 0xFF  # 全キー対象
        written = device.send_feature_report(bytes([FEATURE_REPORT_ID]) + request)
        if written != FEATURE_REPORT_SIZE + 1:
            raise UpdateError(f"Feature Report送信長が不正です: {written}")
        response = device.get_feature_report(
            FEATURE_REPORT_ID, FEATURE_REPORT_SIZE + 1
        )
        if response is None or len(response) != FEATURE_REPORT_SIZE + 1:
            raise UpdateError("Feature Report応答を取得できません")
        if response[0] != FEATURE_REPORT_ID:
            raise UpdateError("Feature Report IDが一致しません")
        data = bytes(response[1:])
        if data[2] != request[2]:
            raise UpdateError("応答の連番が要求と一致しません")
        return decode_device_info(data)
    except OSError as exc:
        raise UpdateError(f"karimonoとのUSB通信に失敗しました: {exc}") from exc
    finally:
        device.close()


def load_latest_release():
    try:
        release = json.loads(http_get(LATEST_RELEASE_API))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise UpdateError("GitHub Release情報をJSONとして読み取れません") from exc
    if release.get("draft") or release.get("prerelease"):
        raise UpdateError("最新Releaseが安定版ではありません")
    assets = {
        item.get("name"): item.get("browser_download_url")
        for item in release.get("assets", [])
        if item.get("name") and item.get("browser_download_url")
    }
    if "manifest.json" not in assets:
        raise UpdateError("Releaseにmanifest.jsonがありません")
    try:
        manifest = json.loads(http_get(assets["manifest.json"]))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise UpdateError("ReleaseマニフェストをJSONとして読み取れません") from exc
    if manifest.get("release_version") != release.get("tag_name"):
        raise UpdateError("Releaseタグとマニフェストのバージョンが一致しません")
    return release, manifest, assets


def validate_manifest(manifest, assets):
    if manifest.get("schema_version") != 1:
        raise UpdateError("未対応のマニフェスト形式です")
    if manifest.get("product") != PRODUCT:
        raise UpdateError("別製品のファームウェアです")
    if manifest.get("channel") != "stable":
        raise UpdateError("安定版以外のファームウェアです")
    version = manifest.get("release_version", "")
    parse_version(version)
    hardware = manifest.get("hardware") or {}
    if hardware.get("model") != HARDWARE_MODEL:
        raise UpdateError("対象ハードウェアが一致しません")
    minimum = hardware.get("revision_min")
    maximum = hardware.get("revision_max")
    for revision in (minimum, maximum):
        if revision is not None and not re.fullmatch(r"[A-Z]", str(revision)):
            raise UpdateError("マニフェストの基板リビジョン形式が不正です")
    if minimum and maximum and minimum > maximum:
        raise UpdateError("基板リビジョンの対象範囲が逆転しています")
    firmware = manifest.get("firmware") or {}
    filename = firmware.get("file")
    digest = firmware.get("sha256", "")
    if not filename or filename not in assets:
        raise UpdateError("Releaseに指定されたUF2ファイルがありません")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
        raise UpdateError("マニフェストのSHA-256形式が不正です")
    return version, hardware, firmware, assets[filename]


def revision_in_range(revision, minimum, maximum):
    # 初期版では A, B, C のような英字リビジョンを比較対象とする。
    if not re.fullmatch(r"[A-Z]", revision or ""):
        return False
    return minimum <= revision <= maximum


def check_release(current_version=None):
    release, manifest, assets = load_latest_release()
    version, hardware, _firmware, _url = validate_manifest(manifest, assets)
    if current_version:
        current = parse_version(current_version)
        latest = parse_version(version)
        state = "更新あり" if latest > current else "最新"
    else:
        state = "現在の版が未指定"
    return {
        "state": state,
        "version": version,
        "tag": release.get("tag_name", version),
        "name": release.get("name", ""),
        "hardware": hardware,
        "compatible": (
            hardware.get("compatibility_status") == "確認済み"
            and bool(hardware.get("revision_min"))
            and bool(hardware.get("revision_max"))
            and revision_in_range(
                hardware.get("revision_min"), hardware.get("revision_min"), hardware.get("revision_max")
            )
            and revision_in_range(
                hardware.get("revision_max"), hardware.get("revision_min"), hardware.get("revision_max")
            )
        ),
        "release_url": release.get("html_url", ""),
        "notes": manifest.get("update_notes", []),
    }


def download_verified(output_path, hardware_revision):
    _release, manifest, assets = load_latest_release()
    version, hardware, firmware, url = validate_manifest(manifest, assets)
    if hardware.get("compatibility_status") != "確認済み":
        raise UpdateError("このReleaseは実機適合性が未確認のため、取得・更新を停止しました")
    if not hardware.get("revision_min") or not hardware.get("revision_max"):
        raise UpdateError("対象基板リビジョンが定義されていません")
    if not revision_in_range(
        hardware_revision, hardware["revision_min"], hardware["revision_max"]
    ):
        raise UpdateError(
            f"基板リビジョン {hardware_revision!r} は対象外です "
            f"（対象: {hardware['revision_min']}〜{hardware['revision_max']}）"
        )
    data = http_get(url)
    actual = hashlib.sha256(data).hexdigest()
    if actual.lower() != firmware["sha256"].lower():
        raise UpdateError("SHA-256が一致しません。ファームウェアを保存しません")
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    return version, destination, actual



def find_bootsel_drives():
    """WindowsでボリュームラベルがRPI-RP2のドライブだけを返す。"""
    if sys.platform != "win32":
        return []
    kernel32 = ctypes.windll.kernel32
    mask = kernel32.GetLogicalDrives()
    drives = []
    for index in range(26):
        if not (mask & (1 << index)):
            continue
        root = chr(65 + index) + ":\\"
        label = ctypes.create_unicode_buffer(261)
        filesystem = ctypes.create_unicode_buffer(261)
        serial = ctypes.c_ulong()
        maximum_component = ctypes.c_ulong()
        flags = ctypes.c_ulong()
        ok = kernel32.GetVolumeInformationW(
            root, label, len(label), ctypes.byref(serial),
            ctypes.byref(maximum_component), ctypes.byref(flags),
            filesystem, len(filesystem)
        )
        if ok and label.value.upper() == "RPI-RP2":
            drives.append(root)
    return drives


def get_volume_label(drive_root):
    """指定ドライブの現在のボリュームラベルを取得する。"""
    if sys.platform != "win32":
        raise UpdateError("BOOTSEL書き込みはWindows版PCツールでのみ利用できます")
    label = ctypes.create_unicode_buffer(261)
    filesystem = ctypes.create_unicode_buffer(261)
    serial = ctypes.c_ulong()
    maximum_component = ctypes.c_ulong()
    flags = ctypes.c_ulong()
    ok = ctypes.windll.kernel32.GetVolumeInformationW(
        str(drive_root), label, len(label), ctypes.byref(serial),
        ctypes.byref(maximum_component), ctypes.byref(flags),
        filesystem, len(filesystem)
    )
    if not ok:
        raise UpdateError("BOOTSELドライブの情報を取得できません")
    return label.value


def request_bootsel(device_factory=None):
    """通常接続中のRP2040へROM BOOTSEL移行要求を送信する。"""
    if device_factory is None:
        try:
            import hid
        except ImportError as exc:
            raise UpdateError("HIDライブラリがありません。requirementsをインストールしてください") from exc
        device_factory = hid.device
    device = device_factory()
    try:
        device.open(USB_VID, USB_PID)
        payload = bytearray(FEATURE_REPORT_SIZE)
        payload[0] = CMD_ENTER_BOOTSEL
        payload[2] = 1
        payload[3] = 0xFF
        written = device.send_feature_report(bytes([FEATURE_REPORT_ID]) + payload)
        if written != FEATURE_REPORT_SIZE + 1:
            raise UpdateError("BOOTSEL移行要求の送信長が不正です: " + str(written))
    except OSError as exc:
        raise UpdateError("BOOTSEL移行要求をUSB送信できません: " + str(exc)) from exc
    finally:
        device.close()


def wait_for_bootsel_drive(timeout=15.0, interval=0.25):
    """RPI-RP2ドライブが1つだけ現れるまで待機する。"""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        drives = find_bootsel_drives()
        if len(drives) == 1:
            return drives[0]
        if len(drives) > 1:
            raise UpdateError("RPI-RP2ドライブが複数あります。1台だけ接続してください")
        time.sleep(interval)
    raise UpdateError(
        "BOOTSELドライブが時間内に現れませんでした。手動でBOOTSELボタンを押して再接続してください"
    )


def enter_bootsel_and_wait(timeout=15.0, device_factory=None):
    """USBコマンドでBOOTSELへ移行し、RPI-RP2ドライブを待つ。"""
    request_bootsel(device_factory)
    return wait_for_bootsel_drive(timeout=timeout)


def install_uf2_to_bootsel(uf2_path, drive_root, expected_sha256):
    """RPI-RP2と確認できたドライブへ、検証済みUF2だけを書き込む。"""
    source = Path(uf2_path)
    if source.suffix.lower() != ".uf2" or not source.is_file():
        raise UpdateError("書き込み対象のUF2ファイルがありません")
    actual = hashlib.sha256(source.read_bytes()).hexdigest()
    if actual.lower() != expected_sha256.lower():
        raise UpdateError("書き込み前のSHA-256が一致しません")
    if get_volume_label(drive_root).upper() != "RPI-RP2":
        raise UpdateError("書き込み先のボリューム名がRPI-RP2ではありません")
    destination = Path(drive_root) / source.name
    try:
        shutil.copyfile(source, destination)
    except OSError as exc:
        raise UpdateError("BOOTSELドライブへの書き込みに失敗しました: " + str(exc)) from exc
    # UF2ブートローダーは転送完了直後にドライブを切断するため、
    # 書き込み後の再読込ではなく、コピー完了と再接続後のFW版で確認する。
    return destination


def main():
    parser = argparse.ArgumentParser(description="karimono Release確認・UF2検証ツール")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="最新の安定版Releaseを確認")
    check.add_argument("--current-version", help="現在のファームウェア版（例: 0.1.0）")
    check.add_argument("--device", action="store_true", help="USB接続中の機器から現在版を読み取る")
    sub.add_parser("device-info", help="USB接続中のkarimonoから機器情報を取得")
    download = sub.add_parser("download", help="対象リビジョン用UF2を取得してSHA-256を検証")
    download.add_argument("--hardware-revision", required=True, help="基板リビジョン（例: A）")
    download.add_argument("--output", default="karimono_firmware.uf2", help="保存先")
    args = parser.parse_args()

    try:
        if args.command == "device-info":
            info = read_device_info()
            print(f"ファームウェア: {info['firmware_version']}")
            print(f"ハードウェア: {info['hardware_model']}")
            print(
                "基板リビジョン: "
                + (info["hardware_revision"] or "未確定（実機リビジョン情報なし）")
            )
            print(f"キー数: {info['key_count']}")
            print(f"USB VID/PID: {info['vid']:04X}:{info['pid']:04X}")
            print(f"通信プロトコル: {info['protocol']}")
            return 0
        if args.command == "check":
            current_version = args.current_version
            device_info = None
            if args.device:
                if current_version:
                    parser.error("--deviceと--current-versionは同時に指定できません")
                device_info = read_device_info()
                current_version = device_info["firmware_version"]
                print(f"接続機器: {device_info['hardware_model']}")
                print(f"現在のファームウェア: {current_version}")
                if device_info["hardware_revision"] is None:
                    print("基板リビジョン: 未確定（更新互換性は自動判定できません）")
            result = check_release(current_version)
            print(f"状態: {result['state']}")
            print(f"最新ファームウェア: {result['version']}")
            print(f"対象基板: {result['hardware']['model']}")
            if result["compatible"]:
                print("更新可否: 対象リビジョン確認済み")
            else:
                print("更新可否: 実機適合性または基板リビジョンが未確認のため、ダウンロード停止")
            print(f"更新情報: {result['release_url']}")
            for note in result["notes"]:
                print(f"注意: {note}")
        else:
            version, path, digest = download_verified(args.output, args.hardware_revision)
            print(f"取得完了: {path}")
            print(f"バージョン: {version}")
            print(f"SHA-256: {digest}")
            print("注意: UF2の取得のみ完了しました。BOOTSELへの移行と書き込みは手動です。")
        return 0
    except (UpdateError, OSError) as exc:
        print(f"更新処理を中止しました: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
