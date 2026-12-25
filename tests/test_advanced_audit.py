# -*- coding: utf-8 -*-
"""DN25-DN300 全口径法兰（含相邻孔弦长反推）、多关联式酸露点、湿空气除湿焓差与盘管气动传热验伪单元测试。"""
import json
import math
from pathlib import Path
import pytest

from mazelu_hx_calc.advanced_audit import (
    audit_finned_coil_core_mass,
    calculate_verhoff_banchero_acid_dew_point,
    chord_to_pcd_mm,
    match_global_flange_dn25_dn300,
)
from mazelu_hx_calc.lmtd_ntu import (
    finned_bank_thermohydraulic_audit,
    lmtd_counterflow,
    psychrometric_wet_cooling_duty_kw,
)


def test_global_flange_matcher_gost_dn100_and_en_dn300():
    hits = match_global_flange_dn25_dn300(od_mm=215.0, pcd_mm=180.0, bolt_count=8, bolt_hole_mm=18.0)
    assert hits[0]["dn"] == "DN100"
    assert hits[0]["standard"] == "GOST 33259-2015"
    assert hits[0]["delta_od_mm"] == 0.0

    chord_l = 180.0 * math.sin(math.pi / 8.0)
    assert math.isclose(chord_to_pcd_mm(chord_l, 8), 180.0, abs_tol=0.05)
    hits_chord = match_global_flange_dn25_dn300(od_mm=215.0, adjacent_hole_mm=chord_l, bolt_count=8, bolt_hole_mm=18.0)
    assert hits_chord[0]["dn"] == "DN100" and hits_chord[0]["standard"] == "GOST 33259-2015"

    with pytest.raises(ValueError):
        match_global_flange_dn25_dn300(od_mm=190.0, pcd_mm=180.0, bolt_count=8, bolt_hole_mm=18.0)

    hits300 = match_global_flange_dn25_dn300(od_mm=445.0, pcd_mm=400.0, bolt_count=16, bolt_hole_mm=25.0)
    assert hits300[0]["dn"] == "DN300"
    assert hits300[0]["standard"] == "JIS B2220"


def test_verhoff_banchero_okkes_zarenezhad_dew_point():
    res = calculate_verhoff_banchero_acid_dew_point(h2o_vol_pct=8.0, so3_ppm=10.0, total_pressure_atm=1.0)
    assert 134.5 <= res["acid_dew_point_c"] <= 135.8
    assert 133.5 <= res["zarenezhad_2009_c"] <= 135.0
    assert 129.8 <= res["okkes_1987_c"] <= 132.0
    assert res["acid_dew_point_c"] > res["water_dew_point_c"] + 50.0


def test_coil_quote_core_mass_ieee754_exact_and_workshop_assembly():
    c1000 = audit_finned_coil_core_mass(
        finned_length_mm=1500, finned_height_mm=1000, rows=4, tube_pitch_mm=50,
        tube_od_mm=25, tube_wall_mm=2.0, tube_material="ss316l",
        fin_od_mm=50, fin_pitch_mm=3.2, fin_thickness_mm=0.4, fin_material="ss316l",
    )
    assert c1000["tubes_per_row"] == 20 and c1000["total_tubes"] == 80.0
    assert c1000["assembled_coil_estimated_kg_range"][0] > c1000["total_core_metal_mass_kg"]

    c300 = audit_finned_coil_core_mass(
        finned_length_mm=1000, finned_height_mm=300, rows=2, tube_pitch_mm=50,
        tube_od_mm=15.88, tube_wall_mm=1.2, tube_material="copper",
        fin_od_mm=38, fpi=10.0, fin_thickness_mm=0.25, fin_material="aluminum_fin",
    )
    assert c300["tubes_per_row"] == 6 and c300["total_tubes"] == 12.0

    light = audit_finned_coil_core_mass(
        finned_length_mm=1500, finned_height_mm=1000, rows=3, tube_pitch_mm=50,
        tube_od_mm=25, tube_wall_mm=1.2, tube_material="ss304",
        fin_od_mm=48, fin_pitch_mm=4.2, fin_thickness_mm=0.3, fin_material="aluminum_fin",
    )
    assert c1000["total_core_metal_mass_kg"] > light["total_core_metal_mass_kg"] * 2.0
    assert c1000["external_area_m2"] > light["external_area_m2"]


def test_engineering_matrix_sac_lmtd_and_wet_psychrometrics():
    em = json.loads((Path(__file__).resolve().parents[1] / "docs/engineering_matrix_v0.1.2.json").read_text(encoding="utf-8"))
    sac = next(x for x in em["thermal_reference_cases"] if x["case_id"] == "MZL-SAC")
    expected_lmtd = lmtd_counterflow(32.0, 16.0, 7.0, 12.0)
    assert math.isclose(sac["lmtd_c"], expected_lmtd, abs_tol=1e-3)
    assert 13.7 <= sac["lmtd_c"] <= 13.85

    wet = psychrometric_wet_cooling_duty_kw(12000.0, 32.0, 60.0, 16.0, finned_height_mm=1000.0, finned_length_mm=1200.0)
    assert wet["is_condensing"] is True
    assert wet["total_wet_duty_kw"] > 120.0
    assert wet["condensate_kg_h"] > 85.0
    assert wet["carryover_alert"] is not None


def test_briggs_young_robinson_briggs_contact_degradation():
    extruded = finned_bank_thermohydraulic_audit(
        finned_length_mm=1500, finned_height_mm=1000, rows=4, tube_pitch_mm=55,
        tube_od_mm=25, tube_wall_mm=2.0, tube_material="carbon_steel_20",
        fin_od_mm=50, fin_pitch_mm=3.2, fin_thickness_mm=0.4, fin_material="aluminum_fin",
        fin_bond_method="bimetallic_extruded", operating_tube_temp_c=185.0, airflow_m3_h=15000.0,
    )
    wound_overtemp = finned_bank_thermohydraulic_audit(
        finned_length_mm=1500, finned_height_mm=1000, rows=4, tube_pitch_mm=55,
        tube_od_mm=25, tube_wall_mm=2.0, tube_material="carbon_steel_20",
        fin_od_mm=50, fin_pitch_mm=3.2, fin_thickness_mm=0.4, fin_material="aluminum_fin",
        fin_bond_method="tension_wound", operating_tube_temp_c=185.0, airflow_m3_h=15000.0,
    )
    assert extruded["overall_u_ext_w_m2k"] > wound_overtemp["overall_u_ext_w_m2k"] * 1.15
    assert wound_overtemp["bond_warning"] is not None
    assert 40.0 <= extruded["air_pressure_drop_robinson_briggs_pa"] <= 220.0


def test_advanced_audit_bool_nan_inf_and_domain_value_error():
    with pytest.raises(ValueError):
        chord_to_pcd_mm(68.88, True)
    with pytest.raises(ValueError):
        match_global_flange_dn25_dn300(od_mm=215.0, pcd_mm=180.0, bolt_count=True)
    with pytest.raises(ValueError):
        match_global_flange_dn25_dn300(od_mm=215.0, pcd_mm=180.0, top_k=True)
    with pytest.raises(ValueError):
        calculate_verhoff_banchero_acid_dew_point(h2o_vol_pct=float("nan"), so3_ppm=10.0)
    # Very low SO3 + high H2O where raw Verhoff-Banchero falls > 0.5 C below pure water dew point -> ValueError (not AssertionError)
    with pytest.raises(ValueError):
        calculate_verhoff_banchero_acid_dew_point(h2o_vol_pct=50.0, so3_ppm=1e-6, total_pressure_atm=1.0)
    with pytest.raises(ValueError):
        audit_finned_coil_core_mass(
            finned_length_mm=1500, finned_height_mm=1000, rows=True, tube_pitch_mm=50,
            tube_od_mm=25, tube_wall_mm=2.0, tube_material="ss316l",
            fin_od_mm=50, fin_pitch_mm=3.2, fin_thickness_mm=0.4, fin_material="ss316l",
        )
