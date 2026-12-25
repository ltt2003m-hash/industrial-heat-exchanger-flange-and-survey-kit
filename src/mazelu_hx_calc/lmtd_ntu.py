# -*- coding: utf-8 -*-
"""
热工与气动耦合计算模块：
1. 逆流对数平均温差 LMTD（含热力学第二定律边界不变量断言）；
2. 干球显热负荷与湿空气焓差结露除湿全热负荷（Buck 1981 饱和水汽压 + ASHRAE / GB/T 14294 析湿凝结水量校核）；
3. 错列高翅片管束气侧传热、压降与车间 6 种翅片结合接触热阻耦合求解器
   （Briggs & Young 1963 气侧传热关联式 + Robinson & Briggs 1966 气侧压降关联式 + Schmidt 等效环形翅片效率 + 基管导热与胀接/绕片超温接触热阻退化模型）。
声明：用于工程选型初筛、方案验伪与防 AI 幻觉校核，正式施工制造前按 GB/T 151 与 2D 确认图复核。
"""

from __future__ import annotations

import math
from typing import Any


def _require_finite(val: float, name: str) -> float:
    if isinstance(val, bool) or val is None:
        raise ValueError(f"{name} must be a finite real number.")
    f = float(val)
    if not math.isfinite(f):
        raise ValueError(f"{name} must be finite (got {val!r}).")
    return f


def lmtd_counterflow(t_hot_in: float, t_hot_out: float, t_cold_in: float, t_cold_out: float) -> float:
    """计算逆流换热器对数平均温差 LMTD (°C)，内置严格热力学第二定律与上下界不变量断言。"""
    thi = _require_finite(t_hot_in, "t_hot_in")
    tho = _require_finite(t_hot_out, "t_hot_out")
    tci = _require_finite(t_cold_in, "t_cold_in")
    tco = _require_finite(t_cold_out, "t_cold_out")

    dt1 = thi - tco
    dt2 = tho - tci
    if dt1 <= 0.0 or dt2 <= 0.0:
        raise ValueError("温度交叉非法：逆流换热两端温差 dt1 与 dt2 均必须 > 0。")
    if abs(dt1 - dt2) < 1e-9:
        lmtd = float(dt1)
    else:
        lmtd = (dt1 - dt2) / math.log(dt1 / dt2)

    lo, hi = min(dt1, dt2), max(dt1, dt2)
    if not (lo - 1e-7 <= lmtd <= hi + 1e-7):
        raise AssertionError(f"LMTD invariant violated: {lmtd} outside [{lo}, {hi}]")
    return lmtd


def _buck_sat_vapor_pressure_kpa(temp_c: float) -> float:
    """Buck (1981, J. Appl. Meteorol. 20:1527-1532) 水面饱和水蒸气分压公式 (kPa)。"""
    t = _require_finite(temp_c, "temp_c")
    return 0.61121 * math.exp((18.678 - t / 234.5) * (t / (257.14 + t)))


def _dew_point_from_pw_kpa(pw_kpa: float) -> float:
    """由水汽分压 P_w (kPa) 反解露点温度 (°C)。"""
    if pw_kpa <= 1e-9:
        return -60.0
    ln_r = math.log(pw_kpa / 0.61121)
    return (243.04 * ln_r) / (17.625 - ln_r)


def air_side_duty_kw(
    airflow_m3_h: float,
    t_air_in_c: float,
    t_air_out_c: float,
    air_density_kg_m3: float = 1.2,
    cp_kj_kg_k: float = 1.005,
    rh_in_pct: float | None = None,
) -> dict[str, Any]:
    """
    计算干空气侧显热负荷 Q (kW)。若传入空气相对湿度 rh_in_pct 且处于降温结露区，自动附加潜热预警。
    公式：Q = (V / 3600) * rho * cp * |T_out - T_in|
    """
    v_m3h = _require_finite(airflow_m3_h, "airflow_m3_h")
    tin = _require_finite(t_air_in_c, "t_air_in_c")
    tout = _require_finite(t_air_out_c, "t_air_out_c")
    rho = _require_finite(air_density_kg_m3, "air_density_kg_m3")
    cp = _require_finite(cp_kj_kg_k, "cp_kj_kg_k")
    if v_m3h <= 0 or rho <= 0 or cp <= 0:
        raise ValueError("风量、密度与比热容均必须大于 0。")
    mass_flow_kg_s = (v_m3h / 3600.0) * rho
    delta_t = abs(tout - tin)
    duty_kw = mass_flow_kg_s * cp * delta_t
    out: dict[str, Any] = {
        "mass_flow_kg_s": round(mass_flow_kg_s, 4),
        "delta_t_k": round(delta_t, 2),
        "duty_kw": round(duty_kw, 3),
        "note": "Preliminary sensible-heat estimate only; final sizing requires engineer verification per GB/T 151 practice.",
    }
    if rh_in_pct is not None and tout < tin:
        wet = psychrometric_wet_cooling_duty_kw(v_m3h, tin, rh_in_pct, tout)
        out["condensing_dehumidification_detected"] = wet["is_condensing"]
        if wet["is_condensing"]:
            out["wet_total_duty_kw"] = wet["total_wet_duty_kw"]
            out["condensate_kg_h"] = wet["condensate_kg_h"]
            out["note"] = (
                "ALERT: Leaving air is below inlet dew point; dry-bulb sensible formula underestimates total cooling load. "
                "Use wet_total_duty_kw per GB/T 14294 / ASHRAE psychrometric enthalpy balance."
            )
    return out


def psychrometric_wet_cooling_duty_kw(
    airflow_m3_h: float,
    t_air_in_c: float,
    rh_in_pct: float,
    t_air_out_c: float,
    rh_out_pct: float = 95.0,
    pressure_kpa: float = 101.325,
    finned_height_mm: float | None = None,
    finned_length_mm: float | None = None,
) -> dict[str, Any]:
    """
    基于湿空气热力学（Buck 1981 + ASHRAE Fundamentals + GB/T 14294 表冷器标准）
    精确计算降温除湿表冷器的显热、潜热、全热负荷、析湿系数、显热比 SHR 与冷凝水排放量 (kg/h)。
    """
    v_m3h = _require_finite(airflow_m3_h, "airflow_m3_h")
    tin = _require_finite(t_air_in_c, "t_air_in_c")
    tout = _require_finite(t_air_out_c, "t_air_out_c")
    rh_in = _require_finite(rh_in_pct, "rh_in_pct")
    rh_out = _require_finite(rh_out_pct, "rh_out_pct")
    p_kpa = _require_finite(pressure_kpa, "pressure_kpa")

    if v_m3h <= 0 or p_kpa <= 20.0:
        raise ValueError("airflow_m3_h and pressure_kpa must be positive.")
    if not (0.0 < rh_in <= 100.0) or not (0.0 < rh_out <= 100.0):
        raise ValueError("Relative humidity must be within (0, 100].")
    if tout >= tin:
        raise ValueError("Wet cooling coil requires t_air_out_c < t_air_in_c.")

    pws_in = _buck_sat_vapor_pressure_kpa(tin)
    pw_in = (rh_in / 100.0) * pws_in
    if pw_in >= p_kpa * 0.95:
        raise ValueError("Invalid psychrometric state: vapor partial pressure approaches total pressure.")
    w_in = 0.621945 * pw_in / (p_kpa - pw_in)
    t_dp_in = _dew_point_from_pw_kpa(pw_in)

    is_condensing = tout < t_dp_in
    if is_condensing:
        pws_out = _buck_sat_vapor_pressure_kpa(tout)
        pw_out = min(pw_in, (rh_out / 100.0) * pws_out)
        w_out = min(w_in, 0.621945 * pw_out / (p_kpa - pw_out))
    else:
        w_out = w_in

    v_spec_in = 0.287042 * (tin + 273.15) * (1.0 + 1.607858 * w_in) / p_kpa
    m_da_kg_s = (v_m3h / 3600.0) / v_spec_in

    h_in = 1.006 * tin + w_in * (2501.0 + 1.86 * tin)
    h_out = 1.006 * tout + w_out * (2501.0 + 1.86 * tout)
    h_out_sensible_only = 1.006 * tout + w_in * (2501.0 + 1.86 * tout)

    q_total_kw = max(0.0, m_da_kg_s * (h_in - h_out))
    q_sensible_kw = max(0.0, m_da_kg_s * (h_in - h_out_sensible_only))
    q_latent_kw = max(0.0, q_total_kw - q_sensible_kw)
    shr = q_sensible_kw / q_total_kw if q_total_kw > 0 else 1.0
    xi_dehum_factor = q_total_kw / q_sensible_kw if q_sensible_kw > 0 else 1.0
    condensate_kg_h = max(0.0, m_da_kg_s * (w_in - w_out) * 3600.0)

    carryover_alert = None
    if finned_height_mm and finned_length_mm and finned_height_mm > 0 and finned_length_mm > 0:
        face_vel = (v_m3h / 3600.0) / ((finned_height_mm / 1000.0) * (finned_length_mm / 1000.0))
        if is_condensing and face_vel > 2.6:
            carryover_alert = (
                f"Condensate blow-off risk: face velocity {face_vel:.2f} m/s exceeds 2.6 m/s wet-coil threshold; "
                "enlarge face area or specify a downstream droplet eliminator."
            )

    return {
        "dry_air_mass_flow_kg_s": round(m_da_kg_s, 4),
        "inlet_dew_point_c": round(t_dp_in, 2),
        "is_condensing": is_condensing,
        "humidity_ratio_in_g_kg": round(w_in * 1000.0, 2),
        "humidity_ratio_out_g_kg": round(w_out * 1000.0, 2),
        "enthalpy_in_kj_kg": round(h_in, 2),
        "enthalpy_out_kj_kg": round(h_out, 2),
        "sensible_duty_kw": round(q_sensible_kw, 3),
        "latent_duty_kw": round(q_latent_kw, 3),
        "total_wet_duty_kw": round(q_total_kw, 3),
        "sensible_heat_ratio_shr": round(shr, 3),
        "dehumidification_multiplier_xi": round(xi_dehum_factor, 3),
        "condensate_kg_h": round(condensate_kg_h, 2),
        "carryover_alert": carryover_alert,
    }


def face_velocity_m_s(airflow_m3_h: float, finned_height_mm: float, finned_length_mm: float) -> dict[str, float | str]:
    """根据迎风面有效翅片区尺寸 (FH × FL, mm) 计算迎风面风速 (m/s)。"""
    v_m3h = _require_finite(airflow_m3_h, "airflow_m3_h")
    fh = _require_finite(finned_height_mm, "finned_height_mm")
    fl = _require_finite(finned_length_mm, "finned_length_mm")
    if v_m3h <= 0 or fh <= 0 or fl <= 0:
        raise ValueError("风量与迎风面尺寸必须大于 0。")
    area_m2 = (fh / 1000.0) * (fl / 1000.0)
    vel = (v_m3h / 3600.0) / area_m2
    status = "typical_industrial_range (2.0-5.5 m/s)" if 2.0 <= vel <= 5.5 else "check_pressure_drop_and_carryover"
    return {
        "face_area_m2": round(area_m2, 4),
        "face_velocity_m_s": round(vel, 3),
        "assessment": status,
    }


_THERMAL_CONDUCTIVITY_W_MK: dict[str, float] = {
    "copper": 390.0,
    "ss304": 16.2,
    "304": 16.2,
    "ss316l": 16.3,
    "316l": 16.3,
    "carbon_steel_20": 50.0,
    "20#": 50.0,
    "20_carbon_steel": 50.0,
    "nd_steel_09crcusb": 46.0,
    "09crcusb": 46.0,
    "09crcusb_nd": 46.0,
    "aluminum_fin": 205.0,
    "aluminum": 205.0,
}

# 车间 6 种翅片结合工艺的基线接触热阻 R_c (m^2*K/W，以基管外表面为基准) 与热膨胀松弛临界温度 (°C)
_FIN_BOND_CONTACT_MODEL: dict[str, tuple[float, float]] = {
    "hf_welded": (0.0, 450.0),
    "brazed": (0.0, 400.0),
    "bimetallic_extruded": (2.0e-5, 280.0),
    "g_embedded": (3.5e-5, 350.0),
    "plate_collar": (5.5e-5, 160.0),
    "tension_wound": (9.0e-5, 120.0),
}


def finned_bank_thermohydraulic_audit(
    *,
    finned_length_mm: float,
    finned_height_mm: float,
    rows: int,
    tube_pitch_mm: float,
    row_pitch_mm: float | None = None,
    tube_od_mm: float,
    tube_wall_mm: float,
    tube_material: str,
    fin_od_mm: float,
    fin_pitch_mm: float,
    fin_thickness_mm: float,
    fin_material: str,
    fin_bond_method: str = "bimetallic_extruded",
    airflow_m3_h: float = 15000.0,
    air_mean_temp_c: float = 45.0,
    operating_tube_temp_c: float = 120.0,
    inside_htc_w_m2k: float = 4500.0,
    fouling_air_m2k_w: float = 1.8e-4,
    fouling_tube_m2k_w: float = 0.9e-4,
) -> dict[str, Any]:
    """
    基于公开权威文献与车间制造工艺边界的翅片管束气动-传热耦合核验：
    - 气侧对流换热系数 h_a: Briggs & Young (1963), Chem. Eng. Prog. Symp. Ser. 59(41):1-10
    - 气侧风阻压降 dP_air: Robinson & Briggs (1966), Chem. Eng. Prog. Symp. Ser. 62(64):127-135
    - 翅片效率 eta_f: Schmidt (1949) / Gardner Bessel 等效环形翅片解析解
    - 车间翅片根部接触热阻 R_c: 区分高频焊/钎焊/整体轧制/镶嵌/套片胀管/张力绕片及超温差膨胀松弛退化
    """
    t_key = tube_material.strip().lower()
    f_key = fin_material.strip().lower()
    if t_key not in _THERMAL_CONDUCTIVITY_W_MK or f_key not in _THERMAL_CONDUCTIVITY_W_MK:
        raise ValueError(f"Unsupported material key ({tube_material!r}, {fin_material!r}).")
    bond_key = fin_bond_method.strip().lower()
    if bond_key not in _FIN_BOND_CONTACT_MODEL:
        raise ValueError(f"Unsupported fin_bond_method {fin_bond_method!r}. Allowed: {sorted(_FIN_BOND_CONTACT_MODEL)}")

    if finned_length_mm <= 0 or finned_height_mm <= 0 or rows < 1 or tube_pitch_mm <= tube_od_mm:
        raise ValueError("Invalid coil envelope or tube_pitch_mm <= tube_od_mm.")
    if tube_wall_mm <= 0 or tube_od_mm <= 2.0 * tube_wall_mm:
        raise ValueError("tube_od_mm must exceed 2 * tube_wall_mm.")
    if fin_od_mm <= tube_od_mm or fin_pitch_mm <= fin_thickness_mm or fin_thickness_mm <= 0:
        raise ValueError("Invalid fin geometry.")

    l_m = finned_length_mm / 1000.0
    h_m = finned_height_mm / 1000.0
    pt_m = tube_pitch_mm / 1000.0
    pl_m = (row_pitch_mm / 1000.0) if (row_pitch_mm and row_pitch_mm > 0) else (pt_m * 0.8660254)
    do_m = tube_od_mm / 1000.0
    di_m = (tube_od_mm - 2.0 * tube_wall_mm) / 1000.0
    df_m = fin_od_mm / 1000.0
    pf_m = fin_pitch_mm / 1000.0
    tf_m = fin_thickness_mm / 1000.0
    hf_m = (df_m - do_m) / 2.0
    sf_m = pf_m - tf_m

    tubes_per_row = max(1, int(math.floor((float(finned_height_mm) + 1e-6) / float(tube_pitch_mm))))
    total_tubes = tubes_per_row * int(rows)

    fins_per_m = 1.0 / pf_m
    fin_ring_area = math.pi * (df_m * df_m - do_m * do_m) / 4.0
    fin_area_per_m = fins_per_m * (2.0 * fin_ring_area + math.pi * df_m * tf_m)
    bare_exposed_per_m = max(0.0, 1.0 - fins_per_m * tf_m) * (math.pi * do_m)
    total_per_m = bare_exposed_per_m + fin_area_per_m
    ext_area_m2 = total_tubes * l_m * total_per_m
    tube_outer_area_m2 = total_tubes * l_m * (math.pi * do_m)
    finning_ratio = total_per_m / (math.pi * do_m)

    t_k = air_mean_temp_c + 273.15
    rho_air = 101325.0 / (287.058 * t_k)
    mu_air = 1.716e-5 * ((t_k / 273.15) ** 1.5) * (273.15 + 110.4) / (t_k + 110.4)
    k_air = 0.0241 * ((t_k / 273.15) ** 0.82)
    pr_air = 0.71

    face_area_m2 = l_m * h_m
    u_face = (airflow_m3_h / 3600.0) / face_area_m2
    eff_fin_span_m = max(0.0, min(df_m, pt_m) - do_m)
    sigma = max(0.12, 1.0 - (do_m / pt_m) - (eff_fin_span_m / pt_m) * (tf_m / pf_m))
    u_max = u_face / sigma
    re_d = max(100.0, rho_air * u_max * do_m / mu_air)

    nu_a = (
        0.134
        * (re_d ** 0.681)
        * (pr_air ** (1.0 / 3.0))
        * ((sf_m / hf_m) ** 0.200)
        * ((sf_m / tf_m) ** 0.1134)
    )
    h_air = nu_a * k_air / do_m

    k_fin = _THERMAL_CONDUCTIVITY_W_MK[f_key]
    m_fin = math.sqrt(max(1e-9, (2.0 * h_air) / (k_fin * tf_m)))
    ro_m = do_m / 2.0
    rf_m = df_m / 2.0
    phi = (rf_m / ro_m - 1.0) * (1.0 + 0.35 * math.log(rf_m / ro_m))
    m_ro_phi = m_fin * ro_m * phi
    eta_fin = math.tanh(m_ro_phi) / m_ro_phi if m_ro_phi > 1e-6 else 1.0
    fin_area_fraction = fin_area_per_m / total_per_m
    eta_overall = 1.0 - fin_area_fraction * (1.0 - eta_fin)

    rc_base, t_limit = _FIN_BOND_CONTACT_MODEL[bond_key]
    rc_effective = rc_base
    bond_warning = None
    if operating_tube_temp_c > t_limit and rc_base > 0:
        over_k = operating_tube_temp_c - t_limit
        rc_effective = rc_base * (1.0 + 0.045 * over_k)
        bond_warning = (
            f"Operating tube temp ({operating_tube_temp_c:.0f} C) exceeds {bond_key} mechanical interference limit "
            f"({t_limit:.0f} C); differential thermal expansion increases fin-root contact resistance."
        )

    k_tube = _THERMAL_CONDUCTIVITY_W_MK[t_key]
    r_wall = (do_m * math.log(do_m / di_m)) / (2.0 * k_tube)
    r_inside = (do_m / di_m) * (fouling_tube_m2k_w + 1.0 / max(50.0, inside_htc_w_m2k))
    inv_uo = (1.0 / (eta_overall * h_air)) + fouling_air_m2k_w + finning_ratio * (rc_effective + r_wall + r_inside)
    u_overall = 1.0 / inv_uo
    ua_kw_k = (u_overall * ext_area_m2) / 1000.0

    p_diag_m = math.hypot(pt_m / 2.0, pl_m)
    two_f_rb = 18.93 * (re_d ** -0.316) * ((pt_m / do_m) ** -0.927) * ((pt_m / p_diag_m) ** 0.515)
    dp_air_pa = rows * two_f_rb * rho_air * (u_max ** 2)

    return {
        "tubes_per_row": tubes_per_row,
        "total_tubes": total_tubes,
        "external_area_m2": round(ext_area_m2, 2),
        "tube_outer_area_m2": round(tube_outer_area_m2, 2),
        "finning_ratio": round(finning_ratio, 2),
        "face_velocity_m_s": round(u_face, 3),
        "min_free_flow_ratio_sigma": round(sigma, 4),
        "vmax_m_s": round(u_max, 3),
        "reynolds_red": round(re_d, 1),
        "air_htc_briggs_young_w_m2k": round(h_air, 2),
        "fin_efficiency_pct": round(eta_fin * 100.0, 2),
        "overall_surface_effectiveness_pct": round(eta_overall * 100.0, 2),
        "contact_resistance_m2k_w": round(rc_effective, 6),
        "overall_u_ext_w_m2k": round(u_overall, 2),
        "thermal_conductance_ua_kw_k": round(ua_kw_k, 3),
        "air_pressure_drop_robinson_briggs_pa": round(dp_air_pa, 1),
        "bond_warning": bond_warning,
        "correlations": [
            "Briggs & Young (1963) Chem. Eng. Prog. Symp. Ser. 59(41):1-10",
            "Robinson & Briggs (1966) Chem. Eng. Prog. Symp. Ser. 62(64):127-135",
            "Schmidt (1949) circular/plate equivalent fin efficiency",
        ],
    }
