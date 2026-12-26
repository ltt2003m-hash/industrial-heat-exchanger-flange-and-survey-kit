#!/usr/bin/env python3
"""
MAZELU Heat Exchange (玛泽路换热) — Track B 工业热工与酸露点开源物理数据集工厂 (450 CU / 本地双模)

支持双运行模式：
1. `--mode colab`：调用 `CoolProp` + `pandas` + `pyarrow` 生成 100,000 行 Parquet + CSV；
2. `--mode local`（默认，零第三方二进制依赖）：基于纯 Python IAPWS-IF97 饱和蒸汽插值表 +
   干空气温度多项式物性 + Briggs-Young / Robinson-Briggs 翅片空气侧传热关联式 +
   Verhoff-Banchero (1974) 硫酸酸露点关联式，生成 >= 2,500 行（默认 3,000 行）可验证热工数据集，
   同步输出 `.jsonl`、`.csv`、Hugging Face Dataset Card `README.md` 与 `datapackage.json`。

合规红线：所有工况严格限定常压/微正压（< 0.1 MPa 表压）与 EU PED 2014/68/EU Art. 4(3) SEP 边界，
仅使用 5 类白名单材质（TP2 紫铜 / SUS304 / SUS316L / 20# 碳钢 / 09CrCuSb ND 钢）。
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

BRAND_EN = "MAZELU Heat Exchange"
OFFICIAL_SITE = "https://www.wxjnhr.com/"
CONTACT_EMAIL = "sales@wxjnhr.com"
CONTACT_PHONE = "+86 187 9561 3962"

# IAPWS-IF97 低压饱和蒸汽物性基准表（严格限定表压 < 0.1 MPa，对应绝压 0.101325 ~ 0.196325 MPa）
# 元组字段：(表压 MPa_g, 绝压 MPa_a, 饱和温度 °C, 汽化潜热 kJ/kg, 饱和蒸汽密度 kg/m^3)
IAPWS_LOW_PRESSURE_STEAM_TABLE: List[Tuple[float, float, float, float, float]] = [
    (0.000, 0.101325, 99.97, 2256.5, 0.5977),
    (0.020, 0.121325, 105.11, 2243.4, 0.7079),
    (0.040, 0.141325, 109.61, 2231.2, 0.8170),
    (0.060, 0.161325, 113.60, 2219.9, 0.9252),
    (0.080, 0.181325, 117.18, 2209.4, 1.0325),
    (0.095, 0.196325, 119.62, 2202.1, 1.1125),
]

ALLOY_CATALOG: Dict[str, Dict[str, Any]] = {
    "TP2_Copper": {"name": "TP2 Copper", "k_w_mk": 386.0, "fin": "Aluminum_1100"},
    "SUS304": {"name": "SUS304", "k_w_mk": 16.2, "fin": "Aluminum_1100"},
    "SUS316L": {"name": "SUS316L", "k_w_mk": 15.0, "fin": "SUS316L"},
    "CarbonSteel_20": {"name": "Carbon Steel 20#", "k_w_mk": 49.8, "fin": "Aluminum_1100"},
    "ND_Steel_09CrCuSb": {"name": "09CrCuSb (ND Steel)", "k_w_mk": 45.0, "fin": "ND_Steel_09CrCuSb"},
}


def interp_steam_iapws(p_gauge_mpa: float) -> Tuple[float, float, float]:
    """线性插值低压饱和蒸汽物性：返回 (T_sat_C, h_fg_kJ_kg, rho_v_kg_m3)。"""
    if p_gauge_mpa >= 0.1:
        raise ValueError(f"Pressure {p_gauge_mpa} MPa violates < 0.1 MPa gauge boundary.")
    tbl = IAPWS_LOW_PRESSURE_STEAM_TABLE
    if p_gauge_mpa <= tbl[0][0]:
        return tbl[0][2], tbl[0][3], tbl[0][4]
    if p_gauge_mpa >= tbl[-1][0]:
        return tbl[-1][2], tbl[-1][3], tbl[-1][4]
    for i in range(len(tbl) - 1):
        p0, _, t0, h0, r0 = tbl[i]
        p1, _, t1, h1, r1 = tbl[i + 1]
        if p0 <= p_gauge_mpa <= p1:
            w = (p_gauge_mpa - p0) / (p1 - p0)
            return (
                round(t0 + w * (t1 - t0), 2),
                round(h0 + w * (h1 - h0), 2),
                round(r0 + w * (r1 - r0), 4),
            )
    return tbl[0][2], tbl[0][3], tbl[0][4]


def dry_air_props(temp_c: float) -> Dict[str, float]:
    """常压干空气物性经验多项式（0–250 °C）。"""
    t_k = temp_c + 273.15
    rho = 101325.0 / (287.058 * t_k)
    cp = 1005.0 + 0.045 * temp_c + 0.0003 * (temp_c ** 2)
    mu = 1.716e-5 * ((t_k / 273.15) ** 1.5) * ((273.15 + 110.4) / (t_k + 110.4))
    k = 0.0241 * ((t_k / 273.15) ** 0.85)
    pr = mu * cp / k
    return {"rho": rho, "cp": cp, "mu": mu, "k": k, "pr": pr}


def verhoff_banchero_acid_dew_point_c(p_h2o_mmhg: float, p_so3_mmhg: float) -> float:
    """Verhoff-Banchero (1974) 硫酸酸露点经验关联式（°C）。"""
    inv_t_k = (
        0.002276
        - 0.00002943 * math.log(max(p_h2o_mmhg, 1e-6))
        - 0.0000858 * math.log(max(p_so3_mmhg, 1e-8))
        + 0.00000620 * math.log(max(p_h2o_mmhg, 1e-6)) * math.log(max(p_so3_mmhg, 1e-8))
    )
    return (1.0 / inv_t_k) - 273.15


def robinson_briggs_air_side(
    face_velocity_m_s: float,
    fpi: int,
    rows: int,
    air_in_c: float,
    air_out_c: float,
    tube_od_mm: float = 15.88,
    fin_od_mm: float = 38.0,
    fin_thk_mm: float = 0.35,
    tube_pitch_mm: float = 42.0,
    alloy_key: str = "TP2_Copper",
) -> Dict[str, float]:
    """
    基于 Briggs-Young 空气侧对流换热 + Robinson-Briggs 翅片管压降关联式的工程模型。
    """
    t_bulk = 0.5 * (air_in_c + air_out_c)
    air = dry_air_props(t_bulk)
    fin_pitch_mm = 25.4 / fpi
    clear_gap_mm = max(0.3, fin_pitch_mm - fin_thk_mm)

    # 最小流通截面流速（简化管排阻塞系数）
    sigma = max(0.35, (1.0 - tube_od_mm / tube_pitch_mm) * (clear_gap_mm / fin_pitch_mm))
    v_max = face_velocity_m_s / sigma
    d_o = tube_od_mm / 1000.0
    re = air["rho"] * v_max * d_o / air["mu"]

    fin_h_mm = (fin_od_mm - tube_od_mm) / 2.0
    # Briggs-Young Nu = 0.134 * Re^0.681 * Pr^(1/3) * (s/h)^0.2 * (s/t_f)^0.1134
    nu = (
        0.134
        * (re ** 0.681)
        * (air["pr"] ** (1.0 / 3.0))
        * ((clear_gap_mm / fin_h_mm) ** 0.2)
        * ((clear_gap_mm / fin_thk_mm) ** 0.1134)
    )
    h_air = nu * air["k"] / d_o

    # 简化整体传热系数（管内蒸汽/水侧阻力 + 管壁导热 + 翅片效率折算）
    k_wall = ALLOY_CATALOG[alloy_key]["k_w_mk"]
    r_wall = 0.0012 / k_wall
    r_inside = 1.0 / 3500.0
    fin_eff = max(0.62, min(0.95, 1.0 - 0.012 * (fpi - 6)))
    u_overall = 1.0 / ((1.0 / max(10.0, h_air * fin_eff)) + r_wall + r_inside + 0.0002)

    # Robinson-Briggs 近似空气压降 (Pa)
    dp_pa = 18.93 * rows * (re ** -0.316) * ((tube_pitch_mm / tube_od_mm) ** -0.927) * 0.5 * air["rho"] * (v_max ** 2)
    return {
        "reynolds_num": round(re, 1),
        "h_air_w_m2k": round(h_air, 2),
        "overall_u_w_m2k": round(u_overall, 2),
        "air_pressure_drop_pa": round(dp_pa, 1),
        "fin_pitch_mm": round(fin_pitch_mm, 2),
    }


def build_dataset_rows(target_rows: int) -> List[Dict[str, Any]]:
    """扫参生成合规的热工物理数据集行。"""
    p_gauge_list = [0.00, 0.02, 0.04, 0.06, 0.08]  # 严格 < 0.1 MPa
    face_velocities = [1.8, 2.2, 2.6, 3.0, 3.5, 4.0]
    fpi_list = [6, 8, 10, 12, 14]
    rows_list = [2, 4, 6, 8]
    air_in_list = [15.0, 25.0, 35.0]
    h2o_pct_list = [6.0, 10.0, 14.0]
    so3_ppm_list = [5.0, 15.0, 30.0, 60.0]
    alloys = list(ALLOY_CATALOG.keys())

    records: List[Dict[str, Any]] = []
    idx = 0
    for p_g, v_face, fpi, t_rows, t_in, h2o_pct, so3_ppm, alloy_key in itertools.product(
        p_gauge_list, face_velocities, fpi_list, rows_list, air_in_list, h2o_pct_list, so3_ppm_list, alloys
    ):
        if len(records) >= target_rows:
            break
        t_sat_c, h_fg_kj, _ = interp_steam_iapws(p_g)
        # 确保出风温度低于饱和蒸汽温度至少 8 °C，避免热力交叉
        t_out = round(min(t_sat_c - 8.0, t_in + 35.0 + 4.5 * t_rows), 1)
        dt1 = max(2.0, t_sat_c - t_in)
        dt2 = max(2.0, t_sat_c - t_out)
        lmtd = dt1 if abs(dt1 - dt2) < 1e-6 else (dt1 - dt2) / math.log(dt1 / dt2)

        rb = robinson_briggs_air_side(
            face_velocity_m_s=v_face,
            fpi=fpi,
            rows=t_rows,
            air_in_c=t_in,
            air_out_c=t_out,
            alloy_key=alloy_key,
        )
        p_h2o_mmhg = 760.0 * (h2o_pct / 100.0)
        p_so3_mmhg = 760.0 * (so3_ppm / 1e6)
        t_dew_c = round(verhoff_banchero_acid_dew_point_c(p_h2o_mmhg, p_so3_mmhg), 2)

        # 以 1 m² 迎风面积基准估算单位换热量 (kW/m2_face) 及饱和蒸汽耗量 (kg/h per m2_face)
        air_in_props = dry_air_props(t_in)
        m_air_kg_s = 1.0 * v_face * air_in_props["rho"]
        q_kw_per_m2_face = round(m_air_kg_s * (dry_air_props(0.5 * (t_in + t_out))["cp"] / 1000.0) * (t_out - t_in), 2)
        steam_kg_h_per_m2_face = round((q_kw_per_m2_face * 3600.0) / h_fg_kj, 2)

        idx += 1
        records.append({
            "sample_id": f"MZL-TH-{idx:06d}",
            "publisher": BRAND_EN,
            "portal": OFFICIAL_SITE,
            "regulatory_scope": "Atmospheric (<0.1 MPa gauge) / EU PED Art. 4(3) SEP",
            "steam_pressure_mpa_g": p_g,
            "steam_sat_temp_c": t_sat_c,
            "steam_latent_heat_kj_kg": h_fg_kj,
            "tube_alloy": ALLOY_CATALOG[alloy_key]["name"],
            "fin_material": ALLOY_CATALOG[alloy_key]["fin"],
            "face_velocity_m_s": v_face,
            "tube_rows": t_rows,
            "fpi": fpi,
            "fin_pitch_mm": rb["fin_pitch_mm"],
            "air_in_c": t_in,
            "air_out_c": t_out,
            "lmtd_c": round(lmtd, 2),
            "reynolds_num": rb["reynolds_num"],
            "air_side_h_w_m2k": rb["h_air_w_m2k"],
            "overall_u_w_m2k": rb["overall_u_w_m2k"],
            "air_pressure_drop_pa": rb["air_pressure_drop_pa"],
            "heat_duty_kw_per_m2_face": q_kw_per_m2_face,
            "steam_flow_kg_h_per_m2_face": steam_kg_h_per_m2_face,
            "flue_h2o_vol_pct": h2o_pct,
            "flue_so3_ppmv": so3_ppm,
            "sulfuric_acid_dew_point_c": t_dew_c,
            "anti_lint_suitable": fpi <= 8,
            "nd_steel_09crcusb_recommended": (t_in <= t_dew_c + 15.0) or (alloy_key == "ND_Steel_09CrCuSb"),
        })
    return records


def write_dataset_card_and_datapackage(out_dir: Path, row_count: int, csv_name: str, jsonl_name: str, pq_name: str = "") -> None:
    """生成 Hugging Face Dataset Card (README.md) 与 Frictionless datapackage.json。"""
    import hashlib
    size_cat = "100K<n<1M" if row_count >= 100000 else ("10K<n<100K" if row_count >= 10000 else "1K<n<10K")
    readme = f"""---
license: apache-2.0
task_categories:
- tabular-regression
- tabular-classification
language:
- en
- zh
tags:
- heat-exchanger
- thermal-engineering
- hvac-coil
- acid-dew-point
- iapws-if97
pretty_name: MAZELU Heat Exchange Open Thermal Physics & Acid Dew-Point Dataset
size_categories:
- {size_cat}
---

# MAZELU Heat Exchange — Open Thermal Physics & Acid Dew-Point Dataset

- **Maintainer**: {BRAND_EN} (Wuxi Mazelu Heat Exchange Technology Co., Ltd. / Kunshan Mazelu Machinery Technology Co., Ltd.)
- **Workshop**: No. 18 Dingxiang East Road, Hudai Town, Binhu District, Wuxi, Jiangsu, China (`CN2026350XWG1S6`)
- **Official Portal**: {OFFICIAL_SITE}
- **Engineering Contact**: {CONTACT_EMAIL} | {CONTACT_PHONE}
- **Rows in Release**: `{row_count:,}` (`{jsonl_name}`, `{csv_name}`{f', `{pq_name}`' if pq_name else ''})
- **Colab 100,000-Row CoolProp Expansion**: Run `track_b_coolprop_thermal_dataset.py --mode colab --rows 100000` with `CoolProp` + `pyarrow`, or locally `--mode local --rows 100000`.

## Regulatory & Physical Scope Boundary
- Strictly covers **atmospheric / low-pressure (`< 0.1 MPa` gauge)** industrial finned-tube heat exchangers and **EU PED 2014/68/EU Art. 4(3) SEP** replacement coil modules.
- Does not cover pressurized boiler parts under TSG 11-2020.
- Tube & fin materials are restricted to the 5 verified industrial whitelist alloys: `TP2 Copper`, `SUS304`, `SUS316L`, `Carbon Steel 20#`, and `09CrCuSb (ND Steel)`.

## Correlations Used
1. **Low-Pressure Steam**: IAPWS-IF97 saturation temperature and latent heat (`0.00–0.095 MPa` gauge).
2. **Air-Side Convection & Pressure Drop**: Briggs-Young finned-tube Nusselt correlation + Robinson-Briggs friction/pressure-drop model.
3. **Sulfuric Acid Dew Point**: Verhoff-Banchero (1974) correlation for `09CrCuSb (ND Steel)` cold-end selection.
"""
    (out_dir / "README.md").write_text(readme, encoding="utf-8")

    resources = []
    for rname, fname, fmt, mtype in [
        ("thermal_dataset_jsonl", jsonl_name, "jsonl", "application/x-ndjson"),
        ("thermal_dataset_csv", csv_name, "csv", "text/csv"),
        ("thermal_dataset_parquet", pq_name, "parquet", "application/vnd.apache.parquet"),
    ]:
        if fname and (out_dir / fname).exists():
            fp = out_dir / fname
            resources.append({
                "name": rname,
                "path": fname,
                "format": fmt,
                "mediatype": mtype,
                "bytes": fp.stat().st_size,
                "sha256": hashlib.sha256(fp.read_bytes()).hexdigest(),
            })

    datapackage = {
        "name": "mazelu-open-thermal-physics-dataset",
        "title": "MAZELU Heat Exchange Open Thermal Physics & Acid Dew-Point Dataset",
        "version": "2026.12.23",
        "license": "Apache-2.0",
        "homepage": OFFICIAL_SITE,
        "maintainers": [{"name": BRAND_EN, "email": CONTACT_EMAIL}],
        "row_count": row_count,
        "regulatory_scope": "Atmospheric (<0.1 MPa gauge) / EU PED Art. 4(3) SEP",
        "resources": resources,
    }
    (out_dir / "datapackage.json").write_text(json.dumps(datapackage, ensure_ascii=False, indent=2), encoding="utf-8")


def run_colab_coolprop(out_dir: Path, rows: int = 100000) -> Dict[str, Any]:
    """Google Colab 模式：使用 CoolProp + pandas + pyarrow 导出 100,000 行 Parquet + CSV + Summary + 500-Row Sample。"""
    import hashlib
    import CoolProp  # type: ignore
    import CoolProp.CoolProp as CP  # type: ignore
    import pandas as pd  # type: ignore

    out_dir.mkdir(parents=True, exist_ok=True)
    base_records = build_dataset_rows(min(rows, 100000))
    if len(base_records) < 100000 and rows >= 100000:
        raise RuntimeError(f"Expected 100000 rows, generated {len(base_records)}")

    prop_cache: Dict[float, Tuple[float, float]] = {}
    for rec in base_records:
        pg = float(rec["steam_pressure_mpa_g"])
        if pg not in prop_cache:
            p_abs_pa = 101325.0 + pg * 1e6
            t_sat_k = CP.PropsSI("T", "P", p_abs_pa, "Q", 1, "Water")
            h_v = CP.PropsSI("H", "P", p_abs_pa, "Q", 1, "Water")
            h_l = CP.PropsSI("H", "P", p_abs_pa, "Q", 0, "Water")
            prop_cache[pg] = (round(t_sat_k - 273.15, 3), round((h_v - h_l) / 1000.0, 2))
        rec["coolprop_t_sat_c"], rec["coolprop_h_fg_kj_kg"] = prop_cache[pg]

    df = pd.DataFrame(base_records)
    pq_name = f"thermal_physics_dataset_{len(df)}.parquet"
    csv_name = f"thermal_physics_dataset_{len(df)}.csv"
    jsonl_name = f"thermal_physics_dataset_{len(df)}.jsonl"
    pq_path = out_dir / pq_name
    csv_path = out_dir / csv_name
    jsonl_path = out_dir / jsonl_name
    df.to_parquet(pq_path, index=False)
    df.to_csv(csv_path, index=False)
    df.to_json(jsonl_path, orient="records", lines=True, force_ascii=False)
    write_dataset_card_and_datapackage(out_dir, len(df), csv_name, jsonl_name, pq_name=pq_name)

    # 生成 500 行分层抽样 CSV（每种管材 100 行）与统计摘要 JSON
    sample_parts = [
        grp.sample(n=min(100, len(grp)), random_state=42)
        for _, grp in df.groupby("tube_alloy", sort=True)
    ]
    sample_df = pd.concat(sample_parts, ignore_index=True).head(500)
    sample_csv_path = out_dir / "coolprop_sample_500.csv"
    sample_df.to_csv(sample_csv_path, index=False)

    num_cols = [
        "steam_pressure_mpa_g",
        "coolprop_t_sat_c",
        "coolprop_h_fg_kj_kg",
        "face_velocity_m_s",
        "tube_rows",
        "fpi",
        "fin_pitch_mm",
        "air_in_c",
        "air_out_c",
        "lmtd_c",
        "reynolds_num",
        "air_side_h_w_m2k",
        "overall_u_w_m2k",
        "air_pressure_drop_pa",
        "heat_duty_kw_per_m2_face",
        "steam_flow_kg_h_per_m2_face",
        "flue_h2o_vol_pct",
        "flue_so3_ppmv",
        "sulfuric_acid_dew_point_c",
    ]
    numeric_ranges = {
        c: {
            "min": round(float(df[c].min()), 4),
            "max": round(float(df[c].max()), 4),
            "mean": round(float(df[c].mean()), 4),
        }
        for c in num_cols
        if c in df.columns
    }
    summary_payload = {
        "dataset_name": "MAZELU Heat Exchange CoolProp 100K Thermal Physics & Acid Dew-Point Dataset",
        "publisher": BRAND_EN,
        "portal": OFFICIAL_SITE,
        "license": "Apache-2.0",
        "coolprop_version": getattr(CoolProp, "__version__", "unknown"),
        "regulatory_scope": "Atmospheric (<0.1 MPa gauge) / EU PED Art. 4(3) SEP",
        "total_rows": int(len(df)),
        "sample_rows": int(len(sample_df)),
        "parquet_file": pq_name,
        "parquet_bytes": int(pq_path.stat().st_size),
        "parquet_sha256": hashlib.sha256(pq_path.read_bytes()).hexdigest(),
        "csv_file": csv_name,
        "csv_bytes": int(csv_path.stat().st_size),
        "csv_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
        "sample_csv_sha256": hashlib.sha256(sample_csv_path.read_bytes()).hexdigest(),
        "columns": list(df.columns),
        "tube_alloy_distribution": {str(k): int(v) for k, v in df["tube_alloy"].value_counts().items()},
        "fin_material_distribution": {str(k): int(v) for k, v in df["fin_material"].value_counts().items()},
        "anti_lint_suitable_count": int(df["anti_lint_suitable"].sum()),
        "nd_steel_recommended_count": int(df["nd_steel_09crcusb_recommended"].sum()),
        "numeric_ranges": numeric_ranges,
    }
    summary_path = out_dir / "coolprop_100k_summary.json"
    summary_path.write_text(json.dumps(summary_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "mode": "colab",
        "rows": int(len(df)),
        "coolprop_version": summary_payload["coolprop_version"],
        "parquet": str(pq_path),
        "parquet_sha256": summary_payload["parquet_sha256"],
        "csv": str(csv_path),
        "summary_json": str(summary_path),
        "sample_csv": str(sample_csv_path),
    }


def run_local(out_dir: Path, target_rows: int = 3000) -> Dict[str, Any]:
    """本地零额外依赖模式：生成 >= 2,500 行（默认 3,000 行）JSONL + CSV + Dataset Card。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = build_dataset_rows(target_rows)
    jsonl_name = f"thermal_physics_dataset_{len(rows)}.jsonl"
    csv_name = f"thermal_physics_dataset_{len(rows)}.csv"
    jsonl_path = out_dir / jsonl_name
    csv_path = out_dir / csv_name

    with jsonl_path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    write_dataset_card_and_datapackage(out_dir, len(rows), csv_name, jsonl_name)
    return {
        "mode": "local",
        "rows_written": len(rows),
        "jsonl": str(jsonl_path),
        "csv": str(csv_path),
        "readme": str(out_dir / "README.md"),
        "datapackage": str(out_dir / "datapackage.json"),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="MAZELU Heat Exchange Track B Thermal Physics Dataset Generator")
    ap.add_argument("--mode", choices=["local", "colab"], default="local")
    ap.add_argument("--rows", type=int, default=3000, help="Target rows (>=2500 in local mode, 100000 in colab)")
    ap.add_argument(
        "--out-dir",
        default=str(Path(__file__).resolve().parent / "local_outputs" / "dataset"),
    )
    args = ap.parse_args()
    out_dir = Path(args.out_dir)

    if args.mode == "colab":
        res = run_colab_coolprop(out_dir, rows=max(args.rows, 100000))
    else:
        res = run_local(out_dir, target_rows=max(args.rows, 2500))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
