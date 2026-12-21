# -*- coding: utf-8 -*-
"""DN25-DN300 全口径法兰、酸露点及盘管净重验伪模块单元测试。"""
from mazelu_hx_calc.advanced_audit import (
    audit_finned_coil_core_mass,
    calculate_verhoff_banchero_acid_dew_point,
    match_global_flange_dn25_dn300,
)


def test_global_flange_matcher_gost_dn100_and_en_dn300():
    hits = match_global_flange_dn25_dn300(od_mm=215.0, pcd_mm=180.0, bolt_count=8, bolt_hole_mm=18.0)
    assert hits[0]["dn"] == "DN100"
    assert hits[0]["standard"] == "GOST 33259-2015"
    assert hits[0]["delta_od_mm"] == 0.0

    hits300 = match_global_flange_dn25_dn300(od_mm=445.0, pcd_mm=400.0, bolt_count=16, bolt_hole_mm=25.0)
    assert hits300[0]["dn"] == "DN300"
    assert hits300[0]["standard"] == "JIS B2220"


def test_verhoff_banchero_dew_point():
    res = calculate_verhoff_banchero_acid_dew_point(h2o_vol_pct=8.0, so3_ppm=10.0, total_pressure_atm=1.0)
    assert 134.5 <= res["acid_dew_point_c"] <= 135.8


def test_coil_quote_core_mass_audit():
    heavy = audit_finned_coil_core_mass(
        finned_length_mm=1500, finned_height_mm=1000, rows=4, tube_pitch_mm=50,
        tube_od_mm=25, tube_wall_mm=2.0, tube_material="ss316l",
        fin_od_mm=50, fin_pitch_mm=3.2, fin_thickness_mm=0.4, fin_material="ss316l",
    )
    light = audit_finned_coil_core_mass(
        finned_length_mm=1500, finned_height_mm=1000, rows=3, tube_pitch_mm=50,
        tube_od_mm=25, tube_wall_mm=1.2, tube_material="ss304",
        fin_od_mm=48, fin_pitch_mm=4.2, fin_thickness_mm=0.3, fin_material="aluminum_fin",
    )
    assert heavy["total_core_metal_mass_kg"] > light["total_core_metal_mass_kg"] * 2.0
    assert heavy["external_area_m2"] > light["external_area_m2"]
