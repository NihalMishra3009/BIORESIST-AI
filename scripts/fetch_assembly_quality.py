"""Fetch real genome assembly quality metadata from NCBI Datasets API v2 for the Phase 1 cohort."""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pandas as pd
import yaml

from download_data import _enable_ipv4_only, compute_hashes

NCBI_DATASETS_URL = "https://api.ncbi.nlm.nih.gov/datasets/v2/genome/dataset_report"


def fetch_assembly_quality(
    accessions: list[str],
    out_path: Path,
    batch_size: int = 400,
    force: bool = False,
) -> Path:
    """Query NCBI Datasets v2 dataset_report in batches and save Parquet + manifest."""
    if out_path.exists() and not force:
        print(f"Using cached assembly quality file: {out_path}")
        return out_path

    _enable_ipv4_only()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, object]] = []
    t0 = time.monotonic()

    with httpx.Client(timeout=httpx.Timeout(60.0, connect=20.0)) as client:
        for i in range(0, len(accessions), batch_size):
            batch = accessions[i : i + batch_size]
            page_token: str | None = None
            while True:
                payload: dict[str, object] = {"accessions": batch, "page_size": 1000}
                if page_token:
                    payload["page_token"] = page_token
                resp = None
                for attempt in range(1, 5):
                    try:
                        resp = client.post(NCBI_DATASETS_URL, json=payload)
                        resp.raise_for_status()
                        break
                    except Exception:  # noqa: BLE001
                        if attempt == 4:
                            raise
                        time.sleep(attempt * 2)
                data = resp.json()
                for rep in data.get("reports", []):
                    stats = rep.get("assembly_stats") or {}
                    info = rep.get("assembly_info") or {}
                    checkm = rep.get("checkm_info") or {}
                    org = rep.get("organism") or {}
                    records.append(
                        {
                            "assembly_ID": rep.get("accession"),
                            "current_accession": rep.get("current_accession"),
                            "ncbi_organism_name": org.get("organism_name"),
                            "ncbi_tax_id": org.get("tax_id"),
                            "assembly_level": info.get("assembly_level"),
                            "assembly_status": info.get("assembly_status"),
                            "total_sequence_length": pd.to_numeric(
                                stats.get("total_sequence_length"), errors="coerce"
                            ),
                            "number_of_contigs": stats.get("number_of_contigs"),
                            "contig_n50": stats.get("contig_n50"),
                            "contig_l50": stats.get("contig_l50"),
                            "number_of_scaffolds": stats.get("number_of_scaffolds"),
                            "scaffold_n50": stats.get("scaffold_n50"),
                            "gc_percent": stats.get("gc_percent"),
                            "checkm_completeness": checkm.get("completeness"),
                            "checkm_contamination": checkm.get("contamination"),
                            "checkm_version": checkm.get("checkm_version"),
                        }
                    )
                page_token = data.get("next_page_token")
                if not page_token:
                    break
            done = min(i + batch_size, len(accessions))
            print(
                f"  Fetched {done}/{len(accessions)} assemblies ({len(records)} reports, {time.monotonic()-t0:.1f}s)",
                flush=True,
            )

    df = pd.DataFrame(records).drop_duplicates(subset=["assembly_ID"])
    df.to_parquet(out_path, index=False)
    hashes = compute_hashes(out_path)
    manifest = {
        "source_name": "NCBI Datasets API v2 (genome/dataset_report)",
        "endpoint": NCBI_DATASETS_URL,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "queried_accessions": len(accessions),
        "returned_reports": len(df),
        "local_path": str(out_path.as_posix()),
        "md5": hashes["md5"],
        "sha256": hashes["sha256"],
    }
    manifest_path = out_path.parent / "source_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(df)} assembly quality records to {out_path}")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/cohort_selection_config.yaml"))
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument(
        "--out-path", type=Path, default=Path("data/external/ncbi_datasets/assembly_quality.parquet")
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    species = cfg["organism"]["species"]
    ont = cfg["selected_antibiotic"]["antibiotic_ontology"]

    pheno = pd.read_parquet(args.raw_dir / "phenotype.parquet", columns=["species", "antibiotic_ontology", "assembly_ID"])
    geno = pd.read_parquet(args.raw_dir / "genotype.parquet", columns=["species", "assembly_ID"])
    matched_asm = set(geno.loc[geno["species"] == species, "assembly_ID"].dropna())
    target_asms = sorted(
        set(
            pheno.loc[
                (pheno["species"] == species)
                & (pheno["antibiotic_ontology"] == ont)
                & (pheno["assembly_ID"].isin(matched_asm)),
                "assembly_ID",
            ].dropna()
        )
    )
    fetch_assembly_quality(target_asms, out_path=args.out_path, force=args.force)


if __name__ == "__main__":
    main()
