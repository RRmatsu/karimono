import tempfile
import unittest
from pathlib import Path

from karimono_updater import (
    UpdateError,
    compatibility_problem,
    install_to_bootsel,
    verify_firmware,
)


class UpdaterTests(unittest.TestCase):
    def test_sha256_matches(self):
        import hashlib
        payload = b"test uf2 bytes"
        manifest = {"firmware": {"sha256": hashlib.sha256(payload).hexdigest()}}
        self.assertEqual(verify_firmware(payload, manifest), manifest["firmware"]["sha256"])

    def test_sha256_mismatch_is_rejected(self):
        with self.assertRaises(UpdateError):
            verify_firmware(b"wrong", {"firmware": {"sha256": "0" * 64}})

    def test_unverified_hardware_is_blocked(self):
        manifest = {"hardware": {
            "model": "karimono-rp2040",
            "compatibility_status": "要実機確認",
            "revision_min": "A",
            "revision_max": "A",
        }}
        self.assertIsNotNone(compatibility_problem(manifest, "A"))

    def test_verified_matching_revision_is_allowed(self):
        manifest = {"hardware": {
            "model": "karimono-rp2040",
            "compatibility_status": "確認済み",
            "revision_min": "A",
            "revision_max": "B",
        }}
        self.assertIsNone(compatibility_problem(manifest, "A"))

    def test_bootsel_requires_marker_file(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(UpdateError):
                install_to_bootsel("firmware.uf2", temp)

    def test_bootsel_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mount = root / "RPI-RP2"
            mount.mkdir()
            (mount / "INFO_UF2.TXT").write_text("RP2040")
            source = root / "firmware.uf2"
            source.write_bytes(b"uf2")
            destination = install_to_bootsel(source, mount)
            self.assertEqual(destination.read_bytes(), b"uf2")


if __name__ == "__main__":
    unittest.main()
