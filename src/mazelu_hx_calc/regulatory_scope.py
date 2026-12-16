# -*- coding: utf-8 -*-
"""
TSG 21—2016 + TSG 11—2020 + EU 2014/68/EU + UK PESR 2016 (Reg. 8 SEP) 四重工程合规边界判定器。
明确拦截承压锅炉省煤器（TSG 11—2020 锅炉受压元件）与超压压力容器，保护非压容定制厂合规承接边界。
"""

from __future__ import annotations

from typing import Any


def check_regulatory_scope(
    equipment_type: str,
    design_pressure_mpa: float,
    inner_diameter_mm: float | None = None,
    volume_m3: float | None = None,
    dn_mm: float | None = None,
    market: str = "CN",
    non_boiling_liquid_only: bool = False,
) -> dict[str, Any]:
    """
    判定目标设备是否落在非特种设备压力容器/非高压认证的合法定制承接边界内。
    equipment_type 支持:
      - air_cooler / finned_air_heater / atmospheric_air_preheater / atmospheric_waste_heat_core
      - non_boiler_kiln_economizer / industrial_kiln_economizer / non_boiler_flue_gas_economizer (工业窑炉/烘干尾气非锅炉常压余热回收)
      - spiral_plate
      - shell_and_tube
      - boiler_economizer (强制拦截，属 TSG 11—2020 锅炉受压元件)
    """
    eq = equipment_type.strip().lower()
    mkt = market.strip().upper()
    non_boiler_econ_types = {
        "non_boiler_kiln_economizer",
        "industrial_kiln_economizer",
        "non_boiler_flue_gas_economizer",
    }

    # 1. 硬拦截：TSG 11—2020 承压锅炉省煤器 / 锅炉本体受压元件（显式声明的非锅炉窑炉常压余热器除外）
    if eq not in non_boiler_econ_types and (
        eq in ("boiler_economizer", "boiler_pressure_part") or "economizer" in eq
    ):
        return {
            "eligible_non_statutory": False,
            "rule_basis": "TSG 11-2020 (Boiler Safety Technical Regulation)",
            "reason": "Pressurized boiler economizers are statutory boiler pressure parts and are NOT exempt under TSG 21-2016.",
            "suggested_alternative": "Evaluate an atmospheric/micro-pressure flue-gas air preheater or non-pressurized hot-water recovery core (< 0.1 MPa) separated from the boiler pressure loop.",
        }

    # 2. 欧美出口市场：核验 PS <= 0.5 bar (0.05 MPa) 豁免 或 DN <= 25 SEP 边界
    if mkt in ("EU", "UK", "EEA"):
        if design_pressure_mpa <= 0.05:
            return {
                "eligible_non_statutory": True,
                "rule_basis": "EU 2014/68/EU Art. 1(1) & UK PESR 2016 (SI 2016/1105): PS <= 0.5 bar exempt",
                "reason": "Operating/design pressure <= 0.5 bar (0.05 MPa) falls outside pressure-equipment directive scope.",
                "marking_rule": "Do NOT affix CE/UKCA pressure marks.",
            }
        if dn_mm is not None and dn_mm <= 25:
            return {
                "eligible_non_statutory": True,
                "rule_basis": "EU 2014/68/EU Art. 4(3) & UK PESR 2016 Reg. 8: Sound Engineering Practice (SEP)",
                "reason": "Small-bore piping/coil (DN <= 25) within SEP threshold; review fluid group and full P*DN before contract.",
                "marking_rule": "SEP equipment MUST NOT bear CE/UKCA pressure marking.",
            }
        return {
            "eligible_non_statutory": False,
            "rule_basis": "EU 2014/68/EU & UK PESR 2016",
            "reason": "Design pressure > 0.5 bar (0.05 MPa) and DN > 25 typically requires Category I-IV conformity assessment.",
            "suggested_alternative": "Restrict export scope to atmospheric hot-air duct coils, air coolers (<= 0.5 bar), or <= DN25 replacement cores.",
        }

    # 3. 中国大陆市场：核验 TSG 21—2016 第 1.5(5) 条豁免与列管四边界
    if eq in non_boiler_econ_types:
        if design_pressure_mpa >= 0.1:
            return {
                "eligible_non_statutory": False,
                "rule_basis": "TSG 21-2016 & TSG 11-2020 boundary",
                "reason": "Non-boiler kiln/dryer economizer core must remain strictly < 0.1 MPa and separated from any statutory boiler pressure part.",
                "suggested_alternative": "Use atmospheric open-loop recovery (< 0.1 MPa) or flue-gas air preheater.",
            }
        return {
            "eligible_non_statutory": True,
            "rule_basis": "TSG 21-2016 Article 1.5(5) (Non-Boiler Industrial Exhaust Scope, < 0.1 MPa)",
            "reason": "Non-boiler industrial kiln/dryer atmospheric waste-heat recovery core (< 0.1 MPa) is outside stationary pressure vessel and TSG 11-2020 boiler licensing scope.",
        }

    if eq in ("air_cooler", "finned_air_heater", "atmospheric_air_preheater", "atmospheric_waste_heat_core", "cooling_pipe_bank"):
        if eq == "atmospheric_waste_heat_core" and design_pressure_mpa >= 0.1:
            return {
                "eligible_non_statutory": False,
                "rule_basis": "TSG 21-2016 & TSG 11-2020 boundary",
                "reason": "Non-pressurized waste-heat hot-water core must remain strictly < 0.1 MPa and non-boiler pressure part.",
                "suggested_alternative": "Use atmospheric open-loop recovery (< 0.1 MPa) or flue-gas air preheater.",
            }
        return {
            "eligible_non_statutory": True,
            "rule_basis": "TSG 21-2016 Article 1.5(5)",
            "reason": "Air-cooled heat exchangers, finned-tube air heaters, and cooling pipe banks are outside stationary pressure vessel licensing scope.",
        }

    if eq == "spiral_plate":
        return {
            "eligible_non_statutory": True,
            "rule_basis": "TSG 21-2016 Art. 1.5 / NB/T 47004 (review external pressurized shell case by case)",
            "reason": "Standard spiral-plate heat exchangers without statutory external pressurized shell fall in main custom scope; verify case by case.",
        }

    if eq == "shell_and_tube":
        if design_pressure_mpa < 0.1:
            return {"eligible_non_statutory": True, "rule_basis": "TSG 21-2016 (< 0.1 MPa)", "reason": "Atmospheric/micro-pressure (< 0.1 MPa) non-statutory boundary."}
        if (inner_diameter_mm is not None and inner_diameter_mm < 150) or (volume_m3 is not None and volume_m3 < 0.03):
            return {"eligible_non_statutory": True, "rule_basis": "TSG 21-2016 (Di < 150 mm or V < 0.03 m3)", "reason": "Small-diameter / small-volume non-statutory boundary."}
        if non_boiling_liquid_only:
            return {"eligible_non_statutory": True, "rule_basis": "TSG 21-2016 (Non-boiling single-phase liquid)", "reason": "Single-phase liquid strictly below standard atmospheric boiling point."}
        return {
            "eligible_non_statutory": False,
            "rule_basis": "TSG 21-2016 Stationary Pressure Vessel Scope",
            "reason": "Exceeds non-statutory shell-and-tube thresholds without a pressure vessel manufacturing license.",
            "suggested_alternative": "Evaluate switching to an exempt air-cooled finned-tube bank or spiral-plate heat exchanger where process allows.",
        }

    return {
        "eligible_non_statutory": False,
        "rule_basis": "Manual Engineering Review Required",
        "reason": f"Unclassified equipment_type '{equipment_type}'; perform case-by-case engineer review.",
    }
