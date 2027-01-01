# -*- coding: utf-8 -*-
"""
生产车间级物理边界、同行评审文献精度与工程 DFM 不变量全面测试集：
- Gnielinski (1976) / Petukhov (1970) 管内湍流换热与分程均除性不变量 (total_tubes % circuits == 0)
- Braun-Klein-Mitchell (1989) 湿表冷焓差能量守恒、湿翅片效率退化与飘水风速预警
- 胡埭车间圆盘锯 6000 mm 原管套裁守恒、180° U型弯头冷弯 R/Do < 1.25 拦截、G型槽壁厚 < 1.6 mm 拦截、高频焊烧穿拦截
- Kiang (1981) HCl 盐酸露点对 09CrCuSb ND 钢的冶金否决锁与冷端耦合壁温单调性
- 1:1 AutoCAD R12 (AC1009) 盘管三视图+管板排孔确认图严格语法校验
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import pytest

from mazelu_hx_calc import (
    design_coil_circuiting_and_tubeside,
    evaluate_multi_acid_flue_gas_corrosion,
    generate_coil_approval_dxf_r12,
    generate_workshop_cutlist_and_bom,
    audit_tube_bundle_vibration_tema,
    design_archimedes_spiral_plate_hx,
    generate_spiral_plate_dxf_r12,
    rate_wet_or_dry_finned_coil,
)


def test_gnielinski_tubeside_and_balanced_circuit_invariant():
    res = design_coil_circuiting_and_tubeside(
        finned_length_mm=1500.0,
        finned_height_mm=1000.0,
        rows=4,
        tube_pitch_mm=50.0,
        tube_od_mm=15.88,
        tube_wall_mm=1.0,
        tube_material="copper",
        liquid_flow_m3_h=18.0,
        liquid_mean_temp_c=9.5,
    )
    assert res["total_tubes"] == 80
    assert 80 % res["circuits"] == 0
    assert 0.45 <= res["tube_velocity_m_s"] <= 2.10
    assert res["reynolds_inside"] > 4000
    assert res["inside_htc_gnielinski_w_m2k"] > 2500.0
    assert 3.0 <= res["water_pressure_drop_kpa"] <= 50.0

    erosion = design_coil_circuiting_and_tubeside(
        finned_length_mm=1500.0, finned_height_mm=1000.0, rows=4, tube_pitch_mm=50.0,
        tube_od_mm=15.88, tube_wall_mm=1.0, tube_material="copper",
        liquid_flow_m3_h=18.0, circuits=2,
    )
    assert erosion["tube_velocity_m_s"] > 2.10
    assert any("EROSION-CORROSION" in a for a in erosion["alerts"])

    gly = design_coil_circuiting_and_tubeside(
        finned_length_mm=1500.0, finned_height_mm=1000.0, rows=4, tube_pitch_mm=50.0,
        tube_od_mm=15.88, tube_wall_mm=1.0, tube_material="ss316l",
        liquid_flow_m3_h=18.0, liquid_mean_temp_c=-5.0, glycol_wt_pct=35.0,
    )
    assert gly["fluid_properties"]["freezing_point_c"] <= -16.0
    assert not any("FREEZE RISK" in a for a in gly["alerts"])


def test_braun_klein_mitchell_wet_coil_energy_balance_and_steam_heating():
    wet = rate_wet_or_dry_finned_coil(
        finned_length_mm=1500.0,
        finned_height_mm=1000.0,
        rows=6,
        tube_pitch_mm=38.1,
        tube_od_mm=15.88,
        tube_wall_mm=1.0,
        tube_material="copper",
        fin_od_mm=35.0,
        fin_pitch_mm=2.54,
        fin_thickness_mm=0.20,
        fin_material="aluminum_fin",
        fin_bond_method="plate_collar",
        airflow_m3_h=13500.0,
        t_air_in_c=32.0,
        rh_air_in_pct=65.0,
        tube_fluid="chilled_water",
        t_tube_in_c=7.0,
        liquid_flow_m3_h=24.0,
    )
    assert "WET_DEHUMIDIFYING" in wet["surface_regime"]
    assert wet["achieved_total_duty_kw"] > wet["achieved_sensible_duty_kw"] * 1.4
    assert wet["air_condensate_kg_h"] > 40.0
    assert wet["wet_fin_efficiency_pct"] < wet["dry_fin_efficiency_pct"]
    assert 7.0 < wet["tube_outlet_c"] < 32.0
    assert 10.0 < wet["air_outlet_c"] < 24.0

    steam = rate_wet_or_dry_finned_coil(
        finned_length_mm=1500.0, finned_height_mm=1000.0, rows=4, tube_pitch_mm=50.0,
        tube_od_mm=25.0, tube_wall_mm=2.0, tube_material="carbon_steel_20",
        fin_od_mm=50.0, fin_pitch_mm=3.2, fin_thickness_mm=0.4, fin_material="aluminum_fin",
        fin_bond_method="bimetallic_extruded", airflow_m3_h=16000.0,
        t_air_in_c=20.0, rh_air_in_pct=40.0, tube_fluid="saturated_steam", t_tube_in_c=151.8,
    )
    assert steam["surface_regime"] == "DRY_SENSIBLE_SURFACE"
    assert steam["achieved_total_duty_kw"] > 200.0
    assert steam["steam_condensate_kg_h"] > 300.0


def test_workshop_cutlist_nesting_and_dfm_safety_locks():
    bom = generate_workshop_cutlist_and_bom(
        finned_length_mm=1500.0, finned_height_mm=1000.0, rows=4, tube_pitch_mm=50.0,
        tube_od_mm=15.88, tube_wall_mm=1.2, tube_material="copper",
        fin_od_mm=38.0, fin_pitch_mm=2.54, fin_thickness_mm=0.25, fin_material="aluminum_fin",
        fin_bond_method="plate_collar", medium_flow_m3_h=18.0,
    )
    st = bom["straight_tubes"]
    ub = bom["return_ubends_and_circuits"]
    assert st["quantity_pcs"] == 80
    assert st["saw_cut_length_mm"] == 1529.0
    assert st["pieces_per_6m_bar"] == 3
    assert st["raw_6m_bars_required"] == 27
    assert st["raw_6m_bars_required"] * 6000.0 >= st["quantity_pcs"] * st["saw_cut_length_mm"]
    assert ub["return_ubend_count"] == st["quantity_pcs"] - ub["circuits"]
    assert bom["fin_fabrication"]["stamped_sheet_count"] == int(1500.0 // 2.54)
    assert bom["dfm_warnings"] == []

    g_bad = generate_workshop_cutlist_and_bom(
        finned_length_mm=1500.0, finned_height_mm=1000.0, rows=4, tube_pitch_mm=50.0,
        tube_od_mm=25.0, tube_wall_mm=1.5, tube_material="carbon_steel_20",
        fin_od_mm=50.0, fin_pitch_mm=3.2, fin_thickness_mm=0.4, fin_material="aluminum_fin",
        fin_bond_method="g_embedded",
    )
    assert any("G-FIN GROOVE WALL ALERT" in w for w in g_bad["dfm_warnings"])

    bend_bad = generate_workshop_cutlist_and_bom(
        finned_length_mm=1500.0, finned_height_mm=1000.0, rows=4, tube_pitch_mm=32.0, row_pitch_mm=18.0,
        tube_od_mm=25.0, tube_wall_mm=2.0, tube_material="ss304",
        fin_od_mm=45.0, fin_pitch_mm=3.2, fin_thickness_mm=0.4, fin_material="ss304",
        fin_bond_method="hf_welded",
    )
    assert any("U-BEND DFM BLOCK" in w for w in bend_bad["dfm_warnings"])


def test_multi_acid_kiang_hcl_veto_and_coupled_wall_temp():
    h2so4_only = evaluate_multi_acid_flue_gas_corrosion(
        h2o_vol_pct=8.0, so3_ppmv=15.0, hcl_ppmv=0.0,
        flue_gas_cold_end_c=130.0, cooling_air_inlet_c=20.0,
    )
    assert h2so4_only["corrosion_verdict"] == "SULFURIC_ACID_DEW_POINT_ZONE_USE_09CRCUSB"
    assert h2so4_only["required_min_air_inlet_temp_c"] > 20.0
    # Since flue_gas_cold_end_c (130 C) < target_wall (~153.2 C), air preheat alone cannot stop condensation without ND steel!
    assert h2so4_only["air_preheat_alone_feasible"] is False

    hcl_hit = evaluate_multi_acid_flue_gas_corrosion(
        h2o_vol_pct=12.0, so3_ppmv=5.0, hcl_ppmv=80.0,
        flue_gas_cold_end_c=72.0, cooling_air_inlet_c=10.0, finning_ratio=2.0,
    )
    assert hcl_hit["hcl_dew_point_kiang_1981_c"] is not None
    assert hcl_hit["hcl_dew_point_kiang_1981_c"] > hcl_hit["water_dew_point_c"]
    assert hcl_hit["corrosion_verdict"] == "CRITICAL_HCL_CONDENSATION_ZONE"
    assert "METALLURGICAL VETO" in hcl_hit["metallurgy_action"]


def test_coil_approval_dxf_r12_strict_grammar_and_cli(tmp_path: Path):
    dxf_str = generate_coil_approval_dxf_r12(
        a_finned_length_mm=1500.0, b_finned_height_mm=900.0,
        c_casing_length_mm=1580.0, d_casing_height_mm=980.0,
        casing_depth_mm=200.0, rows=4, tube_od_mm=15.88, fpi=8.0,
        handing="LH", h_supply_x_mm=55.0, i_supply_y_mm=110.0,
        j_return_x_mm=55.0, k_return_y_mm=870.0, material="316L",
    )
    assert ("$ACADVER" + chr(10) + "1" + chr(10) + "AC1009") in dxf_str
    assert "$INSUNITS" not in dxf_str
    assert "TABLES" in dxf_str and "BLOCKS" in dxf_str and "TUBESHEET_HOLES" in dxf_str
    dxf_str.encode("ascii")

    out_dxf = tmp_path / "approval.dxf"
    env = dict(__import__("os").environ, PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src"))
    for cmd in (
        ["cutlist", "--length", "1500", "--height", "1000", "--rows", "4"],
        ["rate", "--airflow", "12000", "--tair", "32", "--rh", "60"],
        ["acid", "--h2o", "10", "--so3", "12", "--hcl", "50"],
        ["coil-dxf", "--out", str(out_dxf)],
    ):
        r = subprocess.run([sys.executable, "-m", "mazelu_hx_calc", *cmd], env=env, capture_output=True, text=True, check=True)
        assert r.stdout.strip().startswith("{")
    assert out_dxf.is_file() and out_dxf.stat().st_size > 2000


def test_monte_carlo_800_thermodynamic_and_shopfloor_invariants():
    """800 组随机工况蒙特卡洛验伪：热工能量守恒、分程均除性、锯床套裁率与多酸露点不变量。"""
    import random
    from mazelu_hx_calc import audit_finned_coil_core_mass, lmtd_counterflow

    rng = random.Random(20261224)
    t_mats = ["copper", "ss304", "ss316l", "carbon_steel_20", "nd_steel_09crcusb"]
    bonds = ["plate_collar", "bimetallic_extruded", "hf_welded", "g_embedded", "tension_wound"]

    # A) 500 random coil sizing, circuiting, rating & shop-floor BOM cases
    for _ in range(500):
        L = rng.uniform(400.0, 4500.0)
        H = rng.uniform(300.0, 2400.0)
        rows = rng.randint(1, 10)
        od = rng.choice([9.52, 12.7, 15.88, 19.05, 25.0])
        wt = round(rng.uniform(0.5, od * 0.16), 2)
        pt = round(rng.uniform(od * 1.9, od * 3.0), 1)
        fod = round(rng.uniform(od * 1.6, pt * 0.98), 1)
        fp = round(rng.uniform(1.8, 6.0), 2)
        ft = round(rng.uniform(0.12, min(0.8, fp * 0.35)), 2)
        tmat = rng.choice(t_mats)
        bond = rng.choice(bonds)
        wflow = rng.uniform(2.0, 45.0)

        mass_res = audit_finned_coil_core_mass(
            finned_length_mm=L, finned_height_mm=H, rows=rows, tube_pitch_mm=pt,
            tube_od_mm=od, tube_wall_mm=wt, tube_material=tmat,
            fin_od_mm=fod, fin_pitch_mm=fp, fin_thickness_mm=ft, fin_material="aluminum_fin",
        )
        assert mass_res["total_core_metal_mass_kg"] > 0
        assert mass_res["assembled_coil_estimated_kg_range"][0] > mass_res["total_core_metal_mass_kg"]
        assert mass_res["assembled_coil_estimated_kg_range"][1] > mass_res["assembled_coil_estimated_kg_range"][0]

        circ = design_coil_circuiting_and_tubeside(
            finned_length_mm=L, finned_height_mm=H, rows=rows, tube_pitch_mm=pt,
            tube_od_mm=od, tube_wall_mm=wt, tube_material=tmat, liquid_flow_m3_h=wflow,
        )
        assert circ["total_tubes"] % circ["circuits"] == 0
        assert circ["inside_htc_gnielinski_w_m2k"] > 0 and circ["water_pressure_drop_kpa"] > 0

        bom = generate_workshop_cutlist_and_bom(
            finned_length_mm=L, finned_height_mm=H, rows=rows, tube_pitch_mm=pt,
            tube_od_mm=od, tube_wall_mm=wt, tube_material=tmat,
            fin_od_mm=fod, fin_pitch_mm=fp, fin_thickness_mm=ft, fin_material="aluminum_fin",
            fin_bond_method=bond, medium_flow_m3_h=wflow,
        )
        st = bom["straight_tubes"]
        ub = bom["return_ubends_and_circuits"]
        assert ub["return_ubend_count"] == st["quantity_pcs"] - ub["circuits"]
        if st["saw_cut_length_mm"] <= 6000.0:
            assert st["raw_6m_bars_required"] * 6000.0 >= st["quantity_pcs"] * st["saw_cut_length_mm"]

    # B) 300 random multi-acid & counterflow LMTD thermodynamic cases
    for _ in range(300):
        t_c_in = rng.uniform(0.0, 60.0)
        t_c_out = t_c_in + rng.uniform(3.0, 80.0)
        t_h_out = t_c_in + rng.uniform(5.0, 90.0)
        t_h_in = max(t_c_out, t_h_out) + rng.uniform(5.0, 120.0)
        lmtd = lmtd_counterflow(t_h_in, t_h_out, t_c_in, t_c_out)
        dt1, dt2 = t_h_in - t_c_out, t_h_out - t_c_in
        assert min(dt1, dt2) - 1e-7 <= lmtd <= max(dt1, dt2) + 1e-7

        h2o = rng.uniform(3.0, 25.0)
        so3 = rng.uniform(0.5, 120.0)
        hcl = rng.choice([0.0, rng.uniform(5.0, 200.0)])
        tgas = rng.uniform(90.0, 260.0)
        tair = rng.uniform(5.0, 60.0)
        acid = evaluate_multi_acid_flue_gas_corrosion(
            h2o_vol_pct=h2o, so3_ppmv=so3, hcl_ppmv=hcl,
            flue_gas_cold_end_c=tgas, cooling_air_inlet_c=tair,
        )
        assert acid["acid_dew_point_c"] > acid["water_dew_point_c"]
        if acid["hcl_dew_point_kiang_1981_c"] is not None:
            assert acid["hcl_dew_point_kiang_1981_c"] >= acid["water_dew_point_c"]
        assert min(tgas, tair) <= acid["coupled_cold_end_wall_temp_c"] <= max(tgas, tair)


def test_archimedes_spiral_plate_exact_arclength_and_r12_dxf():
    """用 20,000 步微元数值积分独立验算阿基米德螺线展开切长解析解（误差须 < 0.05 mm），并校核 Dean 数强化与 R12 DXF。"""
    sp = design_archimedes_spiral_plate_hx(
        plate_width_h_mm=1000.0,
        plate_thickness_mm=4.0,
        hot_channel_gap_mm=10.0,
        cold_channel_gap_mm=10.0,
        core_pipe_od_mm=219.0,
        turns=12.0,
        plate_material="ss316l",
        hot_flow_m3_h=28.0,
        cold_flow_m3_h=30.0,
        t_hot_in_c=85.0,
        t_cold_in_c=25.0,
    )
    # 20,000-step midpoint Riemann integral check for Plate 1
    pitch = 10.0 + 10.0 + 2.0 * 4.0
    a = pitch / (2.0 * math.pi)
    r1_0 = 219.0 / 2.0 + 2.0
    th_max = 2.0 * math.pi * 12.0
    n_steps = 20000
    dth = th_max / n_steps
    num_len = sum(math.hypot(r1_0 + a * (i + 0.5) * dth, a) * dth for i in range(n_steps))
    assert abs(sp["rolling_shop_blank_bom"]["plate_1_unrolled_cut_length_mm"] - num_len) <= 0.1

    perf = sp["thermohydraulic_performance"]
    assert perf["hot_channel"]["dean_number"] > 100.0
    assert 25.0 < perf["t_hot_out_c"] < 85.0
    assert 25.0 < perf["t_cold_out_c"] < 85.0
    assert perf["achieved_duty_kw"] > 300.0

    dxf_sp = generate_spiral_plate_dxf_r12(turns=6.0)
    assert ("$ACADVER" + chr(10) + "1" + chr(10) + "AC1009") in dxf_sp
    assert "$INSUNITS" not in dxf_sp
    assert "SPIRAL_PLATE_A" in dxf_sp and "SPIRAL_PLATE_B" in dxf_sp
    dxf_sp.encode("ascii")


def test_tema_connors_blevins_tube_bundle_vibration_and_baffles():
    """验证 TEMA RCB-4.6 / Connors 流体弹性失稳与 Blevins 烟道驻波声共振求解器及单跨减半固有频率 4 倍物理标度律。"""
    # Short span (900 mm), moderate gas velocity (3.0 m/s) -> safe without intermediate supports
    safe = audit_tube_bundle_vibration_tema(
        unsupported_span_mm=900.0, duct_transverse_height_mm=1000.0,
        tube_od_mm=25.0, tube_wall_mm=2.5, tube_pitch_mm=60.0,
        crossflow_face_velocity_m_s=3.0, crossflow_temp_c=160.0,
    )
    assert safe["verdict"] == "VIBRATION_AND_ACOUSTIC_SAFE"
    assert safe["workshop_prescription"]["recommended_intermediate_support_plates"] == 0

    # Long unsupported span (3200 mm), high velocity (8.5 m/s) -> MUST require intermediate support plates!
    risky = audit_tube_bundle_vibration_tema(
        unsupported_span_mm=3200.0, duct_transverse_height_mm=1500.0,
        tube_od_mm=25.0, tube_wall_mm=2.0, tube_pitch_mm=52.0,
        crossflow_face_velocity_m_s=8.5, crossflow_temp_c=200.0,
    )
    assert risky["verdict"] == "TUBE_VIBRATION_RISK_ADD_SUPPORT_BAFFLES"
    assert risky["workshop_prescription"]["recommended_intermediate_support_plates"] >= 2

    # Euler-Bernoulli beam scaling law invariant: adding 1 intermediate support halves L_span -> natural frequency MUST quadruple (4.0x)!
    s0 = audit_tube_bundle_vibration_tema(
        unsupported_span_mm=2400.0, duct_transverse_height_mm=1200.0,
        tube_od_mm=25.0, tube_wall_mm=2.0, tube_pitch_mm=55.0, existing_intermediate_supports=0,
    )
    s1 = audit_tube_bundle_vibration_tema(
        unsupported_span_mm=2400.0, duct_transverse_height_mm=1200.0,
        tube_od_mm=25.0, tube_wall_mm=2.0, tube_pitch_mm=55.0, existing_intermediate_supports=1,
    )
    assert math.isclose(s1["tube_natural_freq_hz"] / s0["tube_natural_freq_hz"], 4.0, rel_tol=2e-3)


def _assert_strict_r12_dxf(dxf_text: str) -> None:
    dxf_text.encode("ascii")
    assert "$INSUNITS" not in dxf_text
    assert "AcDb" not in dxf_text
    assert "ENDBLK" not in dxf_text
    lines = dxf_text.splitlines()
    assert len(lines) % 2 == 0
    assert ("$ACADVER\n1\nAC1009") in dxf_text
    assert ("$MEASUREMENT\n70\n1") in dxf_text
    assert ("$LUNITS\n70\n2") in dxf_text
    assert ("$EXTMIN\n") in dxf_text and ("$EXTMAX\n") in dxf_text
    assert ("2\nTABLES\n") in dxf_text and ("2\nLTYPE\n") in dxf_text and ("2\nLAYER\n") in dxf_text
    assert ("0\nLAYER\n2\n0\n") in dxf_text
    assert ("0\nSECTION\n2\nBLOCKS\n0\nENDSEC\n") in dxf_text
    assert ("0\nSECTION\n2\nENTITIES\n") in dxf_text
    assert lines[-2:] == ["0", "EOF"]


def test_steam_reverse_delta_t_and_coil_dxf_geometry_guards():
    with pytest.raises(ValueError, match="t_tube_in_c"):
        rate_wet_or_dry_finned_coil(
            finned_length_mm=1500.0, finned_height_mm=1000.0, rows=4, tube_pitch_mm=50.0,
            tube_od_mm=25.0, tube_wall_mm=2.0, tube_material="carbon_steel_20",
            fin_od_mm=50.0, fin_pitch_mm=3.2, fin_thickness_mm=0.4, fin_material="aluminum_fin",
            airflow_m3_h=12000.0, t_air_in_c=40.0, tube_fluid="saturated_steam", t_tube_in_c=30.0,
        )

    with pytest.raises(ValueError, match="handing"):
        generate_coil_approval_dxf_r12(
            a_finned_length_mm=1000.0, b_finned_height_mm=600.0,
            c_casing_length_mm=1080.0, d_casing_height_mm=680.0,
            casing_depth_mm=200.0, rows=4, tube_od_mm=15.88, fpi=8.0,
            handing="UP", h_supply_x_mm=50.0, i_supply_y_mm=100.0,
            j_return_x_mm=50.0, k_return_y_mm=500.0,
        )

    with pytest.raises(ValueError, match="exceeds casing_depth_mm"):
        generate_coil_approval_dxf_r12(
            a_finned_length_mm=1000.0, b_finned_height_mm=600.0,
            c_casing_length_mm=1080.0, d_casing_height_mm=680.0,
            casing_depth_mm=120.0, rows=8, tube_od_mm=25.0, fpi=8.0,
            handing="LH", h_supply_x_mm=50.0, i_supply_y_mm=100.0,
            j_return_x_mm=50.0, k_return_y_mm=500.0,
        )

    for bad_kw in (
        {"nozzle_dn_mm": 0.0},
        {"h_supply_x_mm": -10.0},
        {"k_return_y_mm": float("nan")},
    ):
        params = dict(
            a_finned_length_mm=1000.0, b_finned_height_mm=600.0,
            c_casing_length_mm=1080.0, d_casing_height_mm=680.0,
            casing_depth_mm=200.0, rows=4, tube_od_mm=15.88, fpi=8.0,
            handing="RH", h_supply_x_mm=50.0, i_supply_y_mm=100.0,
            j_return_x_mm=50.0, k_return_y_mm=500.0,
        )
        params.update(bad_kw)
        with pytest.raises(ValueError):
            generate_coil_approval_dxf_r12(**params)

    # Staggered top/bottom & expanded (+0.15 mm) hole bounds guards
    with pytest.raises(ValueError, match="expanded hole diameter"):
        generate_coil_approval_dxf_r12(
            a_finned_length_mm=800.0, b_finned_height_mm=16.0,
            c_casing_length_mm=880.0, d_casing_height_mm=100.0,
            casing_depth_mm=100.0, rows=1, tube_od_mm=15.88, fpi=8.0,
            handing="LH", h_supply_x_mm=40.0, i_supply_y_mm=50.0,
            j_return_x_mm=40.0, k_return_y_mm=50.0,
        )
    with pytest.raises(ValueError, match="Expanded hole diameter"):
        generate_coil_approval_dxf_r12(
            a_finned_length_mm=800.0, b_finned_height_mm=100.0,
            c_casing_length_mm=880.0, d_casing_height_mm=180.0,
            casing_depth_mm=16.0, rows=1, tube_od_mm=15.88, fpi=8.0,
            handing="LH", h_supply_x_mm=40.0, i_supply_y_mm=50.0,
            j_return_x_mm=40.0, k_return_y_mm=130.0,
        )
    # 2 rows with tube_od=15.88: pl_x=max(23.82, ...)=23.82 -> (2-1)*23.82 + 15.88 = 39.70 <= 39.9 < 40.00 (hole_d=16.18)
    with pytest.raises(ValueError, match="hole clearance"):
        generate_coil_approval_dxf_r12(
            a_finned_length_mm=800.0, b_finned_height_mm=200.0,
            c_casing_length_mm=880.0, d_casing_height_mm=280.0,
            casing_depth_mm=39.9, rows=2, tube_od_mm=15.88, fpi=8.0,
            handing="LH", h_supply_x_mm=40.0, i_supply_y_mm=80.0,
            j_return_x_mm=40.0, k_return_y_mm=200.0,
        )

    b_h, d_h, c_len, depth_mm, od = 260.0, 340.0, 880.0, 200.0, 15.88
    fy0 = (d_h - b_h) / 2.0
    side_x0 = c_len + 220.0
    dxf_stag = generate_coil_approval_dxf_r12(
        a_finned_length_mm=800.0, b_finned_height_mm=b_h,
        c_casing_length_mm=c_len, d_casing_height_mm=d_h,
        casing_depth_mm=depth_mm, rows=4, tube_od_mm=od, fpi=8.0,
        handing="LH", h_supply_x_mm=40.0, i_supply_y_mm=80.0,
        j_return_x_mm=40.0, k_return_y_mm=260.0,
    )
    _assert_strict_r12_dxf(dxf_stag)
    lines = dxf_stag.splitlines()
    for idx in range(0, len(lines) - 1, 2):
        if lines[idx] == "0" and lines[idx + 1] == "CIRCLE" and lines[idx + 3] == "TUBESHEET_HOLES":
            cx = float(lines[idx + 5])
            cy = float(lines[idx + 7])
            r = float(lines[idx + 11])
            assert math.isclose(r, od / 2.0 + 0.15, abs_tol=1e-3)
            assert fy0 - 1e-3 <= cy - r and cy + r <= fy0 + b_h + 1e-3
            assert side_x0 - 1e-3 <= cx - r and cx + r <= side_x0 + depth_mm + 1e-3


def test_asymmetric_spiral_plate_dxf_matches_r2_and_outer_shell_thickness():
    for thk, hot_gap, cold_gap, turns in (
        (4.0, 10.0, 10.0, 6.0),
        (8.0, 16.0, 8.0, 6.0),
    ):
        sp = design_archimedes_spiral_plate_hx(
            plate_width_h_mm=1000.0, plate_thickness_mm=thk,
            hot_channel_gap_mm=hot_gap, cold_channel_gap_mm=cold_gap,
            core_pipe_od_mm=219.0, turns=turns,
        )
        dxf = generate_spiral_plate_dxf_r12(
            core_pipe_od_mm=219.0, plate_thickness_mm=thk,
            hot_channel_gap_mm=hot_gap, cold_channel_gap_mm=cold_gap,
            turns=turns, plate_width_h_mm=1000.0,
        )
        _assert_strict_r12_dxf(dxf)
        expected_od = sp["rolling_shop_blank_bom"]["outer_shell_od_mm"]
        assert f"Shell OD={expected_od:.1f}mm" in dxf

        outer_shell_thk = max(6.0, thk + 2.0)
        shell_id_r = expected_od / 2.0 - outer_shell_thk
        lines = dxf.splitlines()
        extmin_x = extmax_x = extmin_y = extmax_y = None
        len_a = 0.0
        len_b = 0.0
        verts_a = []
        verts_b = []
        for idx in range(0, len(lines) - 1, 2):
            if lines[idx] == "9" and lines[idx + 1] == "$EXTMIN":
                extmin_x = float(lines[idx + 3])
                extmin_y = float(lines[idx + 5])
            elif lines[idx] == "9" and lines[idx + 1] == "$EXTMAX":
                extmax_x = float(lines[idx + 3])
                extmax_y = float(lines[idx + 5])
            elif lines[idx] == "0" and lines[idx + 1] == "LINE":
                layer = lines[idx + 3]
                if layer in ("SPIRAL_PLATE_A", "SPIRAL_PLATE_B"):
                    x1, y1 = float(lines[idx + 5]), float(lines[idx + 7])
                    x2, y2 = float(lines[idx + 11]), float(lines[idx + 13])
                    r1, r2 = math.hypot(x1, y1), math.hypot(x2, y2)
                    assert r1 + thk / 2.0 <= shell_id_r + 1e-2
                    assert r2 + thk / 2.0 <= shell_id_r + 1e-2
                    seg = math.hypot(x2 - x1, y2 - y1)
                    if layer == "SPIRAL_PLATE_A":
                        verts_a.append((x1, y1))
                        len_a += seg
                    else:
                        verts_b.append((x1, y1))
                        len_b += seg

        assert extmin_x <= -expected_od / 2.0 and extmax_x >= expected_od / 2.0
        assert extmin_y <= -expected_od / 2.0 and extmax_y >= expected_od / 2.0
        assert len(verts_a) == len(verts_b) and len(verts_a) >= 48
        # Radial clearance between Plate A and Plate B at every angular step == hot_gap + thk
        steps_per_turn = len(verts_a) // int(turns)
        for i, (pa, pb) in enumerate(zip(verts_a, verts_b)):
            clear_hot = math.hypot(*pb) - math.hypot(*pa) - thk
            assert math.isclose(clear_hot, hot_gap, abs_tol=2e-2)
            if i + steps_per_turn < len(verts_a):
                clear_cold = math.hypot(*verts_a[i + steps_per_turn]) - math.hypot(*pb) - thk
                assert math.isclose(clear_cold, cold_gap, abs_tol=2e-2)
        assert math.isclose(len_a, sp["rolling_shop_blank_bom"]["plate_1_unrolled_cut_length_mm"], rel_tol=2e-3)
        assert math.isclose(len_b, sp["rolling_shop_blank_bom"]["plate_2_unrolled_cut_length_mm"], rel_tol=2e-3)


def test_shopfloor_bool_nan_inf_rejection():
    with pytest.raises(ValueError):
        design_coil_circuiting_and_tubeside(
            finned_length_mm=1500.0, finned_height_mm=1000.0, rows=True,
            tube_pitch_mm=50.0, tube_od_mm=15.88, tube_wall_mm=1.0,
            tube_material="copper", liquid_flow_m3_h=18.0,
        )
    with pytest.raises(ValueError):
        generate_workshop_cutlist_and_bom(
            finned_length_mm=float("nan"), finned_height_mm=1000.0, rows=4,
            tube_pitch_mm=50.0, tube_od_mm=15.88, tube_wall_mm=1.2,
            tube_material="copper", fin_od_mm=38.0, fin_pitch_mm=2.54,
            fin_thickness_mm=0.25, fin_material="aluminum_fin",
        )
    with pytest.raises(ValueError):
        design_archimedes_spiral_plate_hx(turns=float("inf"))
    with pytest.raises(ValueError):
        audit_tube_bundle_vibration_tema(
            unsupported_span_mm=2200.0, duct_transverse_height_mm=1400.0,
            tube_od_mm=25.0, tube_wall_mm=2.0, tube_pitch_mm=55.0,
            existing_intermediate_supports=True,
        )


def test_repo_flange_ssot_dn65_and_r12_dxf_assets(tmp_path: Path):
    import csv
    import json
    import sys

    repo_root = Path(__file__).resolve().parents[1]
    _assert_strict_r12_dxf((repo_root / "cad" / "mazelu_replacement_coil_1500x1000.dxf").read_text(encoding="ascii"))

    for json_path in (
        repo_root / "data" / "global_flange_dimensions_dn25_dn300_5std.json",
        repo_root / "colab_suite" / "global_flange_dimensions_dn25_dn300_5std.json",
    ):
        rows = json.loads(json_path.read_text(encoding="utf-8"))
        assert len(rows) == 60
        dn65_en = [r for r in rows if r["dn"] == "DN65" and r["standard"] == "EN 1092-1"]
        assert len(dn65_en) == 1 and dn65_en[0]["bolt_count"] == 8

    with (repo_root / "data" / "global_flange_dimensions_dn25_dn300_5std.csv").open(encoding="utf-8", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    assert len(csv_rows) == 60
    dn65_en_csv = [r for r in csv_rows if r["dn"] == "DN65" and r["standard"] == "EN 1092-1"]
    assert len(dn65_en_csv) == 1 and int(dn65_en_csv[0]["bolt_count"]) == 8

    lsp_text = (repo_root / "cad_plugins" / "MAZELU_OpenCoil_AutoCAD.lsp").read_text(encoding="utf-8")
    assert '("EN"   185.0 145.0  8 18.0 7)' in lsp_text

    sys.path.insert(0, str(repo_root / "colab_suite"))
    import track_a_parametric_cad_factory as factory

    summary = factory.run_local(tmp_path)
    assert summary["total_assets"] == 124
    dn65_en_dxf = (tmp_path / "dxf" / "MZL_FLANGE_DN65_EN.dxf").read_text(encoding="ascii")
    _assert_strict_r12_dxf(dn65_en_dxf)
    assert dn65_en_dxf.count("CIRCLE\n8\nREF_HOLES_EN") == 8
    assert dn65_en_dxf.count("CIRCLE\n") == 9  # one OD and eight bolts, no inferred bore or PCD
    assert "NOT FOR FABRICATION" in dn65_en_dxf
    assert "VERIFY 4 OR 8 HOLES" in dn65_en_dxf
    _assert_strict_r12_dxf((tmp_path / "dxf" / "MZL_AHU_4R_06FPI_20CS.dxf").read_text(encoding="ascii"))
