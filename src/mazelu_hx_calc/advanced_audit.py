# -*- coding: utf-8 -*-
"""
DN25-DN300 五国工业法兰全口径反查（支持管道遮挡相邻两孔弦长反推 PCD）、
多文献交叉核验烟气硫酸露点（Verhoff-Banchero 1974 + Okkes 1987 + ZareNezhad 2009 + 纯水露点物理下界断言）、
以及非标翅片管束毫米级无浮点截断理论裸芯净重 + 车间弯头翻边与集箱框架整机参考重验伪模块。
严禁编造任何价格或估价公式；严格遵守 SSOT 白名单材质与非特设边界。
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .lmtd_ntu import _dew_point_from_pw_kpa, _require_finite

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "global_flange_dimensions_dn25_dn300_5std.json"


def _require_int(val: int, name: str, minimum: int = 1) -> int:
    if isinstance(val, bool) or val is None:
        raise ValueError(f"{name} must be an integer >= {minimum}.")
    f = float(val)
    if not math.isfinite(f) or not f.is_integer():
        raise ValueError(f"{name} must be a finite integer >= {minimum} (got {val!r}).")
    iv = int(f)
    if iv < minimum:
        raise ValueError(f"{name} must be >= {minimum} (got {iv}).")
    return iv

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
    payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    if isinstance(payload, dict) and "records" in payload:
        return list(payload["records"])
    return list(payload)


def chord_to_pcd_mm(adjacent_hole_mm: float, bolt_count: int) -> float:
    """现场管道遮挡卡尺无法量对角孔时，由相邻两螺栓孔中心弦长 L (mm) 与总孔数 N 精确反推节圆直径 PCD (mm)。"""
    adj = _require_finite(adjacent_hole_mm, "adjacent_hole_mm")
    n_bolts = _require_int(bolt_count, "bolt_count", minimum=3)
    if adj <= 0:
        raise ValueError("adjacent_hole_mm must be > 0 and bolt_count >= 3.")
    return adj / math.sin(math.pi / n_bolts)


def match_global_flange_dn25_dn300(
    od_mm: float,
    pcd_mm: float | None = None,
    bolt_count: int = 8,
    bolt_hole_mm: float | None = None,
    dn_filter: str | None = None,
    top_k: int = 5,
    adjacent_hole_mm: float | None = None,
) -> list[dict[str, Any]]:
    """根据卡尺实测 OD / PCD（或相邻两孔中心距 adjacent_hole_mm）/ 螺栓孔数 / 孔径，在 DN25-DN300 五国标准中反查。"""
    od = _require_finite(od_mm, "od_mm")
    n_bolts = _require_int(bolt_count, "bolt_count", minimum=3)
    k_top = _require_int(top_k, "top_k", minimum=1)
    if od <= 0:
        raise ValueError("od_mm must be > 0 and bolt_count >= 3.")
    resolved_pcd = _require_finite(pcd_mm, "pcd_mm") if pcd_mm is not None else None
    if (resolved_pcd is None or resolved_pcd <= 0) and adjacent_hole_mm is not None:
        resolved_pcd = chord_to_pcd_mm(_require_finite(adjacent_hole_mm, "adjacent_hole_mm"), n_bolts)
    if resolved_pcd is None or resolved_pcd <= 0:
        raise ValueError("Either pcd_mm or adjacent_hole_mm must be provided and > 0.")
    hole = _require_finite(bolt_hole_mm, "bolt_hole_mm") if bolt_hole_mm is not None else None
    if hole is not None and (hole <= 0 or resolved_pcd + hole >= od):
        raise ValueError(
            f"Invalid flange geometry: PCD ({resolved_pcd:.2f} mm) + hole ({hole:.2f} mm) must be < OD ({od:.2f} mm)."
        )

    rows = load_dn25_dn300_flanges()
    if dn_filter:
        norm = dn_filter.strip().upper()
        rows = [r for r in rows if r["dn"].upper() == norm]
    scored: list[tuple[float, dict[str, Any]]] = []
    for r in rows:
        d_od = abs(r["od_mm"] - od)
        d_pcd = abs(r["pcd_mm"] - resolved_pcd)
        d_n = abs(r["bolt_count"] - n_bolts) * 25.0
        d_h = abs(r["bolt_hole_mm"] - hole) * 3.0 if hole is not None else 0.0
        score = d_od + 2.5 * d_pcd + d_n + d_h
        item = dict(r)
        item["resolved_pcd_mm"] = round(resolved_pcd, 2)
        item["delta_od_mm"] = round(d_od, 2)
        item["delta_pcd_mm"] = round(d_pcd, 2)
        item["match_score"] = round(score, 2)
        scored.append((score, item))
    scored.sort(key=lambda x: x[0])
    return [x[1] for x in scored[:k_top]]


def calculate_verhoff_banchero_acid_dew_point(
    h2o_vol_pct: float,
    so3_ppm: float,
    total_pressure_atm: float = 1.0,
) -> dict[str, Any]:
    """
    计算含硫烟气硫酸露点温度（°C），同时给出三大权威化工热力学关联式交叉核验与纯水露点物理下界断言：
    1. Verhoff & Banchero (1974), Chem. Eng. Prog. 70(8):71-72（工业保守上限基线）
    2. Okkes (1987), Hydrocarbon Processing 66(7):53-55
    3. ZareNezhad (2009), Applied Thermal Engineering 29(4):791-794（现代实验气液平衡校准关联式）
    """
    h2o = _require_finite(h2o_vol_pct, "h2o_vol_pct")
    so3 = _require_finite(so3_ppm, "so3_ppm")
    p_atm = _require_finite(total_pressure_atm, "total_pressure_atm")
    if not (0.0 < h2o < 100.0) or not (0.0 < so3 <= 10000.0) or p_atm <= 0:
        raise ValueError("Require 0 < h2o_vol_pct < 100, 0 < so3_ppm <= 10000, and total_pressure_atm > 0.")

    p_h2o_atm = (h2o / 100.0) * p_atm
    p_so3_atm = (so3 / 1e6) * p_atm
    p_h2o_mmhg = p_h2o_atm * 760.0
    p_so3_mmhg = p_so3_atm * 760.0

    ln_h = math.log(p_h2o_mmhg)
    ln_s = math.log(p_so3_mmhg)
    inv_t = 2.276 - 0.02943 * ln_h - 0.0858 * ln_s + 0.0062 * ln_h * ln_s
    if inv_t <= 0:
        raise ValueError("Partial pressures out of Verhoff-Banchero physical domain.")
    t_kelvin = 1000.0 / inv_t
    t_vb_c = t_kelvin - 273.15

    p_h2o_bar = p_h2o_atm * 1.01325
    p_so3_bar = p_so3_atm * 1.01325
    log10_s_shift = max(1e-6, math.log10(p_so3_bar) + 8.0)
    t_okkes_c = (
        203.25
        + 27.6 * math.log10(p_h2o_bar)
        + 10.83 * math.log10(p_so3_bar)
        + 1.06 * (log10_s_shift ** 2.19)
    )

    t_zn_c = 150.0 + 11.664 * ln_s + 8.1328 * ln_h - 0.383226 * ln_s * ln_h

    p_h2o_kpa = p_h2o_atm * 101.325
    t_water_dp_c = _dew_point_from_pw_kpa(p_h2o_kpa)
    if t_vb_c < t_water_dp_c - 0.5:
        raise ValueError(
            f"Acid dew point ({t_vb_c:.2f} C) fell below pure water dew point ({t_water_dp_c:.2f} C); partial pressures out of Verhoff-Banchero valid domain."
        )
    if t_vb_c < t_water_dp_c:
        t_vb_c = t_water_dp_c
        t_kelvin = t_vb_c + 273.15

    band_lo = round(min(t_vb_c, t_okkes_c, t_zn_c), 2)
    band_hi = round(max(t_vb_c, t_okkes_c, t_zn_c), 2)
    return {
        "acid_dew_point_c": round(t_vb_c, 2),
        "acid_dew_point_k": round(t_kelvin, 2),
        "okkes_1987_c": round(t_okkes_c, 2),
        "zarenezhad_2009_c": round(t_zn_c, 2),
        "water_dew_point_c": round(t_water_dp_c, 2),
        "literature_band_c": [band_lo, band_hi],
        "p_h2o_mmhg": round(p_h2o_mmhg, 4),
        "p_so3_mmhg": round(p_so3_mmhg, 6),
        "scope_note": "Atmospheric (<0.1 MPa) flue-gas air preheater screening only; excludes statutory TSG 11-2020 pressure-retaining boiler components.",
    }


def _workshop_assembly_mass_estimate(
    *,
    finned_length_mm: float,
    finned_height_mm: float,
    rows: int,
    tube_pitch_mm: float,
    total_tubes: int,
    tube_cross_m2: float,
    tube_rho: float,
    fin_mass_kg: float,
    bare_core_mass_kg: float,
) -> dict[str, Any]:
    """根据胡埭车间真实下料工艺核算：管板穿孔余量 + U型弯头 + 翅片翻边余量，以及端板/护板/集箱总管整机参考重区间。"""
    l_m = finned_length_mm / 1000.0
    h_m = finned_height_mm / 1000.0
    pt_m = tube_pitch_mm / 1000.0
    depth_m = max(0.12, rows * pt_m * 0.866 + 0.08)

    stub_and_ubend_len_m = total_tubes * (0.050 + 0.85 * math.pi * (pt_m / 2.0))
    ubend_tube_kg = stub_and_ubend_len_m * tube_cross_m2 * tube_rho
    collar_fin_kg = fin_mass_kg * 0.035
    allowance_kg = ubend_tube_kg + collar_fin_kg

    endplates_area_m2 = 2.0 * (h_m + 0.08) * depth_m
    channels_area_m2 = 2.0 * l_m * (depth_m + 0.06)
    frame_min_kg = (endplates_area_m2 * 0.0020 + channels_area_m2 * 0.0015) * 7850.0
    frame_max_kg = (endplates_area_m2 * 0.0025 + channels_area_m2 * 0.0020) * 7850.0
    header_min_kg = 2.0 * h_m * (4.5 + 0.9 * rows) + 3.8
    header_max_kg = 2.0 * h_m * (6.8 + 1.3 * rows) + 7.5

    est_min = bare_core_mass_kg + allowance_kg + frame_min_kg + header_min_kg
    est_max = bare_core_mass_kg + allowance_kg * 1.15 + frame_max_kg + header_max_kg
    return {
        "collar_and_ubend_allowance_kg": round(allowance_kg, 2),
        "assembled_coil_estimated_kg_range": [round(est_min, 1), round(est_max, 1)],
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
    fin_pitch_mm: float | None = None,
    fin_thickness_mm: float = 0.35,
    fin_material: str = "aluminum_fin",
    *,
    fpi: float | None = None,
) -> dict[str, Any]:
    """纯物理计算非标翅片管芯体总换热面积（m²）、理论裸芯金属净重（kg）及车间整机组装参考重区间，用于比价验伪防减配。"""
    if tube_material not in MATERIAL_DENSITY_KG_M3 or fin_material not in MATERIAL_DENSITY_KG_M3:
        raise ValueError(f"Unsupported material; allowed: {sorted(MATERIAL_DENSITY_KG_M3)}")
    fl_mm = _require_finite(finned_length_mm, "finned_length_mm")
    fh_mm = _require_finite(finned_height_mm, "finned_height_mm")
    n_rows = _require_int(rows, "rows", minimum=1)
    pt_mm = _require_finite(tube_pitch_mm, "tube_pitch_mm")
    tod_mm = _require_finite(tube_od_mm, "tube_od_mm")
    tw_mm = _require_finite(tube_wall_mm, "tube_wall_mm")
    fod_mm = _require_finite(fin_od_mm, "fin_od_mm")
    ft_mm = _require_finite(fin_thickness_mm, "fin_thickness_mm")
    if fin_pitch_mm is None:
        if fpi is None:
            raise ValueError("Provide either fin_pitch_mm > 0 or fpi > 0.")
        fpi_val = _require_finite(fpi, "fpi")
        if fpi_val <= 0:
            raise ValueError("Provide either fin_pitch_mm > 0 or fpi > 0.")
        fp_mm = 25.4 / fpi_val
    else:
        fp_mm = _require_finite(fin_pitch_mm, "fin_pitch_mm")
    if fl_mm <= 0 or fh_mm <= 0 or pt_mm <= 0:
        raise ValueError("Coil dimensions, rows, and tube_pitch_mm must be > 0.")

    length_m = fl_mm / 1000.0
    od_m = tod_mm / 1000.0
    wt_m = tw_mm / 1000.0
    fod_m = fod_mm / 1000.0
    fp_m = fp_mm / 1000.0
    ft_m = ft_mm / 1000.0
    id_m = od_m - 2.0 * wt_m
    if wt_m <= 0 or id_m <= 0 or fod_m <= od_m or fp_m <= ft_m or ft_m <= 0:
        raise ValueError("Invalid tube or fin geometry")

    # 严格在毫米域做带微容差向下取整，彻底消除 1.0 // 0.05 == 19 与 0.3 / 0.05 == 5.999999 -> 5 的 IEEE-754 浮点截断误差
    tubes_per_row = max(1, int(math.floor((fh_mm + 1e-6) / pt_mm)))
    total_tubes = tubes_per_row * n_rows
    tube_area_per_m = math.pi * od_m
    tube_vol_per_m = math.pi * (od_m**2 - id_m**2) / 4.0
    fins_per_m = 1.0 / fp_m
    fin_ring_area = math.pi * (fod_m**2 - od_m**2) / 4.0
    fin_surf_per_m = fins_per_m * (2.0 * fin_ring_area + math.pi * fod_m * ft_m)
    bare_exposed_per_m = max(0.0, 1.0 - fins_per_m * ft_m) * tube_area_per_m

    ext_area_m2 = total_tubes * length_m * (bare_exposed_per_m + fin_surf_per_m)
    tube_rho = MATERIAL_DENSITY_KG_M3[tube_material]
    fin_rho = MATERIAL_DENSITY_KG_M3[fin_material]
    tube_mass_kg = total_tubes * length_m * tube_vol_per_m * tube_rho
    fin_mass_kg = total_tubes * length_m * fins_per_m * fin_ring_area * ft_m * fin_rho
    bare_core_kg = tube_mass_kg + fin_mass_kg

    ws_est = _workshop_assembly_mass_estimate(
        finned_length_mm=fl_mm,
        finned_height_mm=fh_mm,
        rows=n_rows,
        tube_pitch_mm=pt_mm,
        total_tubes=total_tubes,
        tube_cross_m2=tube_vol_per_m,
        tube_rho=tube_rho,
        fin_mass_kg=fin_mass_kg,
        bare_core_mass_kg=bare_core_kg,
    )
    return {
        "tubes_per_row": tubes_per_row,
        "total_tubes": float(total_tubes),
        "equivalent_fpi": round(25.4 / fp_mm, 2),
        "external_area_m2": round(ext_area_m2, 2),
        "finning_ratio": round((bare_exposed_per_m + fin_surf_per_m) / tube_area_per_m, 2),
        "base_tube_mass_kg": round(tube_mass_kg, 2),
        "fin_mass_kg": round(fin_mass_kg, 2),
        "total_core_metal_mass_kg": round(bare_core_kg, 2),
        **ws_est,
    }
