# -*- coding: utf-8 -*-
"""Unified Shop-Floor & Thermal Engineering CLI (`python -m mazelu_hx_calc` / `mazelu-hx`)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional

from .advanced_audit import audit_finned_coil_core_mass, match_global_flange_dn25_dn300
from .shopfloor_production import (
    design_coil_circuiting_and_tubeside,
    evaluate_multi_acid_flue_gas_corrosion,
    generate_coil_approval_dxf_r12,
    generate_workshop_cutlist_and_bom,
    audit_tube_bundle_vibration_tema,
    design_archimedes_spiral_plate_hx,
    generate_spiral_plate_dxf_r12,
    rate_wet_or_dry_finned_coil,
)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mazelu-hx",
        description="MAZELU Heat Exchange Open-Source Shop-Floor Cut-List, Wet/Dry e-NTU Rating, 5-Std Flange & Acid Dew-Point CLI",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cut = sub.add_parser("cutlist", help="Generate Hudai shop-floor saw cut-list, U-bend DFM, fin sheet/strip BOM & hydrotest card")
    p_cut.add_argument("--length", type=float, default=1500.0)
    p_cut.add_argument("--height", type=float, default=1000.0)
    p_cut.add_argument("--rows", type=int, default=4)
    p_cut.add_argument("--pt", type=float, default=50.0)
    p_cut.add_argument("--od", type=float, default=15.88)
    p_cut.add_argument("--wall", type=float, default=1.2)
    p_cut.add_argument("--tmat", default="copper")
    p_cut.add_argument("--fod", type=float, default=38.0)
    p_cut.add_argument("--fp", type=float, default=2.54)
    p_cut.add_argument("--ft", type=float, default=0.25)
    p_cut.add_argument("--fmat", default="aluminum_fin")
    p_cut.add_argument("--bond", default="plate_collar")
    p_cut.add_argument("--flow", type=float, default=18.0)

    p_rate = sub.add_parser("rate", help="Rate wet dehumidifying or dry finned coil (Braun-Klein-Mitchell 1989 + Gnielinski + Briggs-Young)")
    p_rate.add_argument("--length", type=float, default=1200.0)
    p_rate.add_argument("--height", type=float, default=1000.0)
    p_rate.add_argument("--rows", type=int, default=6)
    p_rate.add_argument("--pt", type=float, default=38.1)
    p_rate.add_argument("--od", type=float, default=15.88)
    p_rate.add_argument("--wall", type=float, default=1.0)
    p_rate.add_argument("--tmat", default="copper")
    p_rate.add_argument("--fod", type=float, default=35.0)
    p_rate.add_argument("--fp", type=float, default=2.54)
    p_rate.add_argument("--ft", type=float, default=0.20)
    p_rate.add_argument("--fmat", default="aluminum_fin")
    p_rate.add_argument("--bond", default="plate_collar")
    p_rate.add_argument("--airflow", type=float, default=12000.0)
    p_rate.add_argument("--tair", type=float, default=32.0)
    p_rate.add_argument("--rh", type=float, default=60.0)
    p_rate.add_argument("--fluid", default="chilled_water")
    p_rate.add_argument("--ttube", type=float, default=7.0)
    p_rate.add_argument("--wflow", type=float, default=22.0)
    p_rate.add_argument("--glycol", type=float, default=0.0)

    p_acid = sub.add_parser("acid", help="Multi-acid (H2SO4 3-correlation + Kiang 1981 HCl) & coupled cold-end wall temperature check")
    p_acid.add_argument("--h2o", type=float, default=8.0)
    p_acid.add_argument("--so3", type=float, default=12.0)
    p_acid.add_argument("--hcl", type=float, default=0.0)
    p_acid.add_argument("--tgas", type=float, default=145.0)
    p_acid.add_argument("--tair", type=float, default=25.0)

    p_dxf = sub.add_parser("coil-dxf", help="Export 1:1 mm AutoCAD R12 (AC1009) 2D coil approval GA & tubesheet drilling DXF")
    p_dxf.add_argument("--a", type=float, default=1500.0)
    p_dxf.add_argument("--b", type=float, default=900.0)
    p_dxf.add_argument("--c", type=float, default=1580.0)
    p_dxf.add_argument("--d", type=float, default=980.0)
    p_dxf.add_argument("--depth", type=float, default=200.0)
    p_dxf.add_argument("--rows", type=int, default=4)
    p_dxf.add_argument("--od", type=float, default=15.88)
    p_dxf.add_argument("--fpi", type=float, default=8.0)
    p_dxf.add_argument("--handing", default="LH")
    p_dxf.add_argument("--out", required=True)

    p_sp = sub.add_parser("spiral", help="Archimedes spiral plate HX (MZL-SPHE) exact blank cut-length, stud-pins & Dean HTC/dP")
    p_sp.add_argument("--width", type=float, default=1000.0)
    p_sp.add_argument("--thk", type=float, default=4.0)
    p_sp.add_argument("--bgap", type=float, default=10.0)
    p_sp.add_argument("--core", type=float, default=219.0)
    p_sp.add_argument("--turns", type=float, default=14.0)
    p_sp.add_argument("--mat", default="ss316l")
    p_sp.add_argument("--hflow", type=float, default=28.0)
    p_sp.add_argument("--cflow", type=float, default=30.0)
    p_sp.add_argument("--dxf", default=None)

    p_vib = sub.add_parser("vibration", help="TEMA RCB-4.6 / Connors / Blevins crossflow tube vibration & acoustic baffle check")
    p_vib.add_argument("--span", type=float, default=2200.0)
    p_vib.add_argument("--duct", type=float, default=1400.0)
    p_vib.add_argument("--od", type=float, default=25.0)
    p_vib.add_argument("--wall", type=float, default=2.0)
    p_vib.add_argument("--pt", type=float, default=55.0)
    p_vib.add_argument("--vel", type=float, default=5.5)
    p_vib.add_argument("--mat", default="nd_steel_09crcusb")

    args = parser.parse_args(argv)
    if args.cmd == "cutlist":
        res = generate_workshop_cutlist_and_bom(
            finned_length_mm=args.length, finned_height_mm=args.height, rows=args.rows,
            tube_pitch_mm=args.pt, tube_od_mm=args.od, tube_wall_mm=args.wall,
            tube_material=args.tmat, fin_od_mm=args.fod, fin_pitch_mm=args.fp,
            fin_thickness_mm=args.ft, fin_material=args.fmat, fin_bond_method=args.bond,
            medium_flow_m3_h=args.flow,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "rate":
        res = rate_wet_or_dry_finned_coil(
            finned_length_mm=args.length, finned_height_mm=args.height, rows=args.rows,
            tube_pitch_mm=args.pt, tube_od_mm=args.od, tube_wall_mm=args.wall,
            tube_material=args.tmat, fin_od_mm=args.fod, fin_pitch_mm=args.fp,
            fin_thickness_mm=args.ft, fin_material=args.fmat, fin_bond_method=args.bond,
            airflow_m3_h=args.airflow, t_air_in_c=args.tair, rh_air_in_pct=args.rh,
            tube_fluid=args.fluid, t_tube_in_c=args.ttube, liquid_flow_m3_h=args.wflow,
            glycol_wt_pct=args.glycol,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "acid":
        res = evaluate_multi_acid_flue_gas_corrosion(
            h2o_vol_pct=args.h2o, so3_ppmv=args.so3, hcl_ppmv=args.hcl,
            flue_gas_cold_end_c=args.tgas, cooling_air_inlet_c=args.tair,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "coil-dxf":
        dxf = generate_coil_approval_dxf_r12(
            a_finned_length_mm=args.a, b_finned_height_mm=args.b,
            c_casing_length_mm=args.c, d_casing_height_mm=args.d,
            casing_depth_mm=args.depth, rows=args.rows, tube_od_mm=args.od,
            fpi=args.fpi, handing=args.handing,
            h_supply_x_mm=55.0, i_supply_y_mm=110.0,
            j_return_x_mm=55.0, k_return_y_mm=args.d - 110.0,
        )
        Path(args.out).write_text(dxf, encoding="ascii")
        print(json.dumps({"written": str(args.out), "bytes": len(dxf)}, indent=2))
        return 0
    if args.cmd == "spiral":
        res = design_archimedes_spiral_plate_hx(
            plate_width_h_mm=args.width, plate_thickness_mm=args.thk,
            hot_channel_gap_mm=args.bgap, cold_channel_gap_mm=args.bgap,
            core_pipe_od_mm=args.core, turns=args.turns, plate_material=args.mat,
            hot_flow_m3_h=args.hflow, cold_flow_m3_h=args.cflow,
        )
        if args.dxf:
            dxf_s = generate_spiral_plate_dxf_r12(
                core_pipe_od_mm=args.core, plate_thickness_mm=args.thk,
                hot_channel_gap_mm=args.bgap, cold_channel_gap_mm=args.bgap,
                turns=args.turns, plate_width_h_mm=args.width,
            )
            Path(args.dxf).write_text(dxf_s, encoding="ascii")
            res["dxf_exported"] = str(args.dxf)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "vibration":
        res = audit_tube_bundle_vibration_tema(
            unsupported_span_mm=args.span, duct_transverse_height_mm=args.duct,
            tube_od_mm=args.od, tube_wall_mm=args.wall, tube_pitch_mm=args.pt,
            tube_material=args.mat, crossflow_face_velocity_m_s=args.vel,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
