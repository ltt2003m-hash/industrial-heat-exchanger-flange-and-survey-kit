# -*- coding: utf-8 -*-
"""
白名单 5 类工程材质（紫铜/304/316L/碳钢/ND钢 09CrCuSb）耐酸露点边界评估
与 6 种工业翅片结合工艺（缠绕/套片/镶嵌/整体轧制/高频焊/钎焊）选型辅助模块。
"""

from __future__ import annotations

from typing import Any

VERIFIED_MATERIALS = [
    "copper",
    "304 stainless steel",
    "316L stainless steel",
    "carbon steel",
    "ND steel (09CrCuSb)",
]

FIN_BONDING_METHODS: list[dict[str, Any]] = [
    {"method": "wound fin", "zh": "缠绕", "max_temp_c": 180, "thermal_shock": "moderate", "typical": "General drying & atmospheric air heating"},
    {"method": "plate/collar fin", "zh": "套片", "max_temp_c": 200, "thermal_shock": "good", "typical": "Surface air coolers & HVAC dehumidification"},
    {"method": "embedded G-fin", "zh": "镶嵌", "max_temp_c": 380, "thermal_shock": "high", "typical": "High-temp thermal oil & drying ovens"},
    {"method": "extruded integral fin", "zh": "整体轧制", "max_temp_c": 280, "thermal_shock": "very_high", "typical": "Corrosive outdoor air coolers & steam air heaters"},
    {"method": "high-frequency welded fin", "zh": "高频焊", "max_temp_c": 450, "thermal_shock": "metallurgical", "typical": "Atmospheric flue-gas air preheaters & high-dust waste-heat recovery"},
    {"method": "brazed fin", "zh": "钎焊", "max_temp_c": 260, "thermal_shock": "metallurgical", "typical": "Compact industrial condensers & thermal modules"},
]


def recommend_fin_bonding(operating_temp_c: float, high_dust_or_flue_gas: bool = False, outdoor_humid: bool = False) -> list[dict[str, Any]]:
    """依据工作温度与工况特征推荐适配的白名单翅片结合工艺。"""
    if high_dust_or_flue_gas or operating_temp_c > 300:
        return [m for m in FIN_BONDING_METHODS if m["method"] in ("high-frequency welded fin", "embedded G-fin")]
    if outdoor_humid:
        return [m for m in FIN_BONDING_METHODS if m["method"] in ("extruded integral fin", "high-frequency welded fin")]
    return [m for m in FIN_BONDING_METHODS if m["max_temp_c"] >= operating_temp_c]


def evaluate_material_dewpoint(
    flue_gas_outlet_temp_c: float,
    sulfur_bearing: bool = False,
    chloride_present: bool = False,
) -> dict[str, Any]:
    """评估烟气酸露点/氯离子工况下 5 类白名单材质的工程适用性。"""
    if sulfur_bearing and flue_gas_outlet_temp_c <= 150:
        return {
            "recommended_material": "ND steel (09CrCuSb)",
            "alternative": "316L stainless steel (check chloride stress corrosion)",
            "avoid": "Ordinary carbon steel (rapid sulfuric acid dew-point pitting)",
            "guide_url": "https://www.wxmzlkj.com/en/news/nd-steel-09crcusb-flue-gas-heat-exchanger.html",
        }
    if chloride_present:
        return {
            "recommended_material": "316L stainless steel",
            "alternative": "Copper (clean non-ammonia water/air duty)",
            "avoid": "Ordinary carbon steel and 304 stainless steel in elevated chloride condensation",
            "guide_url": "https://www.wxmzlkj.com/en/products/finned-tube-materials-and-fin-types.html",
        }
    return {
        "recommended_material": "304 stainless steel or carbon steel",
        "alternative": "Copper (high-conductivity clean air/water cooling)",
        "avoid": "Unverified non-standard alloys outside workshop material scope",
        "guide_url": "https://www.wxmzlkj.com/en/products/finned-tube-materials-and-fin-types.html",
    }
