# -*- coding: utf-8 -*-
"""
初步热工计算模块（逆流对数平均温差 LMTD、空气侧热负荷与迎风面风速）。
声明：仅作初步工程量级参考，不作为采购比价或制造依据；正式传热系数、压降与结构须由工程师按 GB/T 151 思路复核。
"""

from __future__ import annotations

import math


def lmtd_counterflow(t_hot_in: float, t_hot_out: float, t_cold_in: float, t_cold_out: float) -> float:
    """计算逆流换热器对数平均温差 LMTD (°C)。"""
    dt1 = t_hot_in - t_cold_out
    dt2 = t_hot_out - t_cold_in
    if dt1 <= 0 or dt2 <= 0:
        raise ValueError("温度交叉非法：逆流换热两端温差 dt1 与 dt2 均必须 > 0。")
    if abs(dt1 - dt2) < 1e-9:
        return float(dt1)
    return (dt1 - dt2) / math.log(dt1 / dt2)


def air_side_duty_kw(
    airflow_m3_h: float,
    t_air_in_c: float,
    t_air_out_c: float,
    air_density_kg_m3: float = 1.2,
    cp_kj_kg_k: float = 1.005,
) -> dict[str, float | str]:
    """
    计算干空气侧显热负荷 Q (kW)。
    公式：Q = (V / 3600) * rho * cp * |T_out - T_in|
    """
    if airflow_m3_h <= 0 or air_density_kg_m3 <= 0 or cp_kj_kg_k <= 0:
        raise ValueError("风量、密度与比热容均必须大于 0。")
    mass_flow_kg_s = (airflow_m3_h / 3600.0) * air_density_kg_m3
    delta_t = abs(t_air_out_c - t_air_in_c)
    duty_kw = mass_flow_kg_s * cp_kj_kg_k * delta_t
    return {
        "mass_flow_kg_s": round(mass_flow_kg_s, 4),
        "delta_t_k": round(delta_t, 2),
        "duty_kw": round(duty_kw, 3),
        "note": "Preliminary sensible-heat estimate only; final sizing requires engineer verification per GB/T 151 practice.",
    }


def face_velocity_m_s(airflow_m3_h: float, finned_height_mm: float, finned_length_mm: float) -> dict[str, float | str]:
    """根据迎风面有效翅片区尺寸 (FH × FL, mm) 计算迎风面风速 (m/s)。"""
    if airflow_m3_h <= 0 or finned_height_mm <= 0 or finned_length_mm <= 0:
        raise ValueError("风量与迎风面尺寸必须大于 0。")
    area_m2 = (finned_height_mm / 1000.0) * (finned_length_mm / 1000.0)
    vel = (airflow_m3_h / 3600.0) / area_m2
    status = "typical_industrial_range (2.0-5.5 m/s)" if 2.0 <= vel <= 5.5 else "check_pressure_drop_and_carryover"
    return {
        "face_area_m2": round(area_m2, 4),
        "face_velocity_m_s": round(vel, 3),
        "assessment": status,
    }
