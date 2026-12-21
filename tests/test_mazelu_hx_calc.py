# -*- coding: utf-8 -*-
import math
import pytest
from mazelu_hx_calc import (
    air_side_duty_kw,
    lmtd_counterflow,
    face_velocity_m_s,
    identify_dn100_flange,
    check_flange_pair_compatibility,
    validate_field_survey,
    recommend_fin_bonding,
    evaluate_material_dewpoint,
    check_regulatory_scope,
)


def test_lmtd_and_air_duty():
    lmtd = lmtd_counterflow(150.0, 120.0, 20.0, 100.0)
    assert math.isclose(lmtd, 72.13475, rel_tol=1e-4)
    duty = air_side_duty_kw(18000.0, 20.0, 120.0)
    assert math.isclose(duty["duty_kw"], 603.0, rel_tol=1e-3)
    vel = face_velocity_m_s(18000.0, 1000.0, 1500.0)
    assert math.isclose(vel["face_velocity_m_s"], 3.333, rel_tol=1e-3)


def test_dn100_flange_identify_and_conflict():
    # 不传孔径时按几何误差排序，ANSI B16.5 Class 150 居首位；传入孔径 19.1mm 时唯一锁定（区分 GOST PN25 的 22mm 孔）
    hits_no_hole = identify_dn100_flange(228.6, 190.5, 8)
    assert hits_no_hole[0]["code"] == "ANSI B16.5 Class 150"
    hits = identify_dn100_flange(228.6, 190.5, 8, bolt_hole_mm=19.1)
    assert len(hits) == 1 and hits[0]["code"] == "ANSI B16.5 Class 150"
    gost = identify_dn100_flange(215.0, 180.0, 8, bolt_hole_mm=18.0)
    assert len(gost) == 1 and gost[0]["code"] == "GOST 33259 PN16"

    cmp_bad = check_flange_pair_compatibility("HG/T 20592 PN16", "ANSI B16.5 Class 150")
    assert cmp_bad["verdict"] == "NON_INTERCHANGEABLE"
    assert cmp_bad["pcd_diff_mm"] == 10.5

    cmp_gost = check_flange_pair_compatibility("EN 1092-1 PN16", "GOST 33259 PN16")
    assert cmp_gost["verdict"] == "PCD_MATCH_BUT_OD_DIFFERS_VERIFY_FACING"
    assert cmp_gost["od_diff_mm"] == 5.0


def test_regulatory_scope_tsg11_tsg21_eu_uk():
    # TSG 11-2020 必须硬拦截承压锅炉省煤器；显式非锅炉工业窑炉常压余热器（<0.1 MPa / EU <=0.5 bar）允许
    eco = check_regulatory_scope("boiler_economizer", 1.6, market="CN")
    assert not eco["eligible_non_statutory"]
    assert "TSG 11-2020" in eco["rule_basis"]

    kiln_ok = check_regulatory_scope("non_boiler_kiln_economizer", 0.04, market="CN")
    assert kiln_ok["eligible_non_statutory"]
    kiln_over = check_regulatory_scope("non_boiler_kiln_economizer", 0.2, market="CN")
    assert not kiln_over["eligible_non_statutory"]
    kiln_eu = check_regulatory_scope("non_boiler_kiln_economizer", 0.04, dn_mm=100, market="EU")
    assert kiln_eu["eligible_non_statutory"]

    # TSG 21 豁免空冷/翅片管空气加热器
    ac = check_regulatory_scope("air_cooler", 0.6, market="CN")
    assert ac["eligible_non_statutory"]

    # 欧英出口：PS <= 0.5 bar (0.05 MPa) 豁免；DN <= 25 SEP；超标拦截
    eu_ok = check_regulatory_scope("finned_air_heater", 0.04, dn_mm=100, market="EU")
    assert eu_ok["eligible_non_statutory"]
    uk_sep = check_regulatory_scope("finned_air_heater", 0.6, dn_mm=25, market="UK")
    assert uk_sep["eligible_non_statutory"] and "Reg. 8" in uk_sep["rule_basis"]
    eu_block = check_regulatory_scope("finned_air_heater", 0.8, dn_mm=100, market="EU")
    assert not eu_block["eligible_non_statutory"]


def test_material_fin_and_survey():
    mat = evaluate_material_dewpoint(130.0, sulfur_bearing=True)
    assert "09CrCuSb" in mat["recommended_material"]
    assert mat["guide_url"].startswith("https://www.wxjnhr.com/")

    mat_cl = evaluate_material_dewpoint(90.0, chloride_present=True)
    assert "316L" in mat_cl["recommended_material"]
    assert mat_cl["guide_url"].startswith("https://www.wxjnhr.com/")

    mat_std = evaluate_material_dewpoint(80.0)
    assert "304" in mat_std["recommended_material"]
    assert mat_std["guide_url"].startswith("https://www.wxjnhr.com/")

    fins = recommend_fin_bonding(350.0, high_dust_or_flue_gas=True)
    assert any(f["method"] == "high-frequency welded fin" for f in fins)
    sv = validate_field_survey({"tube_medium": "steam"})
    assert not sv["ready_for_approval_drawing"] and "flange_pcd_mm" in sv["missing_fields"]
    assert sv["reference_sheet_en"].startswith("https://www.wxjnhr.com/")
    assert sv["reference_sheet_zh"].startswith("https://www.wxjnhr.com/")
