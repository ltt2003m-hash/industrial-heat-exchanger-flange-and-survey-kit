# -*- coding: utf-8 -*-
"""
DN100 多国法兰几何反查、互换冲突诊断与无图纸老旧换热器 4 组现场测绘校验模块。
严禁凭公称通径盲配国际法兰；美标严格写作 ANSI B16.5。
"""

from __future__ import annotations

from typing import Any

DN100_FLANGES: list[dict[str, Any]] = [
    {"code": "HG/T 20592 PN16", "od_mm": 220.0, "pcd_mm": 180.0, "bolt_count": 8, "bolt_hole_mm": 18.0, "facing": "RF / MFM / TG"},
    {"code": "EN 1092-1 PN16", "od_mm": 220.0, "pcd_mm": 180.0, "bolt_count": 8, "bolt_hole_mm": 18.0, "facing": "Type B1 (RF)"},
    {"code": "GOST 33259 PN16", "od_mm": 215.0, "pcd_mm": 180.0, "bolt_count": 8, "bolt_hole_mm": 18.0, "facing": "Type B (1) / E"},
    {"code": "GOST 33259 PN25", "od_mm": 230.0, "pcd_mm": 190.0, "bolt_count": 8, "bolt_hole_mm": 22.0, "facing": "Type B / C / E"},
    {"code": "ANSI B16.5 Class 150", "od_mm": 228.6, "pcd_mm": 190.5, "bolt_count": 8, "bolt_hole_mm": 19.1, "facing": "RF / FF"},
    {"code": "ANSI B16.5 Class 300", "od_mm": 254.0, "pcd_mm": 200.2, "bolt_count": 8, "bolt_hole_mm": 22.4, "facing": "RF / RTJ"},
    {"code": "JIS B2220 10K", "od_mm": 210.0, "pcd_mm": 175.0, "bolt_count": 8, "bolt_hole_mm": 19.0, "facing": "RF / FF"},
    {"code": "JIS B2220 20K", "od_mm": 225.0, "pcd_mm": 185.0, "bolt_count": 8, "bolt_hole_mm": 23.0, "facing": "RF / FF"},
]


def identify_dn100_flange(
    od_mm: float,
    pcd_mm: float,
    bolt_count: int = 8,
    bolt_hole_mm: float | None = None,
    tolerance_mm: float = 1.5,
) -> list[dict[str, Any]]:
    """根据现场实测 OD、PCD、螺栓孔数与（可选）孔径反查最可能的 DN100 法兰标准，按几何总误差由小到大排序。"""
    scored = []
    for f in DN100_FLANGES:
        if f["bolt_count"] != bolt_count:
            continue
        d_od = abs(f["od_mm"] - od_mm)
        d_pcd = abs(f["pcd_mm"] - pcd_mm)
        if d_od <= tolerance_mm and d_pcd <= tolerance_mm:
            if bolt_hole_mm is not None and abs(f["bolt_hole_mm"] - bolt_hole_mm) > tolerance_mm:
                continue
            err = d_od + d_pcd + (abs(f["bolt_hole_mm"] - bolt_hole_mm) if bolt_hole_mm is not None else 0.0)
            scored.append((err, f))
    scored.sort(key=lambda x: x[0])
    return [item[1] for item in scored]


def check_flange_pair_compatibility(std_a: str, std_b: str) -> dict[str, Any]:
    """核对两组 DN100 国际法兰的螺栓孔距与外径是否可直接配对。"""
    lookup = {f["code"].lower(): f for f in DN100_FLANGES}
    fa = lookup.get(std_a.strip().lower())
    fb = lookup.get(std_b.strip().lower())
    if not fa or not fb:
        raise ValueError(f"未知法兰代号，可选列表: {[f['code'] for f in DN100_FLANGES]}")
    pcd_diff = round(abs(fa["pcd_mm"] - fb["pcd_mm"]), 2)
    od_diff = round(abs(fa["od_mm"] - fb["od_mm"]), 2)
    hole_diff = round(abs(fa["bolt_hole_mm"] - fb["bolt_hole_mm"]), 2)
    bolt_pattern_match = (pcd_diff == 0.0 and fa["bolt_count"] == fb["bolt_count"] and hole_diff == 0.0)
    if bolt_pattern_match and od_diff == 0.0:
        verdict = "BOLT_CIRCLE_MATCH_VERIFY_FACING"
        note = "OD/PCD and bolt holes match; still verify raised-face height and gasket groove before assembly."
    elif bolt_pattern_match:
        verdict = "PCD_MATCH_BUT_OD_DIFFERS_VERIFY_FACING"
        note = f"Bolt circle matches (PCD {fa['pcd_mm']} mm), but OD differs by {od_diff} mm; check mating facing type."
    else:
        verdict = "NON_INTERCHANGEABLE"
        note = f"Incompatible: PCD differs by {pcd_diff} mm and hole dia differs by {hole_diff} mm. Do not pair by DN100 alone."
    return {
        "standard_a": fa["code"],
        "standard_b": fb["code"],
        "pcd_diff_mm": pcd_diff,
        "od_diff_mm": od_diff,
        "verdict": verdict,
        "note": note,
    }


def validate_field_survey(survey: dict[str, Any]) -> dict[str, Any]:
    """校验无图纸替换所需的 4 组核心现场实测字段是否完整。"""
    required = [
        "tube_medium",
        "finned_height_mm",
        "finned_length_mm",
        "casing_depth_mm",
        "handing",
        "flange_od_mm",
        "flange_pcd_mm",
        "bolt_spec",
        "facing_type",
    ]
    missing = [k for k in required if not survey.get(k)]
    return {
        "ready_for_approval_drawing": len(missing) == 0,
        "missing_fields": missing,
        "reference_sheet_en": "https://www.wxmzlkj.com/geo/coil-measurement-sheet.html",
        "reference_sheet_zh": "https://www.wxjnhr.com/geo/coil-measurement-zh.html",
    }
