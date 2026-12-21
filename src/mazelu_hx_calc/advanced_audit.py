# -*- coding: utf-8 -*-
"""
DN25-DN300 五国工业法兰全口径反查、Verhoff-Banchero 烟气硫酸露点核算、
以及非标翅片管束纯物理面积与理论金属净重验伪模块。
严禁编造任何价格或估价公式；严格遵守 SSOT 白名单材质与非特设边界。
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "global_flange_dimensions_dn25_dn300_5std.json"

MATERIAL_DENSITY_KG_M3: dict[str, float] = {
    "copper": 8960.0,
    "ss304": 7930.0,
    "ss316l": 7980.0,
    "carbon_steel_20": 7850.0,
    "nd_steel_09crcusb": 7850.0,
    "aluminum_fin": 2700.0,
}


def load_dn25_dn300_flanges() -> list[dict[str, Any]]:
    """加载 60 组 DN25-DN300 五国法兰精校数据。"""
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def match_global_flange_dn25_dn300(
    od_mm: float,
    pcd_mm: float,
    bolt_count: int,
    bolt_hole_mm: float | None = None,
    dn_filter: str | None = None,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """根据卡尺实测 OD/PCD/螺栓孔数/孔径，在 DN25-DN300 五国标准中按偏差由小到大反查。"""
    rows = load_dn25_dn300_flanges()
    if dn_filter:
        norm = dn_filter.strip().upper()
        rows = [r for r in rows if r["dn"].upper() == norm]
    scored: list[tuple[float, dict[str, Any]]] = []
    for r in rows:
        d_od = abs(r["od_mm"] - od_mm)
        d_pcd = abs(r["pcd_mm"] - pcd_mm)
        d_n = abs(r["bolt_count"] - bolt_count) * 25.0
        d_h = abs(r["bolt_hole_mm"] - bolt_hole_mm) * 3.0 if bolt_hole_mm is not None else 0.0
        score = d_od + 2.5 * d_pcd + d_n + d_h
        item = dict(r)
        item["delta_od_mm"] = round(d_od, 2)
        item["delta_pcd_mm"] = round(d_pcd, 2)
        item["match_score"] = round(score, 2)
        scored.append((score, item))
    scored.sort(key=lambda x: x[0])
    return [x[1] for x in scored[:top_k]]


def calculate_verhoff_banchero_acid_dew_point(
    h2o_vol_pct: float,
    so3_ppm: float,
    total_pressure_atm: float = 1.0,
) -> dict[str, Any]:
    """基于 Verhoff & Banchero (1974) 工业方程计算烟气硫酸露点温度（°C）。"""
    if h2o_vol_pct <= 0 or so3_ppm <= 0 or total_pressure_atm <= 0:
        raise ValueError("h2o_vol_pct, so3_ppm, and total_pressure_atm must be positive")
    p_h2o_mmhg = (h2o_vol_pct / 100.0) * total_pressure_atm * 760.0
    p_so3_mmhg = (so3_ppm / 1e6) * total_pressure_atm * 760.0
    ln_h = math.log(p_h2o_mmhg)
    ln_s = math.log(p_so3_mmhg)
    inv_t = 2.276 - 0.02943 * ln_h - 0.0858 * ln_s + 0.0062 * ln_h * ln_s
    t_kelvin = 1000.0 / inv_t
    t_celsius = t_kelvin - 273.15
    return {
        "acid_dew_point_c": round(t_celsius, 2),
        "acid_dew_point_k": round(t_kelvin, 2),
        "p_h2o_mmhg": round(p_h2o_mmhg, 4),
        "p_so3_mmhg": round(p_so3_mmhg, 6),
        "scope_note": "Atmospheric (<0.1 MPa) flue-gas air preheater screening only; excludes statutory TSG 11-2020 pressure-retaining boiler components.",
    }


def audit_finned_coil_core_mass(
    finned_length_mm: float,
    finned_height_mm: float,
    rows: int,
    tube_pitch_mm: float,
    tube_od_mm: float,
    tube_wall_mm: float,
    tube_material: str,
    fin_od_mm: float,
    fin_pitch_mm: float,
    fin_thickness_mm: float,
    fin_material: str,
) -> dict[str, float]:
    """纯物理计算非标翅片管芯体总换热面积（m²）与理论金属净重（kg，不含框架/集箱），用于比价验伪防减配。"""
    if tube_material not in MATERIAL_DENSITY_KG_M3 or fin_material not in MATERIAL_DENSITY_KG_M3:
        raise ValueError(f"Unsupported material; allowed: {sorted(MATERIAL_DENSITY_KG_M3)}")
    length_m = finned_length_mm / 1000.0
    height_m = finned_height_mm / 1000.0
    pt_m = tube_pitch_mm / 1000.0
    od_m = tube_od_mm / 1000.0
    wt_m = tube_wall_mm / 1000.0
    fod_m = fin_od_mm / 1000.0
    fp_m = fin_pitch_mm / 1000.0
    ft_m = fin_thickness_mm / 1000.0
    id_m = od_m - 2.0 * wt_m
    if id_m <= 0 or fod_m <= od_m or fp_m <= ft_m:
        raise ValueError("Invalid tube or fin geometry")

    tubes_per_row = max(1, int(height_m // pt_m))
    total_tubes = tubes_per_row * rows
    tube_area_per_m = math.pi * od_m
    tube_vol_per_m = math.pi * (od_m**2 - id_m**2) / 4.0
    fins_per_m = 1.0 / fp_m
    fin_ring_area = math.pi * (fod_m**2 - od_m**2) / 4.0
    fin_surf_per_m = fins_per_m * (2.0 * fin_ring_area + math.pi * fod_m * ft_m)
    bare_exposed_per_m = max(0.0, 1.0 - fins_per_m * ft_m) * tube_area_per_m

    ext_area_m2 = total_tubes * length_m * (bare_exposed_per_m + fin_surf_per_m)
    tube_mass_kg = total_tubes * length_m * tube_vol_per_m * MATERIAL_DENSITY_KG_M3[tube_material]
    fin_mass_kg = total_tubes * length_m * fins_per_m * fin_ring_area * ft_m * MATERIAL_DENSITY_KG_M3[fin_material]
    return {
        "total_tubes": float(total_tubes),
        "external_area_m2": round(ext_area_m2, 2),
        "finning_ratio": round((bare_exposed_per_m + fin_surf_per_m) / tube_area_per_m, 2),
        "base_tube_mass_kg": round(tube_mass_kg, 2),
        "fin_mass_kg": round(fin_mass_kg, 2),
        "total_core_metal_mass_kg": round(tube_mass_kg + fin_mass_kg, 2),
    }
