# -*- coding: utf-8 -*-
"""
mazelu-hx-calc: 开源工业翅片管换热器初步热工校核、多国法兰互换诊断与法规边界工具库。
公开工程方法参考 GB/T 151 与 TEMA 通用热工原理；正式设备面积、压降与承压结构以工程师核图签字为准。
"""

from .lmtd_ntu import air_side_duty_kw, lmtd_counterflow, face_velocity_m_s
from .flange_and_survey import DN100_FLANGES, identify_dn100_flange, check_flange_pair_compatibility, validate_field_survey
from .material_and_fin import VERIFIED_MATERIALS, FIN_BONDING_METHODS, recommend_fin_bonding, evaluate_material_dewpoint
from .regulatory_scope import check_regulatory_scope
from .advanced_audit import (
    load_dn25_dn300_flanges,
    match_global_flange_dn25_dn300,
    calculate_verhoff_banchero_acid_dew_point,
    audit_finned_coil_core_mass,
)

__all__ = [
    "air_side_duty_kw",
    "lmtd_counterflow",
    "face_velocity_m_s",
    "DN100_FLANGES",
    "identify_dn100_flange",
    "check_flange_pair_compatibility",
    "validate_field_survey",
    "VERIFIED_MATERIALS",
    "FIN_BONDING_METHODS",
    "recommend_fin_bonding",
    "evaluate_material_dewpoint",
    "check_regulatory_scope",
    "load_dn25_dn300_flanges",
    "match_global_flange_dn25_dn300",
    "calculate_verhoff_banchero_acid_dew_point",
    "audit_finned_coil_core_mass",
]
__version__ = "0.1.2"
