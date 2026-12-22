#!/usr/bin/env python3
"""Updates the mobile app identity (build number / version) shipped with the package.

Usage:
    python scripts/bump_mobile_client.py --build 337 --version 2.29.7 [--impersonate chrome131_android]

Run by the "Bump mobile client" GitHub workflow; can also be run locally before a release.
"""

import argparse
import json
import re
import sys
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "src" / "fintables" / "mobile_client.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--build", required=True, help="App build number, e.g. 337")
    parser.add_argument("--version", required=True, help="App version, e.g. 2.29.7")
    parser.add_argument("--impersonate", help="curl_cffi impersonation profile (optional)")
    args = parser.parse_args()

    if not re.fullmatch(r"\d+", args.build):
        parser.error(f"--build must be digits, got {args.build!r}")
    if not re.fullmatch(r"\d+\.\d+\.\d+", args.version):
        parser.error(f"--version must look like 2.29.7, got {args.version!r}")

    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    old = f"{data['build_number']} ({data['build_version']})"
    data["build_number"] = args.build
    data["build_version"] = args.version
    if args.impersonate:
        data["impersonate"] = args.impersonate
    CONFIG.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    print(f"mobile client: {old} -> {args.build} ({args.version})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
