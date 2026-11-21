#!/usr/bin/env python3
"""
scripts/download_data.py

Reproducible, pinned dataset downloader for RailRoute.
Downloads the Indian Railways dataset from datameet/railways pinned to
a specific Git commit SHA and verifies SHA-256 checksums.

Usage:
    python scripts/download_data.py [--force] [--verify-only] [--data-dir PATH]
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.error
import urllib.request
from pathlib import Path

# Pinned Git commit SHA from datameet/railways (master branch commit on 2016-08-08)
PINNED_COMMIT_SHA = "e0c538a1e41ae5eace454d2818902e1065608e16"

# Base raw URL pinned to exact commit hash
RAW_BASE_URL = (
    f"https://raw.githubusercontent.com/datameet/railways/{PINNED_COMMIT_SHA}"
)

# Expected files and their verified SHA-256 checksums and expected sizes in bytes
DATASET_FILES: dict[str, dict[str, str | int]] = {
    "stations.json": {
        "sha256": "9bd5e1da3a859e5359a95f40b6009aa468efb177da4faac57ffdcd7daeb4df18",
        "expected_bytes": 1864683,
        "description": "Station GeoJSON FeatureCollection (Point geometry and station properties)",
    },
    "trains.json": {
        "sha256": "e434d9c56016ccdf2291ccd446586ef87a7fab101084efa5f68871ab27800167",
        "expected_bytes": 14768598,
        "description": "Train GeoJSON FeatureCollection (LineString geometry and train properties)",
    },
    "schedules.json": {
        "sha256": "105d63816acb177eac30a7d156eb2d312625a42ddebd273edee810d2989878ec",
        "expected_bytes": 82174280,
        "description": "Schedule JSON array of train stop records",
    },
}

CHUNK_SIZE = 1024 * 1024  # 1 MB


def compute_sha256(filepath: Path) -> str:
    """Compute the SHA-256 hash of a file efficiently in chunks."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(CHUNK_SIZE):
            h.update(chunk)
    return h.hexdigest()


def verify_file(filepath: Path, expected_hash: str) -> bool:
    """Verify that a file exists and matches the expected SHA-256 hash."""
    if not filepath.is_file():
        return False
    actual_hash = compute_sha256(filepath)
    return actual_hash.lower() == expected_hash.lower()


def download_file(url: str, dest_path: Path, expected_hash: str) -> None:
    """Download a file with streaming and SHA-256 verification."""
    temp_path = dest_path.with_suffix(dest_path.suffix + ".part")
    h = hashlib.sha256()
    downloaded_bytes = 0

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "RailRoute-Downloader/1.0"},
    )

    print(f"Downloading from {url}...")
    try:
        with urllib.request.urlopen(req) as response:
            total_size_hdr = response.headers.get("Content-Length")
            total_size = int(total_size_hdr) if total_size_hdr else None

            with open(temp_path, "wb") as out_f:
                while chunk := response.read(CHUNK_SIZE):
                    out_f.write(chunk)
                    h.update(chunk)
                    downloaded_bytes += len(chunk)
                    if total_size:
                        pct = (downloaded_bytes / total_size) * 100
                        print(
                            f"  Progress: {downloaded_bytes / (1024*1024):.2f} MB / "
                            f"{total_size / (1024*1024):.2f} MB ({pct:.1f}%)",
                            end="\r",
                            flush=True,
                        )
                    else:
                        print(
                            f"  Downloaded {downloaded_bytes / (1024*1024):.2f} MB",
                            end="\r",
                            flush=True,
                        )
        print()
    except Exception as exc:
        if temp_path.exists():
            temp_path.unlink()
        raise RuntimeError(f"Failed to download {url}: {exc}") from exc

    actual_hash = h.hexdigest()
    if actual_hash.lower() != expected_hash.lower():
        if temp_path.exists():
            temp_path.unlink()
        raise ValueError(
            f"Checksum verification failed for {dest_path.name}!\n"
            f"  Expected: {expected_hash}\n"
            f"  Actual:   {actual_hash}"
        )

    if dest_path.exists():
        dest_path.unlink()
    temp_path.rename(dest_path)
    print(f"  Verified SHA-256: {actual_hash}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Download and verify pinned Indian Railways dataset."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "data",
        help="Directory to store dataset files (default: repo_root/data)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-download even if files exist and checksums match.",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Only verify existing files, do not download.",
    )
    args = parser.parse_args()

    data_dir: Path = args.data_dir
    data_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("RailRoute Dataset Downloader & Integrity Verifier")
    print(f"Pinned Repository:  datameet/railways")
    print(f"Pinned Commit SHA:  {PINNED_COMMIT_SHA}")
    print(f"Destination:        {data_dir.resolve()}")
    print("=" * 70)

    all_passed = True
    for filename, meta in DATASET_FILES.items():
        expected_hash = str(meta["sha256"])
        expected_bytes = int(meta["expected_bytes"])
        desc = str(meta["description"])
        filepath = data_dir / filename

        print(f"\n[{filename}] - {desc}")
        print(f"  Expected size:   {expected_bytes:,} bytes")
        print(f"  Expected SHA256: {expected_hash}")

        if filepath.exists() and not args.force:
            print("  Checking existing file...")
            actual_hash = compute_sha256(filepath)
            if actual_hash.lower() == expected_hash.lower():
                print("  [OK] File exists and SHA-256 checksum matches. Skipping download.")
                continue
            else:
                print(f"  [MISMATCH] Existing file hash {actual_hash} != {expected_hash}")
                if args.verify_only:
                    all_passed = False
                    continue
                print("  Re-downloading...")

        if args.verify_only:
            print("  [MISSING] File not found.")
            all_passed = False
            continue

        url = f"{RAW_BASE_URL}/{filename}"
        try:
            download_file(url, filepath, expected_hash)
            print(f"  [OK] Successfully downloaded and verified {filename}")
        except Exception as err:
            print(f"  [ERROR] {err}", file=sys.stderr)
            return 1

    print("\n" + "=" * 70)
    if args.verify_only:
        if all_passed:
            print("ALL DATASET FILES VERIFIED SUCCESSFULLY.")
            return 0
        else:
            print("VERIFICATION FAILED FOR ONE OR MORE FILES.", file=sys.stderr)
            return 1

    print("ALL DATASET FILES DOWNLOADED AND VERIFIED SUCCESSFULLY.")
    print("=" * 70)
    return 0


if __name__ == "__main__":
    sys.exit(main())
