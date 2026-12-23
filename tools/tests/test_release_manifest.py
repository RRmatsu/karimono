#!/usr/bin/env python3
"""Releaseマニフェスト生成の単体テスト。"""

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from create_release_manifest import build_manifest


class ReleaseManifestTests(unittest.TestCase):
    def test_manifest_contains_verified_file_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            firmware = root / "karimono_firmware.uf2"
            pc_tool = root / "karimono.exe"
            firmware.write_bytes(b"uf2-test")
            pc_tool.write_bytes(b"exe-test")
            manifest = build_manifest(
                firmware, pc_tool, "v1.2.3", "RRmatsu/karimono"
            )
            self.assertEqual(
                manifest["firmware"]["sha256"],
                hashlib.sha256(b"uf2-test").hexdigest(),
            )
            self.assertEqual(
                manifest["pc_tool"]["sha256"],
                hashlib.sha256(b"exe-test").hexdigest(),
            )
            self.assertEqual(manifest["release_version"], "v1.2.3")
            self.assertEqual(manifest["hardware"]["compatibility_status"], "要実機確認")

    def test_rejects_invalid_release_version(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            firmware = root / "firmware.uf2"
            pc_tool = root / "karimono.exe"
            firmware.write_bytes(b"uf2")
            pc_tool.write_bytes(b"exe")
            with self.assertRaisesRegex(ValueError, "vX.Y.Z"):
                build_manifest(firmware, pc_tool, "latest", "RRmatsu/karimono")

    def test_rejects_invalid_repository_name(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            firmware = root / "firmware.uf2"
            pc_tool = root / "karimono.exe"
            firmware.write_bytes(b"uf2")
            pc_tool.write_bytes(b"exe")
            with self.assertRaisesRegex(ValueError, "リポジトリ"):
                build_manifest(firmware, pc_tool, "v1.2.3", "not a repo")


if __name__ == "__main__":
    unittest.main()
