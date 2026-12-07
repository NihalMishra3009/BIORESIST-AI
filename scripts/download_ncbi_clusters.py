"""Download NCBI Pathogen Detection E. coli / Shigella SNP cluster mapping with provenance."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from download_data import _enable_ipv4_only, compute_hashes, download_file

DEFAULT_PDG = "PDG000000004.6503"
BASE_URL = "https://ftp.ncbi.nlm.nih.gov/pathogen/Results/Escherichia_coli_Shigella/latest_snps/Clusters"


def run_download(pdg_release: str, out_dir: Path, force: bool = False) -> Path:
    """Download NCBI Pathogen Detection cluster_list.tsv and descriptor XML with SHA-256 manifest."""
    _enable_ipv4_only()
    out_dir.mkdir(parents=True, exist_ok=True)
    fname = f"{pdg_release}.reference_target.cluster_list.tsv"
    url = f"{BASE_URL}/{fname}"
    dest = out_dir / fname
    print(f"Fetching {url} -> {dest}", flush=True)
    download_file(url, dest, force=force)
    hashes = compute_hashes(dest)

    manifest = {
        "source_name": "NCBI Pathogen Detection (Escherichia coli / Shigella)",
        "pdg_release": pdg_release,
        "url": url,
        "local_path": str(dest.as_posix()),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "size_bytes": dest.stat().st_size,
        "md5": hashes["md5"],
        "sha256": hashes["sha256"],
        "purpose": "Genomic SNP cluster (PDS_acc) cross-check for lineage-aware splitting",
    }
    manifest_path = out_dir / "source_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {manifest_path}", flush=True)
    return manifest_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdg-release", default=DEFAULT_PDG)
    parser.add_argument("--out-dir", type=Path, default=Path("data/external/ncbi_pathogen_detection"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    run_download(pdg_release=args.pdg_release, out_dir=args.out_dir, force=args.force)


if __name__ == "__main__":
    main()
