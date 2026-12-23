#!/usr/bin/env python3
"""Release更新ツールの安全条件テスト。"""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from karimono_update import (
    UpdateError,
    download_verified,
    parse_version,
    revision_in_range,
    validate_manifest,
    decode_device_info,
    read_device_info,
    install_uf2_to_bootsel,
    request_bootsel,
    wait_for_bootsel_drive,
    load_latest_release,
)


class UpdateToolTests(unittest.TestCase):
    def manifest(self, **hardware_overrides):
        hardware = {
            "model": "karimono-rp2040",
            "revision_min": "A",
            "revision_max": "B",
            "compatibility_status": "確認済み",
        }
        hardware.update(hardware_overrides)
        payload = b"test uf2 data"
        return (
            {
                "schema_version": 1,
                "product": "karimono",
                "channel": "stable",
                "release_version": "v0.2.0",
                "hardware": hardware,
                "firmware": {
                    "file": "karimono_firmware.uf2",
                    "sha256": hashlib.sha256(payload).hexdigest(),
                },
            },
            {"karimono_firmware.uf2": "https://example.invalid/fw.uf2"},
            payload,
        )

    def test_device_info_decoding(self):
        data = bytearray(64)
        data[0] = 1
        data[1] = 0
        data[4:6] = bytes((1, 0))
        data[6:8] = bytes((47, 0))
        data[10:12] = bytes((2, 0))
        data[12:14] = bytes((3, 0))
        data[14:16] = bytes((4, 0))
        data[16:18] = bytes((1, 0))
        data[18:20] = bytes((0, 0))
        data[20:22] = bytes((0xFE, 0xCA))
        data[22:24] = bytes((0x10, 0x40))
        info = decode_device_info(data)
        self.assertEqual(info["firmware_version"], "2.3.4")
        self.assertEqual(info["hardware_model"], "karimono-rp2040")
        self.assertIsNone(info["hardware_revision"])
        self.assertEqual(info["key_count"], 47)
        self.assertEqual((info["vid"], info["pid"]), (0xCAFE, 0x4010))

    def test_device_info_reads_feature_report_and_closes(self):
        response = bytearray(65)
        response[0] = 2
        response[1] = 1
        response[3] = 1
        response[7:9] = bytes((47, 0))
        response[11:13] = bytes((1, 0))
        response[17:19] = bytes((1, 0))
        response[21:23] = bytes((0xFE, 0xCA))
        response[23:25] = bytes((0x10, 0x40))

        class FakeDevice:
            def __init__(self):
                self.closed = False

            def open(self, vid, pid):
                self.asserted = (vid, pid)

            def send_feature_report(self, payload):
                self.sent = payload
                return len(payload)

            def get_feature_report(self, report_id, length):
                self.requested = (report_id, length)
                return response

            def close(self):
                self.closed = True

        fake = FakeDevice()
        info = read_device_info(lambda: fake)
        self.assertEqual(fake.asserted, (0xCAFE, 0x4010))
        self.assertEqual(fake.requested, (2, 65))
        self.assertTrue(fake.closed)
        self.assertEqual(info["key_count"], 47)
        self.assertEqual(info["firmware_version"], "1.0.0")

    def test_hardware_revision_code_maps_to_letter(self):
        data = bytearray(64)
        data[0] = 1
        data[1] = 0
        data[16:18] = bytes((1, 0))
        data[18:20] = bytes((1, 0))
        data[8:10] = bytes((0x0F, 0))
        info = decode_device_info(data)
        self.assertEqual(info["hardware_revision"], "A")
        self.assertEqual(info["capabilities"], 0x000F)

    def test_install_uf2_to_verified_bootsel_volume(self):
        payload = b"valid uf2"
        digest = hashlib.sha256(payload).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "firmware.uf2"
            source.write_bytes(payload)
            target_dir = Path(directory) / "RPI-RP2"
            target_dir.mkdir()
            with patch("karimono_update.get_volume_label", return_value="RPI-RP2"):
                target = install_uf2_to_bootsel(source, target_dir, digest)
            self.assertEqual(target.read_bytes(), payload)

    def test_install_rejects_wrong_bootsel_volume_label(self):
        payload = b"valid uf2"
        digest = hashlib.sha256(payload).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "firmware.uf2"
            source.write_bytes(payload)
            target_dir = Path(directory) / "NOT-BOOTSEL"
            target_dir.mkdir()
            with patch("karimono_update.get_volume_label", return_value="DATA"):
                with self.assertRaisesRegex(UpdateError, "RPI-RP2"):
                    install_uf2_to_bootsel(source, target_dir, digest)
            self.assertFalse((target_dir / source.name).exists())

    def test_install_rejects_changed_uf2_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "firmware.uf2"
            source.write_bytes(b"tampered")
            target_dir = Path(directory) / "RPI-RP2"
            target_dir.mkdir()
            with self.assertRaisesRegex(UpdateError, "SHA-256"):
                install_uf2_to_bootsel(source, target_dir, "0" * 64)
            self.assertFalse((target_dir / source.name).exists())

    def test_request_bootsel_sends_vendor_command_and_closes(self):
        class FakeDevice:
            def __init__(self):
                self.closed = False

            def open(self, vid, pid):
                self.opened = (vid, pid)

            def send_feature_report(self, payload):
                self.payload = payload
                return len(payload)

            def close(self):
                self.closed = True

        fake = FakeDevice()
        request_bootsel(lambda: fake)
        self.assertEqual(fake.opened, (0xCAFE, 0x4010))
        self.assertEqual(len(fake.payload), 65)
        self.assertEqual(fake.payload[0], 2)
        self.assertEqual(fake.payload[1], 0x0A)
        self.assertTrue(fake.closed)

    def test_wait_for_single_bootsel_drive(self):
        with patch("karimono_update.find_bootsel_drives", return_value=["D:" + "\\"]):
            self.assertEqual(wait_for_bootsel_drive(timeout=0.1), "D:" + "\\")

    def test_wait_rejects_multiple_bootsel_drives(self):
        with patch("karimono_update.find_bootsel_drives", return_value=["D:" + "\\", "E:" + "\\"]):
            with self.assertRaisesRegex(UpdateError, "複数"):
                wait_for_bootsel_drive(timeout=0.1)

    def test_rejects_manifest_release_tag_mismatch(self):
        manifest, _, _ = self.manifest()
        release = {
            "draft": False,
            "prerelease": False,
            "tag_name": "v9.9.9",
            "assets": [{
                "name": "manifest.json",
                "browser_download_url": "https://example.invalid/manifest.json",
            }],
        }
        responses = [json.dumps(release).encode(), json.dumps(manifest).encode()]
        with patch("karimono_update.http_get", side_effect=responses):
            with self.assertRaisesRegex(UpdateError, "タグとマニフェスト"):
                load_latest_release()

    def test_rejects_invalid_hardware_revision_range(self):
        manifest, assets, _ = self.manifest(revision_min="AA")
        with self.assertRaisesRegex(UpdateError, "リビジョン形式"):
            validate_manifest(manifest, assets)

    def test_version_comparison_values(self):
        self.assertEqual(parse_version("v1.2.3"), (1, 2, 3))
        with self.assertRaises(UpdateError):
            parse_version("latest")

    def test_revision_range(self):
        self.assertTrue(revision_in_range("A", "A", "B"))
        self.assertTrue(revision_in_range("B", "A", "B"))
        self.assertFalse(revision_in_range("C", "A", "B"))
        self.assertFalse(revision_in_range("未確定", "A", "B"))

    def test_rejects_unverified_hardware_download(self):
        manifest, assets, payload = self.manifest(compatibility_status="要実機確認")
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "firmware.uf2"
            with patch("karimono_update.load_latest_release", return_value=({}, manifest, assets)):
                with patch("karimono_update.http_get", return_value=payload):
                    with self.assertRaisesRegex(UpdateError, "未確認"):
                        download_verified(target, "A")
            self.assertFalse(target.exists())

    def test_rejects_wrong_product(self):
        manifest, assets, _ = self.manifest()
        manifest["product"] = "other"
        with self.assertRaises(UpdateError):
            validate_manifest(manifest, assets)

    def test_download_hash_mismatch_does_not_write_file(self):
        manifest, assets, _ = self.manifest()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "firmware.uf2"
            with patch("karimono_update.load_latest_release", return_value=({}, manifest, assets)):
                with patch("karimono_update.http_get", return_value=b"tampered"):
                    with self.assertRaisesRegex(UpdateError, "SHA-256"):
                        download_verified(target, "A")
            self.assertFalse(target.exists())

    def test_download_valid_file(self):
        manifest, assets, payload = self.manifest()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "firmware.uf2"
            with patch("karimono_update.load_latest_release", return_value=({}, manifest, assets)):
                with patch("karimono_update.http_get", return_value=payload):
                    version, path, digest = download_verified(target, "A")
            self.assertEqual(version, "v0.2.0")
            self.assertEqual(path.read_bytes(), payload)
            self.assertEqual(digest, hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    unittest.main()
