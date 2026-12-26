#!/usr/bin/env python3
"""
MAZELU Heat Exchange (玛泽路换热) — Track A 参数化工业 CAD 工厂 (630 CU / 本地零依赖双模)

支持双运行模式：
1. `--mode colab`：调用 `build123d` + `ezdxf` 生成完整 B-Rep 水密 `.STEP` + `.DXF R12` + `.STL`；
2. `--mode local`（默认，零第三方二进制依赖）：纯 Python stdlib 生成 >= 36 套工业参数化零件族
   （AHU 替换盘管 2/4/6/8 排 × 6-14 FPI、Split-Coil 分片盘管、ND 钢 09CrCuSb 常压冷端抽屉箱体、
   DN25-DN300 五国法兰），输出真实 AutoCAD R12 (AC1009) `.dxf` + 闭合流形二进制 `.stl` + `cad_catalog.json`/`.csv`。

合规边界：所有零件均面向常压/微正压（< 0.1 MPa）工业换热器及 EU PED Art. 4(3) SEP 替换芯体，
仅使用 5 类白名单材质（TP2 紫铜 / SUS304 / SUS316L / 20# 碳钢 / 09CrCuSb ND 钢 + 铝翅片）。
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import struct
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

BRAND_EN = "MAZELU Heat Exchange"
OFFICIAL_SITE = "https://www.wxjnhr.com/"
CONTACT_EMAIL = "sales@wxjnhr.com"

FLANGE_DATA_DEFAULT = (
    Path(__file__).resolve().parents[2]
    / "offsite_geo_v1"
    / "repos"
    / "thermal-engineering-mcp"
    / "data"
    / "global_flange_dimensions_dn25_dn300_5std.json"
)

ALLOY_SPECS: Dict[str, Dict[str, Any]] = {
    "TP2_Copper": {"label": "TP2 Copper", "density_kg_m3": 8960.0, "fin": "Aluminum_1100"},
    "SUS304": {"label": "SUS304", "density_kg_m3": 7930.0, "fin": "Aluminum_1100"},
    "SUS316L": {"label": "SUS316L", "density_kg_m3": 7980.0, "fin": "SUS316L"},
    "CarbonSteel_20": {"label": "Carbon Steel 20#", "density_kg_m3": 7850.0, "fin": "Aluminum_1100"},
    "ND_Steel_09CrCuSb": {"label": "09CrCuSb (ND Steel)", "density_kg_m3": 7850.0, "fin": "ND_Steel_09CrCuSb"},
}

Vec3 = Tuple[float, float, float]
Tri = Tuple[Vec3, Vec3, Vec3]


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(v: Vec3) -> Vec3:
    mag = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if mag <= 1e-12:
        return (0.0, 0.0, 1.0)
    return (v[0] / mag, v[1] / mag, v[2] / mag)


def make_box_triangles(
    x0: float, y0: float, z0: float, x1: float, y1: float, z1: float
) -> List[Tri]:
    """构造闭合流形长方体（12 个外法线一致的三角面片）。"""
    v000 = (x0, y0, z0)
    v100 = (x1, y0, z0)
    v110 = (x1, y1, z0)
    v010 = (x0, y1, z0)
    v001 = (x0, y0, z1)
    v101 = (x1, y0, z1)
    v111 = (x1, y1, z1)
    v011 = (x0, y1, z1)
    return [
        # 底面 (-Z)
        (v000, v110, v100), (v000, v010, v110),
        # 顶面 (+Z)
        (v001, v101, v111), (v001, v111, v011),
        # 前面 (-Y)
        (v000, v100, v101), (v000, v101, v001),
        # 后面 (+Y)
        (v010, v111, v110), (v010, v011, v111),
        # 左侧 (-X)
        (v000, v001, v011), (v000, v011, v010),
        # 右侧 (+X)
        (v100, v110, v111), (v100, v111, v101),
    ]


def make_cylinder_x_triangles(
    cx_y: float, cx_z: float, radius: float, x_start: float, x_end: float, segs: int = 16
) -> List[Tri]:
    """沿 X 轴生成闭合流形圆柱（用于盘管换热管束）。"""
    tris: List[Tri] = []
    p_left = (x_start, cx_y, cx_z)
    p_right = (x_end, cx_y, cx_z)
    ring_l: List[Vec3] = []
    ring_r: List[Vec3] = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        y = cx_y + radius * math.cos(ang)
        z = cx_z + radius * math.sin(ang)
        ring_l.append((x_start, y, z))
        ring_r.append((x_end, y, z))

    for i in range(segs):
        j = (i + 1) % segs
        # 左端盖 (-X)
        tris.append((p_left, ring_l[j], ring_l[i]))
        # 右端盖 (+X)
        tris.append((p_right, ring_r[i], ring_r[j]))
        # 侧面
        tris.append((ring_l[i], ring_l[j], ring_r[j]))
        tris.append((ring_l[i], ring_r[j], ring_r[i]))
    return tris


def make_annular_ring_z_triangles(
    r_inner: float, r_outer: float, z0: float, z1: float, segs: int = 48
) -> List[Tri]:
    """沿 Z 轴生成闭合流形空心圆环（用于五国法兰实体模型）。"""
    tris: List[Tri] = []
    in_b: List[Vec3] = []
    in_t: List[Vec3] = []
    out_b: List[Vec3] = []
    out_t: List[Vec3] = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        in_b.append((r_inner * ca, r_inner * sa, z0))
        in_t.append((r_inner * ca, r_inner * sa, z1))
        out_b.append((r_outer * ca, r_outer * sa, z0))
        out_t.append((r_outer * ca, r_outer * sa, z1))

    for i in range(segs):
        j = (i + 1) % segs
        # 顶面 (+Z)
        tris.append((in_t[i], out_t[i], out_t[j]))
        tris.append((in_t[i], out_t[j], in_t[j]))
        # 底面 (-Z)
        tris.append((in_b[i], out_b[j], out_b[i]))
        tris.append((in_b[i], in_b[j], out_b[j]))
        # 外壁
        tris.append((out_b[i], out_b[j], out_t[j]))
        tris.append((out_b[i], out_t[j], out_t[i]))
        # 内孔壁（法线朝内）
        tris.append((in_b[i], in_t[j], in_b[j]))
        tris.append((in_b[i], in_t[i], in_t[j]))
    return tris


def verify_stl_manifold_bytes(stl_bytes: bytes) -> Tuple[int, int]:
    """按 Binary STL 32-bit 浮点坐标校验流形拓扑，返回 (open_edges, non_manifold_edges)。"""
    from collections import Counter

    tri_n = struct.unpack("<I", stl_bytes[80:84])[0]
    undirected: Counter = Counter()
    for i in range(tri_n):
        off = 84 + i * 50 + 12
        vals = struct.unpack("<9f", stl_bytes[off : off + 36])
        v0 = (vals[0], vals[1], vals[2])
        v1 = (vals[3], vals[4], vals[5])
        v2 = (vals[6], vals[7], vals[8])
        for a, b in ((v0, v1), (v1, v2), (v2, v0)):
            edge = (a, b) if a <= b else (b, a)
            undirected[edge] += 1
    open_edges = sum(1 for c in undirected.values() if c == 1)
    non_manifold = sum(1 for c in undirected.values() if c != 2)
    return open_edges, non_manifold


def write_binary_stl(path: Path, triangles: Sequence[Tri], header_label: str) -> Dict[str, Any]:
    """写入标准 80 字节头 + 小端序 Binary STL，并强制校验零开放边与零非流形边。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    header_bytes = f"{header_label[:70]} | {BRAND_EN}".encode("ascii", errors="ignore")[:80].ljust(80, b" ")
    buf = bytearray(header_bytes)
    buf.extend(struct.pack("<I", len(triangles)))
    for v0, v1, v2 in triangles:
        n = _norm(_cross(_sub(v1, v0), _sub(v2, v0)))
        buf.extend(struct.pack("<12fH", n[0], n[1], n[2], *v0, *v1, *v2, 0))
    raw = bytes(buf)
    open_e, non_m = verify_stl_manifold_bytes(raw)
    if open_e != 0 or non_m != 0:
        raise ValueError(f"Non-manifold STL detected for {header_label}: open={open_e}, non_manifold={non_m}")
    path.write_bytes(raw)
    return {"stl_triangles": len(triangles), "stl_bytes": path.stat().st_size, "non_manifold_edges": non_m}


def _dxf_line(x1: float, y1: float, x2: float, y2: float, layer: str, color: int) -> List[str]:
    return [
        "0", "LINE", "8", layer, "62", str(color),
        "10", f"{x1:.4f}", "20", f"{y1:.4f}", "30", "0.0",
        "11", f"{x2:.4f}", "21", f"{y2:.4f}", "31", "0.0",
    ]


def _dxf_circle(cx: float, cy: float, r: float, layer: str, color: int) -> List[str]:
    return [
        "0", "CIRCLE", "8", layer, "62", str(color),
        "10", f"{cx:.4f}", "20", f"{cy:.4f}", "30", "0.0", "40", f"{r:.4f}",
    ]


def _dxf_rect(x0: float, y0: float, x1: float, y1: float, layer: str, color: int) -> List[str]:
    out: List[str] = []
    out.extend(_dxf_line(x0, y0, x1, y0, layer, color))
    out.extend(_dxf_line(x1, y0, x1, y1, layer, color))
    out.extend(_dxf_line(x1, y1, x0, y1, layer, color))
    out.extend(_dxf_line(x0, y1, x0, y0, layer, color))
    return out


def _dxf_text(x: float, y: float, height: float, text: str, layer: str, color: int) -> List[str]:
    safe = text.replace("\n", " ").replace("\r", " ").encode("ascii", errors="replace").decode("ascii")
    return [
        "0", "TEXT", "8", layer, "62", str(color),
        "10", f"{x:.4f}", "20", f"{y:.4f}", "30", "0.0",
        "40", f"{height:.4f}", "1", safe,
    ]


def _extract_dxf_layers_and_extents(entities: Sequence[str]) -> Tuple[List[Tuple[str, int, str]], Tuple[float, float], Tuple[float, float]]:
    """从实体组码序列中提取图层清单及二维包围盒 ($EXTMIN / $EXTMAX)。"""
    layer_colors: Dict[str, int] = {"0": 7}
    xs: List[float] = []
    ys: List[float] = []

    i = 0
    n = len(entities)
    while i + 1 < n:
        code = str(entities[i]).strip()
        val = str(entities[i + 1]).strip()
        if code == "0":
            etype = val.upper()
            cur_layer = "0"
            cur_color = 7
            x1 = y1 = x2 = y2 = rad = th = None
            j = i + 2
            while j + 1 < n and str(entities[j]).strip() != "0":
                gc = str(entities[j]).strip()
                gv = str(entities[j + 1]).strip()
                if gc == "8":
                    cur_layer = gv or "0"
                elif gc == "62":
                    try:
                        cur_color = int(gv)
                    except ValueError:
                        pass
                elif gc == "10":
                    x1 = float(gv)
                elif gc == "20":
                    y1 = float(gv)
                elif gc == "11":
                    x2 = float(gv)
                elif gc == "21":
                    y2 = float(gv)
                elif gc == "40":
                    if etype == "CIRCLE":
                        rad = float(gv)
                    elif etype == "TEXT":
                        th = float(gv)
                j += 2
            if cur_layer not in layer_colors:
                layer_colors[cur_layer] = cur_color
            if x1 is not None and y1 is not None:
                if etype == "CIRCLE" and rad is not None:
                    xs.extend([x1 - rad, x1 + rad])
                    ys.extend([y1 - rad, y1 + rad])
                elif etype == "TEXT" and th is not None:
                    xs.append(x1)
                    ys.extend([y1, y1 + th])
                else:
                    xs.append(x1)
                    ys.append(y1)
            if x2 is not None and y2 is not None:
                xs.append(x2)
                ys.append(y2)
            i = j
        else:
            i += 2

    if not xs or not ys:
        ext_min, ext_max = (0.0, 0.0), (100.0, 100.0)
    else:
        ext_min = (min(xs) - 10.0, min(ys) - 10.0)
        ext_max = (max(xs) + 10.0, max(ys) + 10.0)

    layers = [
        (lname, lcol, "DASHDOT" if lname in ("CENTERLINES", "CENTER") else "CONTINUOUS")
        for lname, lcol in layer_colors.items()
    ]
    return layers, ext_min, ext_max


def write_r12_dxf(path: Path, entities: Sequence[str]) -> Dict[str, Any]:
    """写入严格符合 AutoCAD R12 (AC1009) 语法规范的 1:1 毫米级纯 ASCII 2D DXF。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    layers, ext_min, ext_max = _extract_dxf_layers_and_extents(entities)
    lines = [
        "0", "SECTION",
        "2", "HEADER",
        "9", "$ACADVER", "1", "AC1009",
        "9", "$MEASUREMENT", "70", "1",
        "9", "$LUNITS", "70", "2",
        "9", "$EXTMIN", "10", f"{ext_min[0]:.3f}", "20", f"{ext_min[1]:.3f}", "30", "0.0",
        "9", "$EXTMAX", "10", f"{ext_max[0]:.3f}", "20", f"{ext_max[1]:.3f}", "30", "0.0",
        "0", "ENDSEC",
        "0", "SECTION",
        "2", "TABLES",
        "0", "TABLE", "2", "LTYPE", "70", "2",
        "0", "LTYPE", "2", "CONTINUOUS", "70", "0", "3", "Solid line", "72", "65", "73", "0", "40", "0.0",
        "0", "LTYPE", "2", "DASHDOT", "70", "0", "3", "Center line", "72", "65", "73", "4", "40", "18.0",
        "49", "10.0", "49", "-3.0", "49", "2.0", "49", "-3.0",
        "0", "ENDTAB",
        "0", "TABLE", "2", "LAYER", "70", str(len(layers)),
    ]
    for lname, lcol, ltype in layers:
        lines.extend(["0", "LAYER", "2", lname, "70", "0", "62", str(lcol), "6", ltype])
    lines.extend([
        "0", "ENDTAB",
        "0", "ENDSEC",
        "0", "SECTION",
        "2", "BLOCKS",
        "0", "ENDSEC",
        "0", "SECTION",
        "2", "ENTITIES",
        *entities,
        "0", "ENDSEC",
        "0", "EOF",
    ])
    content = "\n".join(lines) + "\n"
    path.write_bytes(content.encode("ascii"))
    return {"dxf_bytes": path.stat().st_size}


def build_coil_catalog_specs() -> List[Dict[str, Any]]:
    """构造 32 款 AHU 盘管 + 10 款 Split-Coil 分片盘管 + 10 款 ND 钢冷端抽屉箱体（共 52 套热工芯体）。"""
    specs: List[Dict[str, Any]] = []

    # 32 款 AHU 替换盘管：覆盖 2/4/6/8/10 排 × 6/8/10/12/14 FPI 与四种白名单材质
    ahu_matrix = [
        ("AHU_2R_06FPI_CU", 900.0, 500.0, 120.0, 2, 6, 15.88, 0.8, "TP2_Copper", "HVAC Chilled Water / Anti-Lint Pre-Coil"),
        ("AHU_2R_08FPI_CU", 1000.0, 600.0, 120.0, 2, 8, 15.88, 0.8, "TP2_Copper", "Commercial AHU Chilled Water"),
        ("AHU_2R_10FPI_304", 1100.0, 600.0, 130.0, 2, 10, 15.88, 1.0, "SUS304", "Industrial Steam Pre-Heater"),
        ("AHU_2R_12FPI_316L", 1200.0, 700.0, 130.0, 2, 12, 15.88, 1.0, "SUS316L", "Coastal Salt-Mist Fresh Air Coil"),
        ("AHU_2R_06FPI_20CS", 1000.0, 550.0, 130.0, 2, 6, 19.05, 1.5, "CarbonSteel_20", "Low-Pressure Hot Air Pre-Heater"),
        ("AHU_2R_10FPI_CU", 850.0, 450.0, 120.0, 2, 10, 12.70, 0.8, "TP2_Copper", "Compact Fan-Coil Chilled Water"),
        ("AHU_2R_14FPI_CU", 950.0, 500.0, 120.0, 2, 14, 9.52, 0.6, "TP2_Copper", "Cleanroom High-Fin-Density Cooling"),
        ("AHU_2R_08FPI_316L", 1300.0, 700.0, 130.0, 2, 8, 15.88, 1.2, "SUS316L", "Marine Ventilation Steam Pre-Heater"),
        ("AHU_4R_06FPI_20CS", 1200.0, 600.0, 220.0, 4, 6, 19.05, 1.5, "CarbonSteel_20", "Laundry Dryer Anti-Lint Steam Coil"),
        ("AHU_4R_08FPI_CU", 1400.0, 750.0, 220.0, 4, 8, 15.88, 0.9, "TP2_Copper", "Industrial AHU Hot Water Coil"),
        ("AHU_4R_10FPI_304", 1500.0, 800.0, 220.0, 4, 10, 15.88, 1.2, "SUS304", "Food Washdown Air Heating Coil"),
        ("AHU_4R_12FPI_316L", 1600.0, 900.0, 220.0, 4, 12, 15.88, 1.2, "SUS316L", "Marine / Offshore AHU Replacement"),
        ("AHU_4R_06FPI_304", 1350.0, 700.0, 220.0, 4, 6, 15.88, 1.2, "SUS304", "Textile Stenter Anti-Lint Steam Heater"),
        ("AHU_4R_12FPI_CU", 1250.0, 650.0, 210.0, 4, 12, 12.70, 0.8, "TP2_Copper", "Hospital Fresh-Air Surface Cooler"),
        ("AHU_4R_14FPI_CU", 1100.0, 600.0, 210.0, 4, 14, 12.70, 0.8, "TP2_Copper", "Data Center CRAH Chilled Water Coil"),
        ("AHU_4R_08FPI_20CS", 1500.0, 850.0, 230.0, 4, 8, 19.05, 1.5, "CarbonSteel_20", "Industrial Timber Kiln Steam Coil"),
        ("AHU_6R_08FPI_CU", 1500.0, 850.0, 310.0, 6, 8, 15.88, 0.9, "TP2_Copper", "High-Delta-T Surface Air Cooler"),
        ("AHU_6R_10FPI_304", 1600.0, 900.0, 310.0, 6, 10, 15.88, 1.2, "SUS304", "Process Drying Dehumidifier Coil"),
        ("AHU_6R_12FPI_316L", 1800.0, 1000.0, 310.0, 6, 12, 15.88, 1.2, "SUS316L", "Pharmaceutical Cleanroom Cooling Coil"),
        ("AHU_6R_14FPI_CU", 1400.0, 800.0, 300.0, 6, 14, 12.70, 0.8, "TP2_Copper", "Clean-Air High-Efficiency Surface Cooler"),
        ("AHU_6R_06FPI_20CS", 1700.0, 950.0, 320.0, 6, 6, 21.30, 2.0, "CarbonSteel_20", "Heavy Fiber Drying Steam Heater"),
        ("AHU_6R_08FPI_316L", 1650.0, 900.0, 310.0, 6, 8, 15.88, 1.2, "SUS316L", "Coastal Chemical Plant Cooling Coil"),
        ("AHU_6R_12FPI_304", 1450.0, 800.0, 310.0, 6, 12, 15.88, 1.0, "SUS304", "Beverage Plant Process Air Chiller"),
        ("AHU_6R_10FPI_CU", 1300.0, 750.0, 300.0, 6, 10, 12.70, 0.8, "TP2_Copper", "Commercial Mall AHU Replacement"),
        ("AHU_8R_06FPI_20CS", 1800.0, 1000.0, 400.0, 8, 6, 21.30, 2.0, "CarbonSteel_20", "Heavy Industrial Thermal-Oil Air Heater"),
        ("AHU_8R_08FPI_304", 2000.0, 1100.0, 400.0, 8, 8, 15.88, 1.2, "SUS304", "High-Capacity Steam Air Heater"),
        ("AHU_8R_10FPI_316L", 2000.0, 1200.0, 400.0, 8, 10, 15.88, 1.2, "SUS316L", "Coastal Chemical Exhaust Heat Recovery"),
        ("AHU_8R_14FPI_CU", 1600.0, 950.0, 380.0, 8, 14, 12.70, 0.8, "TP2_Copper", "Deep-Cooling Chilled Water Surface Cooler"),
        ("AHU_8R_12FPI_CU", 1750.0, 1000.0, 380.0, 8, 12, 15.88, 0.9, "TP2_Copper", "Sub-Cooling Dehumidification Surface Cooler"),
        ("AHU_8R_08FPI_316L", 1900.0, 1050.0, 400.0, 8, 8, 15.88, 1.2, "SUS316L", "Salt-Spray Offshore Air Handling Cooler"),
        ("AHU_10R_08FPI_CU", 2100.0, 1200.0, 480.0, 10, 8, 15.88, 0.9, "TP2_Copper", "Deep-Dehumidification 10-Row Chilled Coil"),
        ("AHU_10R_06FPI_304", 2200.0, 1250.0, 490.0, 10, 6, 19.05, 1.2, "SUS304", "High-Delta-T Industrial Air Heat Recovery"),
    ]
    for code, a_mm, b_mm, c_mm, rows, fpi, od_mm, wt_mm, alloy, duty in ahu_matrix:
        specs.append({
            "part_id": f"MZL_{code}",
            "family": "AHU_Replacement_Coil",
            "length_a_mm": a_mm,
            "height_b_mm": b_mm,
            "depth_c_mm": c_mm,
            "rows": rows,
            "fpi": fpi,
            "tube_od_mm": od_mm,
            "tube_wall_mm": wt_mm,
            "alloy": alloy,
            "duty": duty,
            "split_sections": 1,
        })

    # 10 款 Split-Coil 分片盘管（电梯井/狭小机房吊装拆分设计）
    split_matrix = [
        ("SPLIT_2SEC_4R_08FPI_CU", 1800.0, 1200.0, 220.0, 4, 8, 15.88, 0.9, "TP2_Copper", 2),
        ("SPLIT_2SEC_6R_10FPI_316L", 2200.0, 1400.0, 310.0, 6, 10, 15.88, 1.2, "SUS316L", 2),
        ("SPLIT_3SEC_6R_08FPI_304", 2400.0, 1650.0, 310.0, 6, 8, 15.88, 1.2, "SUS304", 3),
        ("SPLIT_3SEC_8R_10FPI_CU", 2500.0, 1800.0, 390.0, 8, 10, 15.88, 0.9, "TP2_Copper", 3),
        ("SPLIT_2SEC_4R_12FPI_CU", 1600.0, 1100.0, 210.0, 4, 12, 12.70, 0.8, "TP2_Copper", 2),
        ("SPLIT_2SEC_6R_08FPI_304", 2000.0, 1300.0, 310.0, 6, 8, 15.88, 1.2, "SUS304", 2),
        ("SPLIT_3SEC_4R_06FPI_20CS", 2300.0, 1500.0, 220.0, 4, 6, 19.05, 1.5, "CarbonSteel_20", 3),
        ("SPLIT_3SEC_8R_12FPI_316L", 2600.0, 1750.0, 400.0, 8, 12, 15.88, 1.2, "SUS316L", 3),
        ("SPLIT_4SEC_6R_10FPI_CU", 2800.0, 2000.0, 310.0, 6, 10, 15.88, 0.9, "TP2_Copper", 4),
        ("SPLIT_4SEC_8R_08FPI_304", 3000.0, 2200.0, 400.0, 8, 8, 15.88, 1.2, "SUS304", 4),
    ]
    for code, a_mm, b_mm, c_mm, rows, fpi, od_mm, wt_mm, alloy, sections in split_matrix:
        specs.append({
            "part_id": f"MZL_{code}",
            "family": "Split_Coil_Module",
            "length_a_mm": a_mm,
            "height_b_mm": b_mm,
            "depth_c_mm": c_mm,
            "rows": rows,
            "fpi": fpi,
            "tube_od_mm": od_mm,
            "tube_wall_mm": wt_mm,
            "alloy": alloy,
            "duty": f"{sections}-Piece Split Retrofit Coil for Elevator/Corridor Access",
            "split_sections": sections,
        })

    # 10 款 09CrCuSb ND 钢常压冷端抽屉式烟气空预器箱体（< 0.1 MPa）
    nd_matrix = [
        ("ND_DRAWER_4R_06FPI_1200", 1200.0, 800.0, 260.0, 4, 6, 25.0, 2.5),
        ("ND_DRAWER_6R_06FPI_1500", 1500.0, 1000.0, 360.0, 6, 6, 25.0, 2.5),
        ("ND_DRAWER_6R_08FPI_1800", 1800.0, 1100.0, 360.0, 6, 8, 25.0, 2.5),
        ("ND_DRAWER_8R_06FPI_2000", 2000.0, 1200.0, 460.0, 8, 6, 25.0, 2.5),
        ("ND_DRAWER_4R_05FPI_1000", 1000.0, 700.0, 260.0, 4, 5, 25.0, 2.5),
        ("ND_DRAWER_4R_08FPI_1400", 1400.0, 900.0, 260.0, 4, 8, 25.0, 2.5),
        ("ND_DRAWER_6R_05FPI_1600", 1600.0, 1050.0, 360.0, 6, 5, 32.0, 3.0),
        ("ND_DRAWER_8R_08FPI_2200", 2200.0, 1300.0, 460.0, 8, 8, 25.0, 2.5),
        ("ND_DRAWER_10R_06FPI_2400", 2400.0, 1400.0, 560.0, 10, 6, 25.0, 2.5),
        ("ND_DRAWER_10R_05FPI_2000", 2000.0, 1350.0, 560.0, 10, 5, 32.0, 3.0),
    ]
    for code, a_mm, b_mm, c_mm, rows, fpi, od_mm, wt_mm in nd_matrix:
        specs.append({
            "part_id": f"MZL_{code}",
            "family": "ND_Steel_Drawer_Module",
            "length_a_mm": a_mm,
            "height_b_mm": b_mm,
            "depth_c_mm": c_mm,
            "rows": rows,
            "fpi": fpi,
            "tube_od_mm": od_mm,
            "tube_wall_mm": wt_mm,
            "alloy": "ND_Steel_09CrCuSb",
            "duty": "Atmospheric (<0.1 MPa) Sulfur Flue-Gas Cold-End Slide-Out Drawer",
            "split_sections": 1,
        })

    return specs


def generate_coil_or_drawer_local(spec: Dict[str, Any], out_dir: Path) -> Dict[str, Any]:
    """纯 Python stdlib 生成单款盘管/分片盘管/ND 钢抽屉箱体的 2D DXF + 水密 Binary STL。"""
    part_id = spec["part_id"]
    a_mm = float(spec["length_a_mm"])
    b_mm = float(spec["height_b_mm"])
    c_mm = float(spec["depth_c_mm"])
    rows = int(spec["rows"])
    fpi = int(spec["fpi"])
    od_mm = float(spec["tube_od_mm"])
    wt_mm = float(spec["tube_wall_mm"])
    sections = int(spec.get("split_sections", 1))

    tube_pitch_y = max(od_mm * 1.9, 38.0)
    tubes_per_row = max(4, int((b_mm - 70.0) / tube_pitch_y) + 1)
    # 若为分片盘管，按节均匀拆段
    sec_h = b_mm / sections
    tubes_per_sec_row = max(2, tubes_per_row // sections)

    pitch_x = (c_mm - 60.0) / max(1, rows - 1) if rows > 1 else 0.0
    centers_yz: List[Tuple[float, float]] = []
    for s in range(sections):
        y_base = -b_mm / 2.0 + s * sec_h
        for r in range(rows):
            z = -c_mm / 2.0 + 30.0 + r * pitch_x
            local_pitch_y = (sec_h - 60.0) / max(1, tubes_per_sec_row - 1)
            for t in range(tubes_per_sec_row):
                y = y_base + 30.0 + t * local_pitch_y
                centers_yz.append((y, z))

    # 1. 生成 2D DXF（正面视图 + 端板管孔阵列 + 接管中心示意）
    dxf_entities: List[str] = []
    # 主正面轮廓（X=0..A, Y=-B/2..B/2）
    dxf_entities.extend(_dxf_rect(0.0, -b_mm / 2.0, a_mm, b_mm / 2.0, "CASING_FRONT", 7))
    # 中心线
    dxf_entities.extend(_dxf_line(-30.0, 0.0, a_mm + 30.0, 0.0, "CENTERLINES", 8))
    # 分片分隔线
    for s in range(1, sections):
        sy = -b_mm / 2.0 + s * sec_h
        dxf_entities.extend(_dxf_line(0.0, sy, a_mm, sy, "SPLIT_FLANGE", 3))
    # 端板剖面图放置在右侧 X = A + 180 处（Z 对齐横轴, Y 对齐纵轴）
    ox = a_mm + 180.0 + c_mm / 2.0
    dxf_entities.extend(_dxf_rect(ox - c_mm / 2.0, -b_mm / 2.0, ox + c_mm / 2.0, b_mm / 2.0, "TUBESHEET", 5))
    for cy, cz in centers_yz:
        dxf_entities.extend(_dxf_circle(ox + cz, cy, od_mm / 2.0 + 0.15, "TUBE_HOLES", 1))
    # 接管示位（非镜像参考原点 O(0,0) 在左下角）
    dxf_entities.extend(_dxf_circle(-45.0, -b_mm / 2.0 + 90.0, 25.0, "NOZZLES", 30))
    dxf_entities.extend(_dxf_circle(-45.0, b_mm / 2.0 - 90.0, 25.0, "NOZZLES", 30))
    dxf_entities.extend(
        _dxf_text(
            0.0,
            -b_mm / 2.0 - 75.0,
            18.0,
            f"{part_id} | {a_mm:g}x{b_mm:g}x{c_mm:g}mm | {rows}R {fpi}FPI | {ALLOY_SPECS[spec['alloy']]['label']} | {BRAND_EN} ({OFFICIAL_SITE})",
            "ANNOTATIONS",
            7,
        )
    )

    dxf_path = out_dir / "dxf" / f"{part_id}.dxf"
    dxf_meta = write_r12_dxf(dxf_path, dxf_entities)

    # 2. 生成水密 3D Binary STL（独立闭合子壳间留 0.2 mm 工程装配间隙，保证全边度 == 2、零非流形边）
    tris: List[Tri] = []
    sheet_thk = 3.0
    gap = 0.2
    # 左/右端管板
    tris.extend(make_box_triangles(0.0, -b_mm / 2.0, -c_mm / 2.0, sheet_thk, b_mm / 2.0, c_mm / 2.0))
    tris.extend(make_box_triangles(a_mm - sheet_thk, -b_mm / 2.0, -c_mm / 2.0, a_mm, b_mm / 2.0, c_mm / 2.0))
    # 上/下框架护板（或抽屉滑轨框）：与端板及外边缘保持 0.2 mm 装配间隙避免共边度=4
    frame_thk = 2.5 if spec["family"] != "ND_Steel_Drawer_Module" else 4.0
    x_in0 = sheet_thk + gap
    x_in1 = a_mm - sheet_thk - gap
    z_in0 = -c_mm / 2.0 + gap
    z_in1 = c_mm / 2.0 - gap
    tris.extend(make_box_triangles(x_in0, b_mm / 2.0 - frame_thk, z_in0, x_in1, b_mm / 2.0, z_in1))
    tris.extend(make_box_triangles(x_in0, -b_mm / 2.0, z_in0, x_in1, -b_mm / 2.0 + frame_thk, z_in1))
    # 分片中间法兰隔板
    for s in range(1, sections):
        sy = -b_mm / 2.0 + s * sec_h
        tris.extend(make_box_triangles(x_in0, sy - 2.0, z_in0, x_in1, sy + 2.0, z_in1))
    # 换热管束（12 边形闭环柱体，两端留 0.2 mm 装配间隙）
    for cy, cz in centers_yz:
        tris.extend(make_cylinder_x_triangles(cy, cz, od_mm / 2.0, x_in0, x_in1, segs=12))

    stl_path = out_dir / "stl" / f"{part_id}.stl"
    stl_meta = write_binary_stl(stl_path, tris, part_id)

    # 理论裸管金属重量估算（仅物理净重，不含任何价格公式）
    total_tubes = len(centers_yz)
    cross_m2 = math.pi * ((od_mm / 1000.0) ** 2 - ((od_mm - 2.0 * wt_mm) / 1000.0) ** 2) / 4.0
    tube_mass_kg = round(cross_m2 * (a_mm / 1000.0) * total_tubes * ALLOY_SPECS[spec["alloy"]]["density_kg_m3"], 2)

    return {
        "part_id": part_id,
        "family": spec["family"],
        "alloy": ALLOY_SPECS[spec["alloy"]]["label"],
        "fin_material": ALLOY_SPECS[spec["alloy"]]["fin"],
        "envelope_mm": f"{a_mm:g}x{b_mm:g}x{c_mm:g}",
        "rows": rows,
        "fpi": fpi,
        "fin_pitch_mm": round(25.4 / fpi, 2),
        "tube_count": total_tubes,
        "bare_tube_mass_kg": tube_mass_kg,
        "regulatory_scope": "Atmospheric (<0.1 MPa) / EU PED Art. 4(3) SEP",
        "dxf_path": str(dxf_path.relative_to(out_dir)).replace("\\", "/"),
        "stl_path": str(stl_path.relative_to(out_dir)).replace("\\", "/"),
        "step_recipe": {
            "kind": "coil_or_drawer_core",
            "length_a_mm": a_mm,
            "height_b_mm": b_mm,
            "depth_c_mm": c_mm,
            "rows": rows,
            "fpi": fpi,
            "tube_od_mm": od_mm,
            "tube_wall_mm": wt_mm,
            "split_sections": sections,
            "alloy": ALLOY_SPECS[spec["alloy"]]["label"],
        },
        **dxf_meta,
        **stl_meta,
    }


def _load_flange_rows() -> List[Dict[str, Any]]:
    local_json = Path(__file__).resolve().parent / "global_flange_dimensions_dn25_dn300_5std.json"
    if local_json.exists():
        return json.loads(local_json.read_text(encoding="utf-8"))
    repo_data_json = Path(__file__).resolve().parents[1] / "data" / "global_flange_dimensions_dn25_dn300_5std.json"
    if repo_data_json.exists():
        return json.loads(repo_data_json.read_text(encoding="utf-8"))
    if FLANGE_DATA_DEFAULT.exists():
        return json.loads(FLANGE_DATA_DEFAULT.read_text(encoding="utf-8"))
    return [
        {"dn_mm": 100, "standard": "HG/T 20592-2009", "pressure_class": "PN16", "od_mm": 220.0, "pcd_mm": 180.0, "bolt_count": 8, "bolt_hole_mm": 18.0},
        {"dn_mm": 100, "standard": "EN 1092-1", "pressure_class": "PN16", "od_mm": 220.0, "pcd_mm": 180.0, "bolt_count": 8, "bolt_hole_mm": 18.0},
        {"dn_mm": 100, "standard": "ANSI/ASME B16.5", "pressure_class": "Class 150", "od_mm": 228.6, "pcd_mm": 190.5, "bolt_count": 8, "bolt_hole_mm": 19.1},
        {"dn_mm": 100, "standard": "JIS B2220", "pressure_class": "10K", "od_mm": 210.0, "pcd_mm": 175.0, "bolt_count": 8, "bolt_hole_mm": 19.0},
        {"dn_mm": 100, "standard": "GOST 33259-2015", "pressure_class": "PN16 (Row 1)", "od_mm": 215.0, "pcd_mm": 180.0, "bolt_count": 8, "bolt_hole_mm": 18.0},
    ]


def generate_flanges_local(out_dir: Path) -> List[Dict[str, Any]]:
    """从热工 MCP 五国法兰基线数据生成全量 72 套（12 口径 DN25..DN300 五标叠加 + 60 套单标准件）DXF + STL。"""
    all_rows = _load_flange_rows()

    target_dns = sorted({int(r["dn_mm"]) for r in all_rows})
    color_map = {"HG": 5, "EN": 7, "ANSI": 30, "JIS": 3, "GOST": 1}
    results: List[Dict[str, Any]] = []

    def emit_flange(part_id: str, dn_mm: int, recs: List[Dict[str, Any]], label_std: str) -> None:
        max_od = max(float(r["od_mm"]) for r in recs)
        ext = max_od * 0.62
        entities: List[str] = [
            *_dxf_line(-ext, 0.0, ext, 0.0, "CENTERLINES", 8),
            *_dxf_line(0.0, -ext, 0.0, ext, "CENTERLINES", 8),
            *_dxf_circle(0.0, 0.0, dn_mm / 2.0, "NOMINAL_BORE", 8),
        ]
        for rec in recs:
            std_key = next((k for k in color_map if k in rec["standard"].upper()), "EN")
            col = color_map[std_key]
            od = float(rec["od_mm"])
            pcd = float(rec["pcd_mm"])
            n = int(rec["bolt_count"])
            hd = float(rec["bolt_hole_mm"])
            entities.extend(_dxf_circle(0.0, 0.0, od / 2.0, f"FLANGE_{std_key}_OD", col))
            entities.extend(_dxf_circle(0.0, 0.0, pcd / 2.0, f"FLANGE_{std_key}_PCD", col))
            for k in range(n):
                ang = (2.0 * math.pi * k / n) + (math.pi / n)
                entities.extend(_dxf_circle((pcd / 2.0) * math.cos(ang), (pcd / 2.0) * math.sin(ang), hd / 2.0, f"FLANGE_{std_key}_HOLES", col))

        entities.extend(
            _dxf_text(
                -max_od * 0.55,
                -max_od * 0.68,
                max(4.5, max_od * 0.025),
                f"DN{dn_mm} {label_std} 1:1 mm | {BRAND_EN} | {OFFICIAL_SITE}",
                "ANNOTATIONS",
                7,
            )
        )
        dxf_path = out_dir / "dxf" / f"{part_id}.dxf"
        dxf_meta = write_r12_dxf(dxf_path, entities)

        prim = recs[0]
        thk = max(14.0, min(32.0, 12.0 + dn_mm * 0.06))
        tris = make_annular_ring_z_triangles(dn_mm / 2.0, float(prim["od_mm"]) / 2.0, 0.0, thk, segs=48)
        stl_path = out_dir / "stl" / f"{part_id}.stl"
        stl_meta = write_binary_stl(stl_path, tris, part_id)

        results.append({
            "part_id": part_id,
            "family": "Five_Standard_Flange",
            "alloy": "SUS304 / SUS316L / Carbon Steel 20#",
            "fin_material": "N/A",
            "envelope_mm": f"OD {prim['od_mm']} x {thk:g} (DN{dn_mm})",
            "rows": 0,
            "fpi": 0,
            "fin_pitch_mm": 0.0,
            "tube_count": int(prim["bolt_count"]),
            "bare_tube_mass_kg": 0.0,
            "regulatory_scope": "EU PED Art. 4(3) SEP / Atmospheric (<0.1 MPa) Nozzle Interface",
            "dxf_path": str(dxf_path.relative_to(out_dir)).replace("\\", "/"),
            "stl_path": str(stl_path.relative_to(out_dir)).replace("\\", "/"),
            "step_recipe": {
                "kind": "flange_ring",
                "dn_mm": dn_mm,
                "od_mm": float(prim["od_mm"]),
                "pcd_mm": float(prim["pcd_mm"]),
                "bolt_count": int(prim["bolt_count"]),
                "bolt_hole_mm": float(prim["bolt_hole_mm"]),
                "thickness_mm": round(thk, 2),
                "standard": label_std,
            },
            **dxf_meta,
            **stl_meta,
        })

    # 12 套 DN25-DN300 五国叠加校对图
    for dn in target_dns:
        recs = [r for r in all_rows if int(r["dn_mm"]) == dn]
        if recs:
            emit_flange(f"MZL_FLANGE_DN{dn}_ALL5_OVERLAY", dn, recs, "5-STD OVERLAY")

    # 60 套 DN25-DN300 五国单标准独立零件
    for dn in target_dns:
        recs = [r for r in all_rows if int(r["dn_mm"]) == dn]
        for rec in recs:
            tag = next((k for k in color_map if k in rec["standard"].upper()), "STD")
            emit_flange(f"MZL_FLANGE_DN{dn}_{tag}", dn, [rec], f"{rec['standard']} {rec.get('pressure_class', '')}".strip())

    return results


def run_colab_build123d(out_dir: Path) -> Dict[str, Any]:
    """Google Colab L4/A100 模式：使用 build123d + ezdxf (AC1009 R12) 导出 >= 124 套水密 B-Rep .STEP + .DXF + .STL + cad_catalog.json/.csv。"""
    import hashlib
    import sys

    try:
        import build123d  # type: ignore
        from build123d import (  # type: ignore
            BuildPart,
            BuildSketch,
            Circle,
            Locations,
            Mode,
            Plane,
            Rectangle,
            export_step,
            export_stl,
            extrude,
        )
        import ezdxf  # type: ignore
    except Exception as exc:
        raise RuntimeError(
            f"HARD FAIL: build123d/ezdxf required for --mode colab (never falls back to local): {exc}"
        ) from exc

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "step").mkdir(parents=True, exist_ok=True)
    (out_dir / "dxf").mkdir(parents=True, exist_ok=True)
    (out_dir / "stl").mkdir(parents=True, exist_ok=True)

    def _save_r12_rect(msp: Any, x0: float, y0: float, x1: float, y1: float, layer: str, color: int) -> None:
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for i in range(4):
            msp.add_line(pts[i], pts[(i + 1) % 4], dxfattribs={"layer": layer, "color": color})

    catalog: List[Dict[str, Any]] = []
    for spec in build_coil_catalog_specs():
        part_id = spec["part_id"]
        a_mm = float(spec["length_a_mm"])
        b_mm = float(spec["height_b_mm"])
        c_mm = float(spec["depth_c_mm"])
        rows = int(spec["rows"])
        fpi = int(spec["fpi"])
        od_mm = float(spec["tube_od_mm"])
        wt_mm = float(spec["tube_wall_mm"])
        sections = int(spec.get("split_sections", 1))

        tube_pitch_y = max(od_mm * 1.9, 38.0)
        tubes_per_row = max(4, int((b_mm - 70.0) / tube_pitch_y) + 1)
        sec_h = b_mm / sections
        tubes_per_sec_row = max(2, tubes_per_row // sections)
        pitch_x = (c_mm - 60.0) / max(1, rows - 1) if rows > 1 else 0.0

        centers: List[Tuple[float, float]] = []
        for s in range(sections):
            y_base = -b_mm / 2.0 + s * sec_h
            local_pitch_y = (sec_h - 60.0) / max(1, tubes_per_sec_row - 1)
            for r in range(rows):
                cx = -c_mm / 2.0 + 30.0 + r * pitch_x
                for t in range(tubes_per_sec_row):
                    cy = y_base + 30.0 + t * local_pitch_y
                    centers.append((cx, cy))

        with BuildPart() as core:
            for z_pos in (0.0, a_mm - 3.0):
                with BuildSketch(Plane.XY.offset(z_pos)):
                    Rectangle(c_mm, b_mm)
                    with Locations(centers):
                        Circle(od_mm / 2.0 + 0.15, mode=Mode.SUBTRACT)
                extrude(amount=3.0)
            with BuildSketch(Plane.XY):
                with Locations(centers):
                    Circle(od_mm / 2.0)
                    Circle(max(1.0, od_mm / 2.0 - wt_mm), mode=Mode.SUBTRACT)
            extrude(amount=a_mm)

        step_path = out_dir / "step" / f"{part_id}.step"
        stl_path = out_dir / "stl" / f"{part_id}.stl"
        dxf_path = out_dir / "dxf" / f"{part_id}.dxf"
        export_step(core.part, str(step_path))
        export_stl(core.part, str(stl_path))

        doc = ezdxf.new("R12")
        doc.header["$MEASUREMENT"] = 1
        doc.header["$LUNITS"] = 2
        for lname, lcol in (("TUBESHEET", 5), ("TUBE_HOLES", 1), ("CENTERLINES", 8), ("ANNOTATIONS", 7)):
            if lname not in doc.layers:
                doc.layers.add(lname, color=lcol)
        msp = doc.modelspace()
        hx, hy = c_mm / 2.0, b_mm / 2.0
        _save_r12_rect(msp, -hx, -hy, hx, hy, "TUBESHEET", 5)
        msp.add_line((-hx - 20.0, 0.0), (hx + 20.0, 0.0), dxfattribs={"layer": "CENTERLINES", "color": 8})
        for cx, cy in centers:
            msp.add_circle((cx, cy), radius=od_mm / 2.0 + 0.15, dxfattribs={"layer": "TUBE_HOLES", "color": 1})
        msp.add_text(
            f"{part_id} | {a_mm:g}x{b_mm:g}x{c_mm:g}mm | {rows}R {fpi}FPI | {BRAND_EN}",
            height=12.0,
            dxfattribs={"layer": "ANNOTATIONS", "color": 7, "insert": (-hx, -hy - 30.0)},
        )
        doc.saveas(str(dxf_path))

        total_tubes = len(centers)
        cross_m2 = math.pi * ((od_mm / 1000.0) ** 2 - ((od_mm - 2.0 * wt_mm) / 1000.0) ** 2) / 4.0
        tube_mass_kg = round(cross_m2 * (a_mm / 1000.0) * total_tubes * ALLOY_SPECS[spec["alloy"]]["density_kg_m3"], 2)

        catalog.append({
            "part_id": part_id,
            "family": spec["family"],
            "alloy": ALLOY_SPECS[spec["alloy"]]["label"],
            "fin_material": ALLOY_SPECS[spec["alloy"]]["fin"],
            "envelope_mm": f"{a_mm:g}x{b_mm:g}x{c_mm:g}",
            "rows": rows,
            "fpi": fpi,
            "fin_pitch_mm": round(25.4 / fpi, 2),
            "tube_count": total_tubes,
            "bare_tube_mass_kg": tube_mass_kg,
            "regulatory_scope": "Atmospheric (<0.1 MPa) / EU PED Art. 4(3) SEP",
            "step_path": str(step_path.relative_to(out_dir)).replace("\\", "/"),
            "dxf_path": str(dxf_path.relative_to(out_dir)).replace("\\", "/"),
            "stl_path": str(stl_path.relative_to(out_dir)).replace("\\", "/"),
            "step_bytes": step_path.stat().st_size,
            "dxf_bytes": dxf_path.stat().st_size,
            "stl_bytes": stl_path.stat().st_size,
            "step_sha256": hashlib.sha256(step_path.read_bytes()).hexdigest(),
        })

    # 补充 72 套 DN25-DN300 五国法兰（STEP + AutoCAD R12 AC1009 DXF + STL）
    all_flanges = _load_flange_rows()
    target_dns = sorted({int(r["dn_mm"]) for r in all_flanges})
    color_map = {"HG": 5, "EN": 7, "ANSI": 30, "JIS": 3, "GOST": 1}

    def emit_flange_colab(part_id: str, dn_mm: int, recs: List[Dict[str, Any]], label_std: str) -> None:
        prim = recs[0]
        od = float(prim["od_mm"])
        pcd = float(prim["pcd_mm"])
        n = int(prim["bolt_count"])
        hd = float(prim["bolt_hole_mm"])
        thk = max(14.0, min(32.0, 12.0 + dn_mm * 0.06))
        bolt_pts = [
            ((pcd / 2.0) * math.cos(2.0 * math.pi * k / n + math.pi / n), (pcd / 2.0) * math.sin(2.0 * math.pi * k / n + math.pi / n))
            for k in range(n)
        ]
        with BuildPart() as flg:
            with BuildSketch(Plane.XY):
                Circle(od / 2.0)
                Circle(dn_mm / 2.0, mode=Mode.SUBTRACT)
                with Locations(bolt_pts):
                    Circle(hd / 2.0, mode=Mode.SUBTRACT)
            extrude(amount=thk)

        step_path = out_dir / "step" / f"{part_id}.step"
        stl_path = out_dir / "stl" / f"{part_id}.stl"
        dxf_path = out_dir / "dxf" / f"{part_id}.dxf"
        export_step(flg.part, str(step_path))
        export_stl(flg.part, str(stl_path))

        doc = ezdxf.new("R12")
        doc.header["$MEASUREMENT"] = 1
        doc.header["$LUNITS"] = 2
        for lname, lcol in (("CENTERLINES", 8), ("NOMINAL_BORE", 8), ("ANNOTATIONS", 7)):
            if lname not in doc.layers:
                doc.layers.add(lname, color=lcol)
        msp = doc.modelspace()
        max_od = max(float(r["od_mm"]) for r in recs)
        ext = max_od * 0.62
        msp.add_line((-ext, 0.0), (ext, 0.0), dxfattribs={"layer": "CENTERLINES", "color": 8})
        msp.add_line((0.0, -ext), (0.0, ext), dxfattribs={"layer": "CENTERLINES", "color": 8})
        msp.add_circle((0.0, 0.0), radius=dn_mm / 2.0, dxfattribs={"layer": "NOMINAL_BORE", "color": 8})
        for r in recs:
            std_key = next((k for k in color_map if k in r["standard"].upper()), "EN")
            col = color_map[std_key]
            for suffix in ("OD", "PCD", "HOLES"):
                lname = f"FLANGE_{std_key}_{suffix}"
                if lname not in doc.layers:
                    doc.layers.add(lname, color=col)
            r_od, r_pcd, r_n, r_hd = float(r["od_mm"]), float(r["pcd_mm"]), int(r["bolt_count"]), float(r["bolt_hole_mm"])
            msp.add_circle((0.0, 0.0), radius=r_od / 2.0, dxfattribs={"layer": f"FLANGE_{std_key}_OD", "color": col})
            msp.add_circle((0.0, 0.0), radius=r_pcd / 2.0, dxfattribs={"layer": f"FLANGE_{std_key}_PCD", "color": col})
            for k in range(r_n):
                ang = 2.0 * math.pi * k / r_n + math.pi / r_n
                msp.add_circle(
                    ((r_pcd / 2.0) * math.cos(ang), (r_pcd / 2.0) * math.sin(ang)),
                    radius=r_hd / 2.0,
                    dxfattribs={"layer": f"FLANGE_{std_key}_HOLES", "color": col},
                )
        msp.add_text(
            f"DN{dn_mm} {label_std} 1:1 mm | {BRAND_EN}",
            height=max(4.5, max_od * 0.025),
            dxfattribs={"layer": "ANNOTATIONS", "color": 7, "insert": (-max_od * 0.55, -max_od * 0.68)},
        )
        doc.saveas(str(dxf_path))

        catalog.append({
            "part_id": part_id,
            "family": "Five_Standard_Flange",
            "alloy": "SUS304 / SUS316L / Carbon Steel 20#",
            "fin_material": "N/A",
            "envelope_mm": f"OD {prim['od_mm']} x {thk:g} (DN{dn_mm})",
            "rows": 0,
            "fpi": 0,
            "fin_pitch_mm": 0.0,
            "tube_count": n,
            "bare_tube_mass_kg": 0.0,
            "regulatory_scope": "EU PED Art. 4(3) SEP / Atmospheric (<0.1 MPa) Nozzle Interface",
            "step_path": str(step_path.relative_to(out_dir)).replace("\\", "/"),
            "dxf_path": str(dxf_path.relative_to(out_dir)).replace("\\", "/"),
            "stl_path": str(stl_path.relative_to(out_dir)).replace("\\", "/"),
            "step_bytes": step_path.stat().st_size,
            "dxf_bytes": dxf_path.stat().st_size,
            "stl_bytes": stl_path.stat().st_size,
            "step_sha256": hashlib.sha256(step_path.read_bytes()).hexdigest(),
        })

    for dn in target_dns:
        recs = [r for r in all_flanges if int(r["dn_mm"]) == dn]
        if recs:
            emit_flange_colab(f"MZL_FLANGE_DN{dn}_ALL5_OVERLAY", dn, recs, "5-STD OVERLAY")
    for dn in target_dns:
        recs = [r for r in all_flanges if int(r["dn_mm"]) == dn]
        for rec in recs:
            tag = next((k for k in color_map if k in rec["standard"].upper()), "STD")
            emit_flange_colab(f"MZL_FLANGE_DN{dn}_{tag}", dn, [rec], f"{rec['standard']} {rec.get('pressure_class', '')}".strip())

    # 强制物理校验：必须 >= 124 个有效 ISO-10303-21 .step 文件且全部 DXF 为 AC1009 (R12)
    step_files = sorted((out_dir / "step").glob("*.step"))
    dxf_files = sorted((out_dir / "dxf").glob("*.dxf"))
    stl_files = sorted((out_dir / "stl").glob("*.stl"))
    if len(step_files) < 124:
        raise RuntimeError(f"HARD FAIL: Expected >= 124 .step files, found {len(step_files)}")
    for sp in step_files:
        head = sp.read_bytes()[:256]
        if b"ISO-10303-21" not in head or sp.stat().st_size < 200:
            raise RuntimeError(f"HARD FAIL: Invalid STEP file {sp}")
    for dp in dxf_files:
        head = dp.read_bytes()[:512]
        if b"AC1009" not in head:
            raise RuntimeError(f"HARD FAIL: DXF {dp} is not AutoCAD R12 (AC1009)")

    catalog_json = out_dir / "cad_catalog.json"
    catalog_csv = out_dir / "cad_catalog.csv"

    payload = {
        "schema_version": "2026.12.26",
        "publisher": BRAND_EN,
        "portal": OFFICIAL_SITE,
        "contact_email": CONTACT_EMAIL,
        "mode": "colab_build123d",
        "build123d_version": getattr(build123d, "__version__", "unknown"),
        "ezdxf_version": getattr(ezdxf, "__version__", "unknown"),
        "dxf_acad_version": "AC1009 (AutoCAD R12)",
        "regulatory_scope": "Atmospheric (<0.1 MPa) / EU PED Art. 4(3) SEP custom replacement modules",
        "total_assets": len(catalog),
        "step_count": len(step_files),
        "dxf_count": len(dxf_files),
        "stl_count": len(stl_files),
        "formats": [
            "Watertight B-Rep AP214/AP203 STEP (build123d)",
            "AutoCAD R12 DXF (AC1009, 1:1 mm)",
            "Watertight Binary STL",
        ],
        "assets": catalog,
    }
    catalog_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    fieldnames = list(catalog[0].keys())
    with catalog_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(catalog)

    return {
        "mode": "colab",
        "total_assets": len(catalog),
        "step_count": len(step_files),
        "dxf_count": len(dxf_files),
        "stl_count": len(stl_files),
        "dxf_acad_version": "AC1009",
        "catalog_json": str(catalog_json),
        "catalog_csv": str(catalog_csv),
        "out_dir": str(out_dir),
    }


def run_local(out_dir: Path) -> Dict[str, Any]:
    """本地零额外依赖模式：生成 >= 100 套（124 套）DXF + 水密 STL + 参数化 STEP 生成蓝图。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    catalog: List[Dict[str, Any]] = []
    for spec in build_coil_catalog_specs():
        catalog.append(generate_coil_or_drawer_local(spec, out_dir))
    catalog.extend(generate_flanges_local(out_dir))

    catalog_json = out_dir / "cad_catalog.json"
    catalog_csv = out_dir / "cad_catalog.csv"
    step_blueprints_json = out_dir / "step_blueprints.json"

    step_blueprints = {
        "schema_version": "2026.12.23",
        "publisher": BRAND_EN,
        "portal": OFFICIAL_SITE,
        "contact_email": CONTACT_EMAIL,
        "total_blueprints": len(catalog),
        "generator_entrypoint": "track_a_parametric_cad_factory.py --mode colab",
        "freecad_workbench": "https://github.com/ltt2003m-hash/freecad-mazelu-hx-workbench",
        "blueprints": [
            {
                "part_id": item["part_id"],
                "family": item["family"],
                "regulatory_scope": item["regulatory_scope"],
                "dxf_path": item["dxf_path"],
                "stl_path": item["stl_path"],
                "step_target": f"step/{item['part_id']}.step",
                "step_recipe": item["step_recipe"],
            }
            for item in catalog
        ],
    }
    step_blueprints_json.write_text(json.dumps(step_blueprints, ensure_ascii=False, indent=2), encoding="utf-8")

    # cad_catalog.json 保留全部结构，cad_catalog.csv 仅输出标量工程字段
    payload = {
        "schema_version": "2026.12.23",
        "publisher": BRAND_EN,
        "portal": OFFICIAL_SITE,
        "contact_email": CONTACT_EMAIL,
        "regulatory_scope": "Atmospheric (<0.1 MPa) / EU PED Art. 4(3) SEP custom replacement modules",
        "total_assets": len(catalog),
        "formats": ["AutoCAD R12 DXF (AC1009, 1:1 mm)", "Watertight Binary STL", "Parametric STEP Blueprints (build123d / FreeCAD)"],
        "step_blueprints_file": "step_blueprints.json",
        "assets": catalog,
    }
    catalog_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    csv_rows = [{k: v for k, v in row.items() if k != "step_recipe"} for row in catalog]
    fieldnames = list(csv_rows[0].keys())
    with catalog_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)

    return {
        "mode": "local",
        "total_assets": len(catalog),
        "step_blueprints": len(catalog),
        "catalog_json": str(catalog_json),
        "catalog_csv": str(catalog_csv),
        "step_blueprints_json": str(step_blueprints_json),
        "out_dir": str(out_dir),
    }


def main() -> int:
    import sys

    ap = argparse.ArgumentParser(description="MAZELU Heat Exchange Track A Parametric CAD Factory")
    ap.add_argument("--mode", choices=["local", "colab"], default="local")
    ap.add_argument(
        "--out-dir",
        default=str(Path(__file__).resolve().parent / "local_outputs" / "cad"),
        help="Output directory for generated CAD artifacts",
    )
    args = ap.parse_args()
    out_dir = Path(args.out_dir)

    if args.mode == "colab":
        try:
            summary = run_colab_build123d(out_dir)
        except Exception as exc:
            print(f"[ERROR] Track A Colab build123d failed: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        summary = run_local(out_dir)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
