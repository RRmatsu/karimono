#!/usr/bin/env python3
"""Release更新ツールの安全条件テスト。"""

import hashlib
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
