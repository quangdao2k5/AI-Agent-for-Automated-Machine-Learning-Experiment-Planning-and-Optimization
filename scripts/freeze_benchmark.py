#!/usr/bin/env python
"""Create or verify a content-addressed release; archives never include .env/data."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.versioning import freeze_release, verify_release


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--output-dir', type=Path)
    group.add_argument('--verify', type=Path)
    parser.add_argument('--version', default='week6-v1', help='Release identifier; use a new name after changes')
    args = parser.parse_args()
    manifest = verify_release(args.verify) if args.verify else freeze_release(args.output_dir, version_name=args.version)
    print(f"Verified release {manifest['version']}: {manifest['source_sha256']}")


if __name__ == '__main__':
    main()
