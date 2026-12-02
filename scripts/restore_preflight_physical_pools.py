"""Restore pinned public inputs and the original hybrid physical pool locally."""

from __future__ import annotations

import argparse
import pickle
import urllib.request
from pathlib import Path

from task_offloading.semantic.experiment import (
    load_json_object,
    sha256,
    write_json_atomic,
)
from task_offloading.sim.trace_hybrid import load_physical_pools

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/preflight_offloading"
POOL = ROOT / "artifacts/preflight_offloading/physical_pools.pkl"
SOURCES = {
    "uci_mec_execution_times_859": (
        "https://archive.ics.uci.edu/static/public/859/"
        "image+recognition+task+execution+times+in+mobile+edge+computing.zip"
    ),
    "bupt_edge_computing_dataset": (
        "https://codeload.github.com/BuptMecMigration/Edge-Computing-Dataset/zip/"
        "04e664fab9cdb2a58d04ebc615cd74405e6062e2"
    ),
    "eua_dataset": (
        "https://codeload.github.com/PhuLai/eua-dataset/zip/"
        "61238e00a6f01019c8a6ba1619675337a879a3d4"
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download-missing", action="store_true")
    args = parser.parse_args()
    registry = load_json_object(ROOT / "configs/data_sources.v1.json")
    records = {row["id"]: row for row in registry["sources"]}
    paths = {}
    provenance = {}
    RAW.mkdir(parents=True, exist_ok=True)
    for source_id, url in SOURCES.items():
        artifact = records[source_id]["artifacts"][0]
        path = RAW / artifact["filename"]
        if not path.exists():
            if not args.download_missing:
                raise FileNotFoundError(f"missing pinned source: {path}")
            print(f"Downloading {source_id}", flush=True)
            request = urllib.request.Request(
                url, headers={"User-Agent": "MEC-research"}
            )
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = response.read()
            import hashlib

            if hashlib.sha256(payload).hexdigest() != artifact["checksum"]["value"]:
                raise ValueError(f"downloaded bytes differ from pinned {source_id}")
            path.write_bytes(payload)
        if sha256(path) != artifact["checksum"]["value"]:
            raise ValueError(f"local source checksum mismatch: {source_id}")
        paths[source_id] = path
        provenance[source_id] = {
            "url": url,
            "path": path.relative_to(ROOT).as_posix(),
            "sha256": sha256(path),
        }
        print(f"Verified {source_id}", flush=True)
    pools = load_physical_pools(
        uci_zip=paths["uci_mec_execution_times_859"],
        bupt_zip=paths["bupt_edge_computing_dataset"],
        eua_zip=paths["eua_dataset"],
        window=64,
        key=b"thesis-local-only-bupt-pseudonym-key-v1",
    )
    POOL.parent.mkdir(parents=True, exist_ok=True)
    with POOL.open("wb") as handle:
        pickle.dump(pools, handle)
    write_json_atomic(
        POOL.with_suffix(".manifest.json"),
        {
            "sources": provenance,
            "pool_sha256": sha256(POOL),
            "train_windows": len(pools.train_windows),
            "test_windows": len(pools.test_windows),
            "eua_locations": len(pools.user_edge_distances_m),
            "algorithm": "task_offloading.sim.trace_hybrid.load_physical_pools",
            "bupt_split": "day <24 train, day >=24 evaluation",
            "raw_and_derived_rows_are_local_only": True,
        },
    )
    print(f"Restored original hybrid pool: {POOL}", flush=True)


if __name__ == "__main__":
    main()
