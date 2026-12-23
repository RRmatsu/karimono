#!/usr/bin/env python3
"""karimono Releaseマニフェスト生成ツール。"""

import argparse
import hashlib
import json
import re
from pathlib import Path


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_manifest(firmware_path, pc_tool_path, version, repository):
    if not re.fullmatch(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", version):
        raise ValueError("ReleaseバージョンはvX.Y.Z形式で指定してください")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("GitHubリポジトリ名の形式が不正です")
    firmware = Path(firmware_path)
    pc_tool = Path(pc_tool_path)
    return {
        "schema_version": 1,
        "product": "karimono",
        "release_version": version,
        "channel": "stable",
        "hardware": {
            "model": "karimono-rp2040",
            "revision_min": None,
            "revision_max": None,
            "compatibility_status": "要実機確認",
        },
        "minimum_pc_tool_version": "0.1.0",
        "firmware": {
            "file": firmware.name,
            "asset_name": firmware.name,
            "sha256": sha256_file(firmware),
        },
        "pc_tool": {
            "file": pc_tool.name,
            "asset_name": pc_tool.name,
            "sha256": sha256_file(pc_tool),
        },
        "release_url": "https://github.com/" + repository + "/releases/tag/" + version,
        "release_notes": [],
        "update_notes": [
            "基板リビジョンと実機適合性を確認してから書き込んでください。",
            "BOOTSEL移行コマンド対応ファームウェアではPCツールから自動移行できます。旧版ではBOOTSELボタンを手動操作してください。",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="karimono Releaseマニフェスト生成")
    parser.add_argument("--firmware", required=True, help="UF2ファイル")
    parser.add_argument("--pc-tool", required=True, help="Windows版PCツールEXE")
    parser.add_argument("--version", required=True, help="Releaseタグ（vX.Y.Z）")
    parser.add_argument("--repository", required=True, help="owner/repository")
    parser.add_argument("--output", default="manifest.json", help="出力JSON")
    args = parser.parse_args()
    manifest = build_manifest(
        args.firmware, args.pc_tool, args.version, args.repository
    )
    Path(args.output).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
