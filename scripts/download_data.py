"""Download EMBL-EBI AMR Portal release files and capture cryptographic provenance."""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import socket
import threading
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import httpx

DEFAULT_RELEASE = "2026-07"
BASE_URL = "https://ftp.ebi.ac.uk/pub/databases/amr_portal/releases"
TARGET_FILES = [
    "manifest.yaml",
    "md5sums",
    "phenotype_genotype_merged.parquet",
    "phenotype.parquet",
    "genotype.parquet",
]
CHUNK_SIZE = 512 * 1024  # 512 KiB per HTTP Range chunk
MAX_WORKERS = 4


def _enable_ipv4_only() -> None:
    """Restrict DNS resolution to IPv4 so broken IPv6 routes do not stall downloads."""
    orig_getaddrinfo = socket.getaddrinfo

    def ipv4_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
        results = orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)
        return results if results else orig_getaddrinfo(host, port, family, type, proto, flags)

    socket.getaddrinfo = ipv4_getaddrinfo


def compute_hashes(path: Path) -> dict[str, str]:
    """Compute MD5 and SHA-256 hex digests for a file in streaming chunks."""
    md5 = hashlib.md5()
    sha256 = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            md5.update(chunk)
            sha256.update(chunk)
    return {"md5": md5.hexdigest(), "sha256": sha256.hexdigest()}


def parse_md5sums(md5_path: Path) -> dict[str, str]:
    """Parse standard md5sums file mapping filename -> expected md5."""
    mapping: dict[str, str] = {}
    for line in md5_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) >= 2:
            mapping[parts[1].lstrip("*")] = parts[0].lower()
    return mapping


def _download_small_file(url: str, dest: Path) -> None:
    tmp_path = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "BioResist-AI/0.1"})
    with urllib.request.urlopen(req, timeout=60) as resp, tmp_path.open("wb") as out:
        out.write(resp.read())
    tmp_path.replace(dest)


def _download_range_chunk(
    url: str,
    start: int,
    end: int,
    tmp_path: Path,
    write_lock: threading.Lock,
    expected_len: int,
) -> int:
    headers = {"Range": f"bytes={start}-{end}", "User-Agent": "BioResist-AI/0.1"}
    last_err: Exception | None = None
    for attempt in range(1, 10):
        try:
            with httpx.Client(timeout=httpx.Timeout(25.0, connect=15.0), follow_redirects=True) as client:
                resp = client.get(url, headers=headers)
                if resp.status_code not in (200, 206):
                    raise RuntimeError(f"Unexpected HTTP {resp.status_code} for bytes {start}-{end}")
                data = resp.content
                if len(data) != expected_len:
                    raise RuntimeError(
                        f"Short read for bytes {start}-{end}: got {len(data)}, expected {expected_len}"
                    )
                with write_lock:
                    with tmp_path.open("r+b") as fh:
                        fh.seek(start)
                        fh.write(data)
                return len(data)
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(min(attempt, 5))
    raise RuntimeError(f"Failed chunk {start}-{end} for {url}: {last_err}")


def download_file(url: str, dest: Path, force: bool = False) -> None:
    """Download a remote file using parallel HTTP Range requests when supported."""
    if dest.exists() and not force:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)

    with httpx.Client(timeout=httpx.Timeout(30.0, connect=20.0), follow_redirects=True) as client:
        head = client.head(url, headers={"User-Agent": "BioResist-AI/0.1"})
        head.raise_for_status()
        total_bytes = int(head.headers.get("content-length", "0"))
        accept_ranges = head.headers.get("accept-ranges", "").lower()

    if total_bytes <= CHUNK_SIZE or accept_ranges != "bytes":
        _download_small_file(url, dest)
        return

    tmp_path = dest.with_suffix(dest.suffix + ".part")
    with tmp_path.open("wb") as fh:
        fh.truncate(total_bytes)

    ranges: list[tuple[int, int, int]] = []
    offset = 0
    while offset < total_bytes:
        end = min(offset + CHUNK_SIZE - 1, total_bytes - 1)
        ranges.append((offset, end, end - offset + 1))
        offset = end + 1

    write_lock = threading.Lock()
    completed = 0
    last_printed = -1
    t0 = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = [
            pool.submit(_download_range_chunk, url, s, e, tmp_path, write_lock, length)
            for s, e, length in ranges
        ]
        for fut in concurrent.futures.as_completed(futures):
            completed += fut.result()
            pct = (completed / total_bytes) * 100
            bucket = int(pct) // 10
            elapsed = max(time.monotonic() - t0, 0.1)
            rate_kbps = (completed / 1024) / elapsed
            if completed == total_bytes or bucket > last_printed:
                last_printed = bucket
                print(
                    f"  {dest.name}: {completed}/{total_bytes} bytes ({pct:.1f}%, {rate_kbps:.1f} KiB/s)",
                    flush=True,
                )

    if tmp_path.stat().st_size != total_bytes:
        raise RuntimeError(f"Size mismatch for {dest.name}: {tmp_path.stat().st_size} != {total_bytes}")
    os.replace(tmp_path, dest)


def run_download(release: str, raw_dir: Path, force: bool = False) -> Path:
    """Download release files, verify MD5 checksums, and write source_manifest.json."""
    _enable_ipv4_only()
    release_url = f"{BASE_URL}/{release}"
    raw_dir.mkdir(parents=True, exist_ok=True)
    retrieved_at = datetime.now(timezone.utc).isoformat()

    downloaded: dict[str, dict[str, object]] = {}
    for fname in TARGET_FILES:
        url = f"{release_url}/{fname}"
        dest = raw_dir / fname
        print(f"Fetching {url} -> {dest}", flush=True)
        download_file(url, dest, force=force)
        hashes = compute_hashes(dest)
        downloaded[fname] = {
            "url": url,
            "local_path": str(dest.as_posix()),
            "size_bytes": dest.stat().st_size,
            "md5": hashes["md5"],
            "sha256": hashes["sha256"],
        }

    expected_md5s = parse_md5sums(raw_dir / "md5sums")
    verification_results: dict[str, dict[str, object]] = {}
    for fname in ("phenotype.parquet", "genotype.parquet", "phenotype_genotype_merged.parquet"):
        expected = expected_md5s.get(fname)
        actual = downloaded[fname]["md5"]
        matched = expected is not None and expected == actual
        verification_results[fname] = {
            "expected_md5": expected,
            "actual_md5": actual,
            "md5_verified": matched,
        }
        if not matched:
            raise RuntimeError(
                f"MD5 mismatch for {fname}: expected {expected}, got {actual}"
            )

    manifest = {
        "source_name": "EMBL-EBI Antimicrobial Resistance (AMR) Portal",
        "portal_url": "https://www.ebi.ac.uk/amr",
        "documentation_url": "https://www.ebi.ac.uk/amr/developers/",
        "release": release,
        "release_base_url": release_url,
        "retrieved_at_utc": retrieved_at,
        "files": downloaded,
        "checksum_verification": verification_results,
        "notes": [
            "Raw files preserved untouched without transformation.",
            "Note: upstream manifest.yaml lists plural filenames while actual FTP files and md5sums use singular names.",
        ],
    }

    manifest_path = raw_dir / "source_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote verified manifest to {manifest_path}", flush=True)
    return manifest_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", default=DEFAULT_RELEASE, help="EMBL-EBI AMR Portal release tag")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"), help="Directory to store untouched raw files")
    parser.add_argument("--force", action="store_true", help="Re-download existing files")
    args = parser.parse_args()
    run_download(release=args.release, raw_dir=args.raw_dir, force=args.force)


if __name__ == "__main__":
    main()
