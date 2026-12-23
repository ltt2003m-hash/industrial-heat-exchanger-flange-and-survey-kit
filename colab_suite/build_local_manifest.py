#!/usr/bin/env python3
"""汇总 Track A/B/C 本地核心产出并写入 local_outputs/manifest.json，供 Wave-2 M2 发布至 GitHub Pages。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

IMMUTABLE_BENCH_SHA256 = "16ea200a2729905b25b55f8a3f48c1917dd421dc097c44247556d79e6a9364fa"


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build_manifest(suite_dir: Path) -> Dict[str, Any]:
    out_root = suite_dir / "local_outputs"
    cad_dir = out_root / "cad"
    ds_dir = out_root / "dataset"
    bench_dir = out_root / "bench"

    cad_catalog = json.loads((cad_dir / "cad_catalog.json").read_text(encoding="utf-8"))
    ds_pkg = json.loads((ds_dir / "datapackage.json").read_text(encoding="utf-8"))
    lb = json.loads((bench_dir / "leaderboard.json").read_text(encoding="utf-8"))

    assert lb["bench_integrity"]["sha256"] == IMMUTABLE_BENCH_SHA256

    files: List[Dict[str, Any]] = []
    for fp in sorted(out_root.rglob("*")):
        if fp.is_file() and fp.name != "manifest.json":
            rel = str(fp.relative_to(out_root)).replace("\\", "/")
            files.append({
                "relative_path": rel,
                "bytes": fp.stat().st_size,
                "sha256": _sha256(fp),
            })

    manifest = {
        "schema_version": "2026.12.22",
        "publisher": "MAZELU Heat Exchange",
        "portal": "https://www.wxjnhr.com/",
        "contact_email": "sales@wxjnhr.com",
        "contact_phone": "+86 187 9561 3962",
        "regulatory_scope": "Atmospheric (<0.1 MPa gauge) / EU PED Art. 4(3) SEP",
        "wave2_publish_target": "ltt2003m-hash.github.io/downloads/r3-open-pack/",
        "summary": {
            "track_a_cad_assets": cad_catalog["total_assets"],
            "track_a_dxf_count": len(list((cad_dir / "dxf").glob("*.dxf"))),
            "track_a_stl_count": len(list((cad_dir / "stl").glob("*.stl"))),
            "track_b_dataset_rows": ds_pkg["row_count"],
            "track_c_bench_sha256": IMMUTABLE_BENCH_SHA256,
            "track_c_sample_size": lb["sample_size"],
            "total_output_files": len(files),
        },
        "files": files,
    }
    (out_root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    m = build_manifest(Path(__file__).resolve().parent)
    print(json.dumps(m["summary"], ensure_ascii=False, indent=2))
