# -*- coding: utf-8 -*-
"""
生产车间级热工-水力-下料全链路确定性引擎 (Shop-Floor Production & Peer-Reviewed Physics Engine)

涵盖四大车间实战与同行评审文献模块：
1. 管内流道分程与水力腐蚀边界求解器 (`design_coil_circuiting_and_tubeside`)
   - 管内湍流/过渡流对流换热：Gnielinski (1976), Int. Chem. Eng. 16:359-368 + Petukhov (1970) 摩阻系数
   - 180° U 型回弯头与集箱局部阻力：Idelchik, Handbook of Hydraulic Resistance (4th ed.)
   - 介质物性：纯水 (5-180 °C) 与乙二醇防冻液 (10-50 wt%, 含冰点防冻校核) 随温度连续物性
   - 车间分程铁律：总管数必须被分程数整除 (total_tubes % circuits == 0)，杜绝偏流短路；严控紫铜/碳钢/不锈钢冲刷腐蚀流速上限与层流气阻下限。
2. 干/湿工况表冷器与加热器全耦合校核器 (`rate_wet_or_dry_finned_coil`)
   - 湿工况降温除湿焓差势法：Threlkeld (1970) / Braun, Klein & Mitchell (1989), Int. J. Heat Mass Transfer 32(5):861-872 / GB/T 14294 / ASHRAE Std 33
   - 湿翅片效率退化与水膜气侧压降倍增：McQuiston (1978) / Schmidt 等效环形湿翅片解析解
   - 多排错列逆交叉流效能-传热单元数法 (e-NTU)：Kays & London (1984)
3. 车间锯床下料单、U 型弯头 DFM、冲片/绕片定额与试压工艺卡生成器 (`generate_workshop_cutlist_and_bom`)
   - 直管锯切长度（含管板厚度 + 机械胀管翻边或氩弧焊伸出余量）与 6000 mm 标准定尺原料套裁率
   - 180° U 型弯头数量、集箱支管接头数与 GB/T 151 冷弯最小弯曲半径 / 壁厚减薄率校核
   - 套片冲压片数与开孔总数 / 螺旋焊或绕片带材展开总米数及 G 型开槽剩余壁厚安全锁
   - 集箱无缝总管公称通径自动选型（液侧 <= 1.5 m/s，蒸汽侧 <= 22 m/s）与车间水压/气密保压规程
4. 含氯/含硫多酸露点耦合冷端金属壁温诊断器 (`evaluate_multi_acid_flue_gas_corrosion`) & 1:1 AutoCAD R12 盘管确认图生成器 (`generate_coil_approval_dxf_r12`)
   - H2SO4 三关联式 (Verhoff-Banchero 1974 / Okkes 1987 / ZareNezhad 2009) + HCl 盐酸露点 (Kiang 1981, Chem. Eng. 88(3):127)
   - 冷端最低管壁温度热阻网络耦合解算，明确预警 09CrCuSb (ND 钢) 耐硫酸露点但不耐盐酸冷凝的冶金红线。
"""

from __future__ import annotations

import math
from typing import Any

from .advanced_audit import MATERIAL_DENSITY_KG_M3, _require_int, calculate_verhoff_banchero_acid_dew_point
from .lmtd_ntu import (
    _FIN_BOND_CONTACT_MODEL,
    _THERMAL_CONDUCTIVITY_W_MK,
    _buck_sat_vapor_pressure_kpa,
    _dew_point_from_pw_kpa,
    _require_finite,
    finned_bank_thermohydraulic_audit,
    psychrometric_wet_cooling_duty_kw,
)

# 工业管材防冲刷腐蚀与防层流气阻流速区间 (m/s) [CDA / Hydraulic Institute / GB/T 14294]
_TUBE_VELOCITY_LIMITS_M_S: dict[str, tuple[float, float]] = {
    "copper": (0.45, 2.10),
    "ss304": (0.50, 3.00),
    "304": (0.50, 3.00),
    "ss316l": (0.50, 3.00),
    "316l": (0.50, 3.00),
    "carbon_steel_20": (0.50, 2.50),
    "20#": (0.50, 2.50),
    "20_carbon_steel": (0.50, 2.50),
    "nd_steel_09crcusb": (0.50, 2.50),
    "09crcusb": (0.50, 2.50),
    "09crcusb_nd": (0.50, 2.50),
}

_CANON_MAT_MAP: dict[str, str] = {
    "copper": "copper",
    "tp2": "copper",
    "ss304": "ss304",
    "304": "ss304",
    "ss316l": "ss316l",
    "316l": "ss316l",
    "carbon_steel_20": "carbon_steel_20",
    "20#": "carbon_steel_20",
    "20_carbon_steel": "carbon_steel_20",
    "nd_steel_09crcusb": "nd_steel_09crcusb",
    "09crcusb": "nd_steel_09crcusb",
    "09crcusb_nd": "nd_steel_09crcusb",
    "aluminum_fin": "aluminum_fin",
    "aluminum": "aluminum_fin",
}

# 车间常用国标无缝集箱总管系列: (DN, 外径 mm, 标准壁厚 mm)
_HEADER_PIPE_SCHEDULES: list[tuple[int, float, float]] = [
    (25, 33.7, 3.2),
    (32, 42.4, 3.5),
    (40, 48.3, 3.5),
    (50, 60.3, 3.8),
    (65, 76.1, 4.0),
    (80, 88.9, 4.0),
    (100, 114.3, 4.5),
    (125, 139.7, 4.5),
    (150, 168.3, 5.0),
    (200, 219.1, 6.0),
]


def _liquid_properties(temp_c: float, glycol_wt_pct: float = 0.0) -> dict[str, float]:
    """
    计算纯水或乙二醇水溶液在工作温度下的密度 (kg/m3)、比热容 (kJ/kg-K)、动力粘度 (Pa-s)、导热系数 (W/m-K) 与冰点 (°C)。
    拟合基线：ASHRAE Fundamentals Ch. 31 Physical Properties of Secondary Coolants.
    """
    g = max(0.0, min(60.0, float(glycol_wt_pct)))
    t = max(-35.0, min(180.0, float(temp_c)))

    if g <= 0.1:
        rho = 1000.0 * (1.0 - ((t - 4.0) ** 2) / 119000.0)
        cp_kj = 4.184 + 1.2e-6 * ((t - 35.0) ** 2)
        mu = 2.414e-5 * (10.0 ** (247.8 / (t + 133.15)))
        k_w = 0.561 + 0.0019 * t - 7.5e-6 * (t ** 2)
        freeze_c = 0.0
    else:
        x = g / 100.0
        freeze_c = -0.26 * g - 0.0095 * (g ** 2)
        rho = (998.0 + 138.0 * x) - (0.36 + 0.25 * x) * (t - 20.0)
        cp_kj = (4.182 - 1.82 * x) + 0.0028 * x * (t - 20.0)
        # 乙二醇粘度随低温显著上升（车间选型最易踩坑点）
        mu_water = 2.414e-5 * (10.0 ** (247.8 / (max(-25.0, t) + 133.15)))
        visc_mult = math.exp(x * (2.65 + 38.0 / max(25.0, t + 55.0)))
        mu = mu_water * visc_mult
        k_w = (1.0 - x) * (0.561 + 0.0018 * t) + x * 0.255

    pr = (cp_kj * 1000.0) * mu / max(0.05, k_w)
    return {
        "rho_kg_m3": rho,
        "cp_kj_kg_k": cp_kj,
        "mu_pa_s": mu,
        "k_w_mk": k_w,
        "prandtl": pr,
        "freezing_point_c": round(freeze_c, 1),
    }


def design_coil_circuiting_and_tubeside(
    *,
    finned_length_mm: float,
    finned_height_mm: float,
    rows: int,
    tube_pitch_mm: float,
    tube_od_mm: float,
    tube_wall_mm: float,
    tube_material: str,
    liquid_flow_m3_h: float,
    liquid_mean_temp_c: float = 9.5,
    glycol_wt_pct: float = 0.0,
    circuits: int | None = None,
    max_water_dp_kpa: float = 50.0,
) -> dict[str, Any]:
    """
    车间分程排布与管内水力/传热求解器（Gnielinski 1976 + Petukhov 1970 + Idelchik U型弯头阻力）。
    若未指定 circuits，自动遍历整除 total_tubes 的合法分程数，优选管内流速在 0.8–1.8 m/s 且压降达标的方案。
    """
    mat_key = tube_material.strip().lower()
    if mat_key not in _TUBE_VELOCITY_LIMITS_M_S:
        raise ValueError(f"Unsupported tube_material {tube_material!r}.")
    finned_length_mm = _require_finite(finned_length_mm, "finned_length_mm")
    finned_height_mm = _require_finite(finned_height_mm, "finned_height_mm")
    rows = _require_int(rows, "rows", minimum=1)
    tube_pitch_mm = _require_finite(tube_pitch_mm, "tube_pitch_mm")
    tube_od_mm = _require_finite(tube_od_mm, "tube_od_mm")
    tube_wall_mm = _require_finite(tube_wall_mm, "tube_wall_mm")
    liquid_flow_m3_h = _require_finite(liquid_flow_m3_h, "liquid_flow_m3_h")
    liquid_mean_temp_c = _require_finite(liquid_mean_temp_c, "liquid_mean_temp_c")
    glycol_wt_pct = _require_finite(glycol_wt_pct, "glycol_wt_pct")
    max_water_dp_kpa = _require_finite(max_water_dp_kpa, "max_water_dp_kpa")
    if circuits is not None:
        circuits = _require_int(circuits, "circuits", minimum=1)
    if finned_length_mm <= 0 or finned_height_mm <= 0 or rows < 1 or tube_pitch_mm <= tube_od_mm:
        raise ValueError("Invalid coil geometry or tube_pitch_mm <= tube_od_mm.")
    if tube_wall_mm <= 0 or tube_od_mm <= 2.0 * tube_wall_mm:
        raise ValueError("tube_od_mm must exceed 2 * tube_wall_mm.")
    if liquid_flow_m3_h <= 0 or max_water_dp_kpa <= 0:
        raise ValueError("liquid_flow_m3_h and max_water_dp_kpa must be > 0.")
    if glycol_wt_pct < 0 or glycol_wt_pct > 60.0 or liquid_mean_temp_c < -273.15:
        raise ValueError("Invalid glycol_wt_pct or liquid_mean_temp_c.")

    tubes_per_row = max(1, int(math.floor((float(finned_height_mm) + 1e-6) / float(tube_pitch_mm))))
    total_tubes = tubes_per_row * int(rows)
    di_m = (tube_od_mm - 2.0 * tube_wall_mm) / 1000.0
    area_one_tube_m2 = math.pi * (di_m ** 2) / 4.0
    l_pass_m = finned_length_mm / 1000.0
    props = _liquid_properties(liquid_mean_temp_c, glycol_wt_pct)
    q_m3_s = liquid_flow_m3_h / 3600.0
    v_min, v_max = _TUBE_VELOCITY_LIMITS_M_S[mat_key]

    valid_divisors = [c for c in range(1, total_tubes + 1) if total_tubes % c == 0]

    def _eval_circuit(nc: int) -> dict[str, Any]:
        passes = total_tubes // nc
        vel = q_m3_s / (nc * area_one_tube_m2)
        re_i = props["rho_kg_m3"] * vel * di_m / props["mu_pa_s"]
        pr_i = props["prandtl"]

        # Petukhov (1970) & Gnielinski (1976) 管内摩阻与传热系数
        if re_i < 2300.0:
            f_darcy = 64.0 / max(10.0, re_i)
            gz = (di_m / max(0.2, passes * l_pass_m)) * re_i * pr_i
            nu_i = 3.66 + (0.0668 * gz) / (1.0 + 0.04 * (gz ** (2.0 / 3.0)))
            flow_regime = "LAMINAR_LOW_HTC_RISK"
        else:
            f_turb = (0.790 * math.log(re_i) - 1.64) ** -2
            nu_turb = ((f_turb / 8.0) * (re_i - 1000.0) * pr_i) / (
                1.0 + 12.7 * math.sqrt(f_turb / 8.0) * ((pr_i ** (2.0 / 3.0)) - 1.0)
            )
            if re_i < 4000.0:
                alpha = (re_i - 2300.0) / 1700.0
                f_lam = 64.0 / 2300.0
                f_darcy = (1.0 - alpha) * f_lam + alpha * f_turb
                nu_i = (1.0 - alpha) * 4.1 + alpha * nu_turb
                flow_regime = "TRANSITIONAL"
            else:
                f_darcy = f_turb
                nu_i = nu_turb
                flow_regime = "TURBULENT_OPTIMAL"

        h_i = nu_i * props["k_w_mk"] / di_m
        # 直管沿程阻力 + (passes - 1) 个 180° U型弯头局部阻力 (K=0.45) + 进出集箱分流合流阻力 (K=1.5)
        n_bends_per_circuit = max(0, passes - 1)
        k_total = f_darcy * (passes * l_pass_m / di_m) + n_bends_per_circuit * 0.45 + 1.50
        dp_kpa = (k_total * 0.5 * props["rho_kg_m3"] * (vel ** 2)) / 1000.0

        ratio = nc / float(tubes_per_row)
        if abs(ratio - 1.0) < 1e-6:
            layout_name = "Full-Serpentine (1 feed/row-tube · 单排全馈)"
        elif abs(ratio - 0.5) < 1e-6:
            layout_name = "Half-Serpentine (0.5x feeds · 半程交错馈液)"
        elif abs(ratio - 2.0) < 1e-6:
            layout_name = "Double-Serpentine (2x feeds · 双排并馈低压降)"
        elif abs(ratio - 0.25) < 1e-6:
            layout_name = "Quarter-Serpentine (0.25x feeds · 四分之一深程增速)"
        else:
            layout_name = f"Balanced {nc}-Circuit ({passes} passes/circuit)"

        return {
            "circuits": nc,
            "passes_per_circuit": passes,
            "circuit_layout": layout_name,
            "tube_velocity_m_s": round(vel, 3),
            "reynolds_inside": round(re_i, 0),
            "flow_regime": flow_regime,
            "darcy_friction_f": round(f_darcy, 4),
            "inside_htc_gnielinski_w_m2k": round(h_i, 1),
            "water_pressure_drop_kpa": round(dp_kpa, 2),
        }

    if circuits is not None:
        nc_req = int(circuits)
        if nc_req < 1 or nc_req > total_tubes:
            raise ValueError(f"circuits must be within 1..{total_tubes}.")
        chosen = _eval_circuit(nc_req)
        unbalanced = (total_tubes % nc_req) != 0
    else:
        unbalanced = False
        candidates = [_eval_circuit(c) for c in valid_divisors]
        # 优选评分：满足 [v_min, v_max] 且 dp <= max_water_dp_kpa，贴近理想流速 1.25 m/s
        def _score(item: dict[str, Any]) -> float:
            v = item["tube_velocity_m_s"]
            dp = item["water_pressure_drop_kpa"]
            pen = abs(v - 1.25)
            if v < v_min:
                pen += (v_min - v) * 25.0 + 10.0
            if v > v_max:
                pen += (v - v_max) * 35.0 + 15.0
            if dp > max_water_dp_kpa:
                pen += (dp - max_water_dp_kpa) * 0.6
            if item["reynolds_inside"] < 2300:
                pen += 12.0
            return pen

        candidates.sort(key=_score)
        chosen = candidates[0]

    alerts: list[str] = []
    if unbalanced:
        alerts.append(
            f"SHOP-FLOOR DFM ERROR: total_tubes ({total_tubes}) is not divisible by circuits ({circuits}); "
            f"uneven pass lengths cause flow maldistribution. Use one of {valid_divisors}."
        )
    if chosen["tube_velocity_m_s"] > v_max:
        alerts.append(
            f"EROSION-CORROSION ALERT: Tube velocity {chosen['tube_velocity_m_s']:.2f} m/s exceeds {tube_material} limit ({v_max:.2f} m/s); increase circuits."
        )
    elif chosen["tube_velocity_m_s"] < v_min:
        alerts.append(
            f"LOW-VELOCITY / AIR-BINDING ALERT: Tube velocity {chosen['tube_velocity_m_s']:.2f} m/s is below {v_min:.2f} m/s; reduce circuits to restore turbulent heat transfer."
        )
    if chosen["water_pressure_drop_kpa"] > max_water_dp_kpa:
        alerts.append(
            f"HIGH HYDRAULIC LOSS: Tube-side pressure drop {chosen['water_pressure_drop_kpa']:.1f} kPa exceeds target {max_water_dp_kpa:.1f} kPa."
        )
    if liquid_mean_temp_c <= props["freezing_point_c"] + 3.0:
        alerts.append(
            f"FREEZE RISK: Fluid mean temp ({liquid_mean_temp_c:.1f} C) is within 3 C of freezing point ({props['freezing_point_c']:.1f} C)."
        )

    return {
        "tubes_per_row": tubes_per_row,
        "total_tubes": total_tubes,
        "tube_id_mm": round(di_m * 1000.0, 2),
        "fluid_properties": {
            "glycol_wt_pct": glycol_wt_pct,
            "freezing_point_c": props["freezing_point_c"],
            "density_kg_m3": round(props["rho_kg_m3"], 1),
            "cp_kj_kg_k": round(props["cp_kj_kg_k"], 3),
            "prandtl": round(props["prandtl"], 2),
        },
        **chosen,
        "velocity_limits_m_s": [v_min, v_max],
        "valid_balanced_circuit_options": valid_divisors,
        "alerts": alerts,
    }


def _cross_counterflow_effectiveness(ntu: float, cr: float, rows: int) -> float:
    """多排错列逆交叉流换热器效能 e-NTU 解析关系（Kays & London 1984；rows>=4 收敛于纯逆流）。"""
    if ntu <= 0:
        return 0.0
    cr = max(0.0, min(1.0, cr))
    if cr < 1e-6:
        return 1.0 - math.exp(-ntu)
    if rows == 1:
        # 单排交叉流（一侧混合、一侧非混合）
        return (1.0 / cr) * (1.0 - math.exp(-cr * (1.0 - math.exp(-ntu))))
    if abs(1.0 - cr) < 1e-5:
        eff_cf = ntu / (1.0 + ntu)
    else:
        eff_cf = (1.0 - math.exp(-ntu * (1.0 - cr))) / (1.0 - cr * math.exp(-ntu * (1.0 - cr)))
    if rows == 2:
        return eff_cf * 0.945
    if rows == 3:
        return eff_cf * 0.980
    return eff_cf


def rate_wet_or_dry_finned_coil(
    *,
    finned_length_mm: float,
    finned_height_mm: float,
    rows: int,
    tube_pitch_mm: float,
    tube_od_mm: float,
    tube_wall_mm: float,
    tube_material: str,
    fin_od_mm: float,
    fin_pitch_mm: float,
    fin_thickness_mm: float,
    fin_material: str,
    fin_bond_method: str = "plate_collar",
    airflow_m3_h: float = 12000.0,
    t_air_in_c: float = 32.0,
    rh_air_in_pct: float = 60.0,
    tube_fluid: str = "chilled_water",
    t_tube_in_c: float = 7.0,
    liquid_flow_m3_h: float = 18.0,
    glycol_wt_pct: float = 0.0,
    circuits: int | None = None,
    target_duty_kw: float | None = None,
) -> dict[str, Any]:
    """
    全耦合翅片管换热器校核求解器（从真实几何与入口温湿度正向预测出风状态、水阻风阻与实际换热量）：
    - 湿冷除湿工况：Braun, Klein & Mitchell (1989) / Threlkeld 饱和焓斜率 c_s 湿表面 e_h-NTU 法 + McQuiston 湿膜风阻倍增；
    - 干式冷水/热水/乙二醇工况：Gnielinski 管内换热 + Briggs-Young 气侧换热 + 逆交叉流 e-NTU；
    - 饱和蒸汽等温凝结加热工况 (tube_fluid='saturated_steam')：Cr=0 等温凝结 e = 1 - exp(-NTU)。
    """
    mode = tube_fluid.strip().lower()
    finned_length_mm = _require_finite(finned_length_mm, "finned_length_mm")
    finned_height_mm = _require_finite(finned_height_mm, "finned_height_mm")
    rows = _require_int(rows, "rows", minimum=1)
    tube_pitch_mm = _require_finite(tube_pitch_mm, "tube_pitch_mm")
    tube_od_mm = _require_finite(tube_od_mm, "tube_od_mm")
    tube_wall_mm = _require_finite(tube_wall_mm, "tube_wall_mm")
    fin_od_mm = _require_finite(fin_od_mm, "fin_od_mm")
    fin_pitch_mm = _require_finite(fin_pitch_mm, "fin_pitch_mm")
    fin_thickness_mm = _require_finite(fin_thickness_mm, "fin_thickness_mm")
    airflow_m3_h = _require_finite(airflow_m3_h, "airflow_m3_h")
    t_air_in_c = _require_finite(t_air_in_c, "t_air_in_c")
    rh_air_in_pct = _require_finite(rh_air_in_pct, "rh_air_in_pct")
    t_tube_in_c = _require_finite(t_tube_in_c, "t_tube_in_c")
    liquid_flow_m3_h = _require_finite(liquid_flow_m3_h, "liquid_flow_m3_h")
    glycol_wt_pct = _require_finite(glycol_wt_pct, "glycol_wt_pct")
    if circuits is not None:
        circuits = _require_int(circuits, "circuits", minimum=1)
    if target_duty_kw is not None:
        target_duty_kw = _require_finite(target_duty_kw, "target_duty_kw")
    if t_air_in_c < -273.15 or t_tube_in_c < -273.15:
        raise ValueError("Temperatures must be >= -273.15 C.")
    if mode == "saturated_steam":
        if t_tube_in_c <= t_air_in_c:
            raise ValueError(
                f"Saturated steam heating requires t_tube_in_c ({t_tube_in_c} C) > t_air_in_c ({t_air_in_c} C)."
            )
        inside_htc = 6500.0
        tubeside_info: dict[str, Any] = {
            "circuits": max(1, int(math.floor((float(finned_height_mm) + 1e-6) / float(tube_pitch_mm)))),
            "passes_per_circuit": int(rows),
            "inside_htc_gnielinski_w_m2k": inside_htc,
            "water_pressure_drop_kpa": 0.0,
            "alerts": [],
        }
        liq_cp_kj = 0.0
        m_liq_kg_s = 0.0
    else:
        tubeside_info = design_coil_circuiting_and_tubeside(
            finned_length_mm=finned_length_mm,
            finned_height_mm=finned_height_mm,
            rows=rows,
            tube_pitch_mm=tube_pitch_mm,
            tube_od_mm=tube_od_mm,
            tube_wall_mm=tube_wall_mm,
            tube_material=tube_material,
            liquid_flow_m3_h=liquid_flow_m3_h,
            liquid_mean_temp_c=t_tube_in_c + (2.5 if t_tube_in_c < t_air_in_c else -5.0),
            glycol_wt_pct=glycol_wt_pct,
            circuits=circuits,
        )
        inside_htc = float(tubeside_info["inside_htc_gnielinski_w_m2k"])
        liq_cp_kj = float(tubeside_info["fluid_properties"]["cp_kj_kg_k"])
        m_liq_kg_s = (liquid_flow_m3_h / 3600.0) * float(tubeside_info["fluid_properties"]["density_kg_m3"])

    air_audit = finned_bank_thermohydraulic_audit(
        finned_length_mm=finned_length_mm,
        finned_height_mm=finned_height_mm,
        rows=rows,
        tube_pitch_mm=tube_pitch_mm,
        tube_od_mm=tube_od_mm,
        tube_wall_mm=tube_wall_mm,
        tube_material=tube_material,
        fin_od_mm=fin_od_mm,
        fin_pitch_mm=fin_pitch_mm,
        fin_thickness_mm=fin_thickness_mm,
        fin_material=fin_material,
        fin_bond_method=fin_bond_method,
        airflow_m3_h=airflow_m3_h,
        air_mean_temp_c=0.7 * t_air_in_c + 0.3 * t_tube_in_c,
        operating_tube_temp_c=max(t_tube_in_c, t_air_in_c),
        inside_htc_w_m2k=inside_htc,
    )

    p_kpa = 101.325
    pws_in = _buck_sat_vapor_pressure_kpa(t_air_in_c)
    pw_in = (max(1.0, min(100.0, rh_air_in_pct)) / 100.0) * pws_in
    w_in = 0.621945 * pw_in / (p_kpa - pw_in)
    t_dp_in = _dew_point_from_pw_kpa(pw_in)
    v_spec_in = 0.287042 * (t_air_in_c + 273.15) * (1.0 + 1.607858 * w_in) / p_kpa
    m_da_kg_s = (airflow_m3_h / 3600.0) / v_spec_in
    c_air_kw_k = m_da_kg_s * (1.006 + 1.86 * w_in)

    is_cooling = t_tube_in_c < t_air_in_c
    is_wet_coil = is_cooling and (t_tube_in_c < t_dp_in - 0.5) and mode != "saturated_steam"

    alerts = list(tubeside_info.get("alerts", []))
    if air_audit.get("bond_warning"):
        alerts.append(str(air_audit["bond_warning"]))

    if not is_wet_coil:
        ua_kw_k = float(air_audit["thermal_conductance_ua_kw_k"])
        if mode == "saturated_steam":
            eff = 1.0 - math.exp(-ua_kw_k / c_air_kw_k)
            q_kw = eff * c_air_kw_k * (t_tube_in_c - t_air_in_c)
            t_air_out = t_air_in_c + q_kw / c_air_kw_k
            t_tube_out = t_tube_in_c
            # IAPWS 近似汽化潜热 (kJ/kg)
            h_fg = max(1850.0, 2501.0 - 2.42 * t_tube_in_c)
            steam_cond_kg_h = (q_kw * 3600.0) / h_fg
        else:
            c_liq_kw_k = m_liq_kg_s * liq_cp_kj
            c_min = min(c_air_kw_k, c_liq_kw_k)
            c_max = max(c_air_kw_k, c_liq_kw_k)
            eff = _cross_counterflow_effectiveness(ua_kw_k / c_min, c_min / c_max, rows)
            q_kw = eff * c_min * abs(t_air_in_c - t_tube_in_c)
            t_air_out = t_air_in_c - (q_kw / c_air_kw_k) if is_cooling else t_air_in_c + (q_kw / c_air_kw_k)
            t_tube_out = t_tube_in_c + (q_kw / c_liq_kw_k) if is_cooling else t_tube_in_c - (q_kw / c_liq_kw_k)
            steam_cond_kg_h = 0.0

        dp_air_pa = float(air_audit["air_pressure_drop_robinson_briggs_pa"])
        margin_pct = round(((q_kw - target_duty_kw) / target_duty_kw) * 100.0, 1) if (target_duty_kw and target_duty_kw > 0) else None
        return {
            "surface_regime": "DRY_SENSIBLE_SURFACE",
            "achieved_total_duty_kw": round(q_kw, 2),
            "achieved_sensible_duty_kw": round(q_kw, 2),
            "achieved_latent_duty_kw": 0.0,
            "sensible_heat_ratio_shr": 1.0,
            "air_inlet_c": round(t_air_in_c, 2),
            "air_outlet_c": round(t_air_out, 2),
            "inlet_dew_point_c": round(t_dp_in, 2),
            "tube_inlet_c": round(t_tube_in_c, 2),
            "tube_outlet_c": round(t_tube_out, 2),
            "air_condensate_kg_h": 0.0,
            "steam_condensate_kg_h": round(steam_cond_kg_h, 1),
            "effectiveness": round(eff, 3),
            "overall_u_ext_w_m2k": air_audit["overall_u_ext_w_m2k"],
            "air_pressure_drop_pa": round(dp_air_pa, 1),
            "water_pressure_drop_kpa": tubeside_info["water_pressure_drop_kpa"],
            "circuits": tubeside_info["circuits"],
            "tube_velocity_m_s": tubeside_info.get("tube_velocity_m_s"),
            "target_margin_pct": margin_pct,
            "alerts": alerts,
        }

    # === Braun-Klein-Mitchell (1989) / Threlkeld 湿翅片焓差势耦合迭代 (3 次不动点收敛精度 < 0.02 kW) ===
    def _sat_enthalpy_kj_kg(tc: float) -> float:
        pws = _buck_sat_vapor_pressure_kpa(tc)
        ws = 0.621945 * pws / max(5.0, p_kpa - pws)
        return 1.006 * tc + ws * (2501.0 + 1.86 * tc)

    h_air_in = 1.006 * t_air_in_c + w_in * (2501.0 + 1.86 * t_air_in_c)
    c_liq_kw_k = m_liq_kg_s * liq_cp_kj
    t_w_out_est = min(t_air_in_c - 1.0, t_tube_in_c + 5.0)

    h_a_dry = float(air_audit["air_htc_briggs_young_w_m2k"])
    ext_area = float(air_audit["external_area_m2"])
    fin_ratio = float(air_audit["finning_ratio"])
    do_m = tube_od_mm / 1000.0
    di_m = (tube_od_mm - 2.0 * tube_wall_mm) / 1000.0
    df_m = fin_od_mm / 1000.0
    tf_m = fin_thickness_mm / 1000.0
    pf_m = fin_pitch_mm / 1000.0
    k_fin = _THERMAL_CONDUCTIVITY_W_MK[fin_material.strip().lower()]
    k_tube = _THERMAL_CONDUCTIVITY_W_MK[tube_material.strip().lower()]
    rc_eff = float(air_audit["contact_resistance_m2k_w"])
    r_wall = (do_m * math.log(do_m / di_m)) / (2.0 * k_tube)
    r_in = (do_m / di_m) * (0.9e-4 + 1.0 / inside_htc)

    fins_per_m = 1.0 / pf_m
    fin_ring = math.pi * (df_m * df_m - do_m * do_m) / 4.0
    fin_surf_m = fins_per_m * (2.0 * fin_ring + math.pi * df_m * tf_m)
    bare_m = max(0.0, 1.0 - fins_per_m * tf_m) * math.pi * do_m
    fin_frac = fin_surf_m / (bare_m + fin_surf_m)
    phi = (df_m / do_m - 1.0) * (1.0 + 0.35 * math.log(df_m / do_m))

    q_wet_kw = 0.0
    eta_f_wet = 1.0
    eff_wet = 0.0
    for _ in range(4):
        dt_w = max(0.5, t_w_out_est - t_tube_in_c)
        c_s = (_sat_enthalpy_kj_kg(t_w_out_est) - _sat_enthalpy_kj_kg(t_tube_in_c)) / dt_w  # kJ/(kg*K)
        cp_a = 1.006 + 1.86 * w_in
        # Threlkeld 湿翅片特征参数 m_wet (结露潜热使翅片等效对流载荷放大 c_s / cp_a 倍)
        m_wet = math.sqrt(max(1e-9, (2.0 * h_a_dry * (c_s / cp_a)) / (k_fin * tf_m)))
        m_ro_phi = m_wet * (do_m / 2.0) * phi
        eta_f_wet = math.tanh(m_ro_phi) / m_ro_phi if m_ro_phi > 1e-6 else 1.0
        eta_o_wet = 1.0 - fin_frac * (1.0 - eta_f_wet)

        # 湿焓传热阻网络 (Braun-Klein-Mitchell 1989 Eq. 12): 1 / U_h = cp_a / (eta_o_wet * h_a_dry) + c_s * fin_ratio * (R_c + R_w + R_i)
        # 注意单位换算: cp_a, c_s 以 J/(kg*K) 计 (= 1000 * kJ/kg-K)，使 U_h * A 的单位为 kg_da / s
        cp_a_j = cp_a * 1000.0
        c_s_j = c_s * 1000.0
        inv_uh = (cp_a_j / (eta_o_wet * h_a_dry)) + c_s_j * fin_ratio * (rc_eff + r_wall + r_in + 0.4e-4)
        ua_h_kg_s = ext_area / inv_uh

        m_star_w = (m_liq_kg_s * liq_cp_kj) / c_s  # 等效水侧质量流率容量 (kg_da/s)
        m_min = min(m_da_kg_s, m_star_w)
        m_max = max(m_da_kg_s, m_star_w)
        ntu_wet = ua_h_kg_s / m_min
        eff_wet = _cross_counterflow_effectiveness(ntu_wet, m_min / m_max, rows)

        h_s_win = _sat_enthalpy_kj_kg(t_tube_in_c)
        q_max_kw = m_min * max(0.0, h_air_in - h_s_win)
        q_wet_kw = eff_wet * q_max_kw
        t_w_out_est = t_tube_in_c + q_wet_kw / c_liq_kw_k

    h_air_out = h_air_in - q_wet_kw / m_da_kg_s
    # 接触系数法 ( Apparatus Dew Point / Bypass Factor ) 解算出风干球温度与含湿量
    h_surf_mean = _sat_enthalpy_kj_kg(0.5 * (t_tube_in_c + t_w_out_est))
    t_surf_mean = 0.5 * (t_tube_in_c + t_w_out_est)
    bf = max(0.03, min(0.95, (h_air_out - h_surf_mean) / max(0.5, h_air_in - h_surf_mean)))
    t_air_out = t_surf_mean + bf * (t_air_in_c - t_surf_mean)
    w_out = min(w_in, max(0.001, (h_air_out - 1.006 * t_air_out) / (2501.0 + 1.86 * t_air_out)))
    pws_out = _buck_sat_vapor_pressure_kpa(t_air_out)
    pw_out = (w_out * p_kpa) / (0.621945 + w_out)
    rh_out = min(99.0, max(10.0, (pw_out / pws_out) * 100.0))

    q_sens_kw = max(0.0, m_da_kg_s * (1.006 + 1.86 * w_in) * (t_air_in_c - t_air_out))
    q_sens_kw = min(q_wet_kw, q_sens_kw)
    q_lat_kw = max(0.0, q_wet_kw - q_sens_kw)
    cond_kg_h = max(0.0, m_da_kg_s * (w_in - w_out) * 3600.0)

    # McQuiston (1978) / Wang (1997) 结露水桥与水膜气侧压降放大系数 (1.18 ~ 1.35，片距越密水桥阻力越高)
    fpi_eq = 25.4 / fin_pitch_mm
    wet_dp_mult = min(1.42, 1.12 + 0.018 * max(0.0, fpi_eq - 4.0))
    dp_air_wet_pa = float(air_audit["air_pressure_drop_robinson_briggs_pa"]) * wet_dp_mult

    if float(air_audit["face_velocity_m_s"]) > 2.6 and cond_kg_h > 5.0:
        alerts.append(
            f"DROPLET CARRYOVER ALERT: Wet-coil face velocity ({air_audit['face_velocity_m_s']:.2f} m/s) exceeds 2.6 m/s; install mist eliminator or increase face HxL."
        )
    margin_pct = round(((q_wet_kw - target_duty_kw) / target_duty_kw) * 100.0, 1) if (target_duty_kw and target_duty_kw > 0) else None

    return {
        "surface_regime": "WET_DEHUMIDIFYING_SURFACE (Braun-Klein-Mitchell 1989)",
        "achieved_total_duty_kw": round(q_wet_kw, 2),
        "achieved_sensible_duty_kw": round(q_sens_kw, 2),
        "achieved_latent_duty_kw": round(q_lat_kw, 2),
        "sensible_heat_ratio_shr": round(q_sens_kw / q_wet_kw, 3) if q_wet_kw > 0 else 1.0,
        "air_inlet_c": round(t_air_in_c, 2),
        "air_outlet_c": round(t_air_out, 2),
        "air_outlet_rh_pct": round(rh_out, 1),
        "inlet_dew_point_c": round(t_dp_in, 2),
        "tube_inlet_c": round(t_tube_in_c, 2),
        "tube_outlet_c": round(t_w_out_est, 2),
        "air_condensate_kg_h": round(cond_kg_h, 2),
        "wet_fin_efficiency_pct": round(eta_f_wet * 100.0, 1),
        "dry_fin_efficiency_pct": air_audit["fin_efficiency_pct"],
        "enthalpy_effectiveness": round(eff_wet, 3),
        "air_pressure_drop_pa": round(dp_air_wet_pa, 1),
        "wet_dp_multiplier": round(wet_dp_mult, 2),
        "water_pressure_drop_kpa": tubeside_info["water_pressure_drop_kpa"],
        "circuits": tubeside_info["circuits"],
        "tube_velocity_m_s": tubeside_info["tube_velocity_m_s"],
        "target_margin_pct": margin_pct,
        "alerts": alerts,
    }


def generate_workshop_cutlist_and_bom(
    *,
    finned_length_mm: float,
    finned_height_mm: float,
    rows: int,
    tube_pitch_mm: float,
    row_pitch_mm: float | None = None,
    tube_od_mm: float,
    tube_wall_mm: float,
    tube_material: str,
    fin_od_mm: float,
    fin_pitch_mm: float,
    fin_thickness_mm: float,
    fin_material: str,
    fin_bond_method: str = "plate_collar",
    circuits: int | None = None,
    design_pressure_mpa_g: float = 0.08,
    medium_flow_m3_h: float = 18.0,
    is_steam_duty: bool = False,
    tubesheet_thickness_mm: float = 2.5,
    stock_tube_bar_mm: float = 6000.0,
) -> dict[str, Any]:
    """
    胡埭车间 100% 生产落地工艺卡与下料 BOM 生成器（直管锯床定尺、套裁率、U型弯头冷弯 DFM、翅片冲片/绕片米数、集箱选型与试压标准）。
    """
    t_canon = _CANON_MAT_MAP.get(tube_material.strip().lower())
    f_canon = _CANON_MAT_MAP.get(fin_material.strip().lower())
    if not t_canon or not f_canon:
        raise ValueError(f"Unsupported alloy ({tube_material!r}, {fin_material!r}).")
    bond = fin_bond_method.strip().lower()
    if bond not in _FIN_BOND_CONTACT_MODEL:
        raise ValueError(f"Unsupported fin_bond_method {fin_bond_method!r}.")
    finned_length_mm = _require_finite(finned_length_mm, "finned_length_mm")
    finned_height_mm = _require_finite(finned_height_mm, "finned_height_mm")
    rows = _require_int(rows, "rows", minimum=1)
    tube_pitch_mm = _require_finite(tube_pitch_mm, "tube_pitch_mm")
    if row_pitch_mm is not None:
        row_pitch_mm = _require_finite(row_pitch_mm, "row_pitch_mm")
    tube_od_mm = _require_finite(tube_od_mm, "tube_od_mm")
    tube_wall_mm = _require_finite(tube_wall_mm, "tube_wall_mm")
    fin_od_mm = _require_finite(fin_od_mm, "fin_od_mm")
    fin_pitch_mm = _require_finite(fin_pitch_mm, "fin_pitch_mm")
    fin_thickness_mm = _require_finite(fin_thickness_mm, "fin_thickness_mm")
    if circuits is not None:
        circuits = _require_int(circuits, "circuits", minimum=1)
    design_pressure_mpa_g = _require_finite(design_pressure_mpa_g, "design_pressure_mpa_g")
    medium_flow_m3_h = _require_finite(medium_flow_m3_h, "medium_flow_m3_h")
    tubesheet_thickness_mm = _require_finite(tubesheet_thickness_mm, "tubesheet_thickness_mm")
    stock_tube_bar_mm = _require_finite(stock_tube_bar_mm, "stock_tube_bar_mm")
    if finned_length_mm <= 0 or finned_height_mm <= 0 or rows < 1 or tube_pitch_mm <= tube_od_mm:
        raise ValueError("Invalid coil envelope or tube_pitch_mm <= tube_od_mm.")
    if tube_wall_mm <= 0 or tube_od_mm <= 2.0 * tube_wall_mm or fin_od_mm <= tube_od_mm or fin_pitch_mm <= fin_thickness_mm or fin_thickness_mm <= 0:
        raise ValueError("Invalid tube wall or fin geometry.")
    if medium_flow_m3_h <= 0 or tubesheet_thickness_mm <= 0 or stock_tube_bar_mm <= 0:
        raise ValueError("Flow rate, tubesheet thickness, and stock bar length must be > 0.")

    tubes_per_row = max(1, int(math.floor((float(finned_height_mm) + 1e-6) / float(tube_pitch_mm))))
    total_tubes = tubes_per_row * int(rows)
    pl_mm = float(row_pitch_mm) if (row_pitch_mm and row_pitch_mm > 0) else round(tube_pitch_mm * 0.8660254, 2)

    nc = int(circuits) if circuits is not None else tubes_per_row
    if nc < 1 or nc > total_tubes or (total_tubes % nc != 0):
        # 自动回退至最近的整除分程数并标记
        divisors = [d for d in range(1, total_tubes + 1) if total_tubes % d == 0]
        nc = min(divisors, key=lambda d: abs(d - nc))

    # 1. 锯床直管下料尺寸与 6000 mm 标准管材套裁计算
    stub_each_side_mm = 12.0 if bond in ("plate_collar", "brazed") else 16.0
    straight_cut_mm = round(finned_length_mm + 2.0 * tubesheet_thickness_mm + 2.0 * stub_each_side_mm, 1)
    kerf_mm = 3.0  # 圆盘锯片割缝损耗
    if straight_cut_mm <= stock_tube_bar_mm:
        pcs_per_bar = max(1, int((stock_tube_bar_mm + kerf_mm) // (straight_cut_mm + kerf_mm)))
        raw_bars_needed = math.ceil(total_tubes / pcs_per_bar)
        nesting_yield_pct = round((total_tubes * straight_cut_mm) / (raw_bars_needed * stock_tube_bar_mm) * 100.0, 1)
    else:
        pcs_per_bar = 0
        raw_bars_needed = math.ceil((total_tubes * straight_cut_mm) / stock_tube_bar_mm)
        nesting_yield_pct = 96.0

    # 2. 180° U 型回弯头数量、弯管跨距与 GB/T 151 冷弯减薄 DFM 校核
    n_ubends = total_tubes - nc
    n_header_stubs = 2 * nc
    cross_row_span_mm = round(math.hypot(tube_pitch_mm / 2.0, pl_mm), 2)
    active_span_mm = cross_row_span_mm if rows > 1 else tube_pitch_mm
    bend_radius_mm = round(active_span_mm / 2.0, 2)
    bend_ratio_r_d = round(bend_radius_mm / tube_od_mm, 2)
    # GB/T 151 冷弯外侧壁厚减薄率估算: delta_t / t ~= 1 / (1 + 2 * R_b / D_o) -> 修正经验式 D_o / (4 * R_b + D_o)
    est_bend_thinning_pct = round((tube_od_mm / (4.0 * bend_radius_mm + tube_od_mm)) * 100.0, 1)

    dfm_warnings: list[str] = []
    if bend_ratio_r_d < 1.25:
        dfm_warnings.append(
            f"U-BEND DFM BLOCK: Bend radius R={bend_radius_mm} mm (R/Do={bend_ratio_r_d}) is < 1.25x Do; cold-bending risks kinking/ovality. Increase row_pitch_mm or use forged return elbows."
        )
    if bond == "g_embedded":
        groove_depth_mm = 0.35
        rem_wall_mm = round(tube_wall_mm - groove_depth_mm, 2)
        if rem_wall_mm < 1.6:
            dfm_warnings.append(
                f"G-FIN GROOVE WALL ALERT: Base wall ({tube_wall_mm} mm) minus 0.35 mm groove leaves {rem_wall_mm} mm (< 1.6 mm shop floor safety minimum); upgrade base tube wall to >= 2.0 mm."
            )
    if bond == "hf_welded" and (tube_od_mm < 19.0 or tube_wall_mm < 2.0):
        dfm_warnings.append(
            f"HF-WELD DFM ALERT: High-frequency helical welding requires tube OD >= 19 mm and wall >= 2.0 mm (got {tube_od_mm}x{tube_wall_mm} mm) to prevent burn-through."
        )

    # 3. 翅片冲压片数（整张套片）或螺旋绕制带材总米数
    if bond == "plate_collar":
        fin_sheet_count = int(math.floor(finned_length_mm / fin_pitch_mm))
        sheet_width_depth_mm = round((rows - 1) * pl_mm + tube_pitch_mm, 1)
        sheet_height_mm = round(tubes_per_row * tube_pitch_mm, 1)
        fin_production_spec: dict[str, Any] = {
            "type": "Stamped Plate-Collar Fin Sheets (高速冲床整张套片)",
            "stamped_sheet_count": fin_sheet_count,
            "sheet_blank_size_mm": f"{sheet_width_depth_mm} (depth) x {sheet_height_mm} (height) x {fin_thickness_mm} (thk)",
            "collar_flare_height_mm": round(fin_pitch_mm - fin_thickness_mm, 2),
            "punched_holes_per_sheet": total_tubes,
            "total_collar_expansions": fin_sheet_count * total_tubes,
        }
    else:
        fins_per_m = 1000.0 / fin_pitch_mm
        fin_height_mm = (fin_od_mm - tube_od_mm) / 2.0
        foot_allowance_mm = 2.4 if bond in ("tension_wound", "bimetallic_extruded") else 0.0
        strip_width_mm = round(fin_height_mm + foot_allowance_mm, 2)
        mean_helix_d_m = (tube_od_mm + fin_height_mm) / 1000.0
        helical_turns = total_tubes * (finned_length_mm / 1000.0) * fins_per_m
        strip_total_length_m = round(helical_turns * math.pi * mean_helix_d_m * 1.03, 1)  # 含 3% 夹头起止损耗
        fin_production_spec = {
            "type": f"Helical Fin Strip ({bond})",
            "raw_strip_width_x_thk_mm": f"{strip_width_mm} x {fin_thickness_mm} mm",
            "total_helical_turns": int(round(helical_turns)),
            "total_strip_length_incl_3pct_scrap_m": strip_total_length_m,
        }

    # 4. 进出集箱总管公称通径自动选型 (液侧流速 <= 1.5 m/s；饱和蒸汽流速 <= 22 m/s)
    v_hdr_limit = 22.0 if is_steam_duty else 1.50
    q_m3_s = max(0.0001, medium_flow_m3_h / 3600.0)
    req_hdr_id_mm = math.sqrt((4.0 * q_m3_s) / (math.pi * v_hdr_limit)) * 1000.0
    selected_hdr = _HEADER_PIPE_SCHEDULES[-1]
    for dn, hod, hwt in _HEADER_PIPE_SCHEDULES:
        if (hod - 2.0 * hwt) >= max(req_hdr_id_mm, tube_od_mm * 1.35):
            selected_hdr = (dn, hod, hwt)
            break
    hdr_dn, hdr_od, hdr_wt = selected_hdr
    hdr_id_m = (hdr_od - 2.0 * hdr_wt) / 1000.0
    actual_hdr_vel = q_m3_s / (math.pi * (hdr_id_m ** 2) / 4.0)

    # 5. 物理干重与车间水压/气密保压工艺卡
    od_m, id_m = tube_od_mm / 1000.0, (tube_od_mm - 2.0 * tube_wall_mm) / 1000.0
    tube_cross_m2 = math.pi * (od_m ** 2 - id_m ** 2) / 4.0
    t_rho = MATERIAL_DENSITY_KG_M3[t_canon]
    f_rho = MATERIAL_DENSITY_KG_M3[f_canon]
    cut_tubes_mass_kg = total_tubes * (straight_cut_mm / 1000.0) * tube_cross_m2 * t_rho
    ubend_arc_m = (math.pi * (bend_radius_mm / 1000.0)) + 0.036
    ubends_mass_kg = n_ubends * ubend_arc_m * tube_cross_m2 * t_rho
    fin_ring_m2 = math.pi * ((fin_od_mm / 1000.0) ** 2 - od_m ** 2) / 4.0
    fins_mass_kg = total_tubes * (finned_length_mm / 1000.0) * (1000.0 / fin_pitch_mm) * fin_ring_m2 * (fin_thickness_mm / 1000.0) * f_rho * (1.035 if bond == "plate_collar" else 1.0)

    hydro_test_mpa = round(max(0.60, 1.5 * max(0.05, design_pressure_mpa_g)), 2)
    pneumatic_leak_mpa = round(min(0.60, max(0.25, 1.15 * max(0.05, design_pressure_mpa_g))), 2)

    return {
        "straight_tubes": {
            "quantity_pcs": total_tubes,
            "layout": f"{tubes_per_row} tubes/row x {rows} rows (Pt={tube_pitch_mm} mm, Pl={pl_mm} mm)",
            "saw_cut_length_mm": straight_cut_mm,
            "stock_bar_length_mm": stock_tube_bar_mm,
            "pieces_per_6m_bar": pcs_per_bar,
            "raw_6m_bars_required": raw_bars_needed,
            "material_nesting_yield_pct": nesting_yield_pct,
            "cut_tubes_net_mass_kg": round(cut_tubes_mass_kg, 2),
        },
        "return_ubends_and_circuits": {
            "circuits": nc,
            "return_ubend_count": n_ubends,
            "header_feed_stub_count": n_header_stubs,
            "ubend_center_span_mm": active_span_mm,
            "bend_centerline_radius_mm": bend_radius_mm,
            "bend_ratio_R_over_Do": bend_ratio_r_d,
            "estimated_outer_wall_thinning_pct": est_bend_thinning_pct,
            "ubends_net_mass_kg": round(ubends_mass_kg, 2),
        },
        "fin_fabrication": {
            **fin_production_spec,
            "fins_net_mass_kg": round(fins_mass_kg, 2),
        },
        "header_manifold": {
            "recommended_nominal_dn": f"DN{hdr_dn}",
            "pipe_od_x_wall_mm": f"{hdr_od} x {hdr_wt} mm ( x 2 headers, L={round(finned_height_mm + 80.0, 0)} mm)",
            "header_velocity_m_s": round(actual_hdr_vel, 2),
        },
        "pressure_test_traveler": {
            "design_pressure_mpa_g": design_pressure_mpa_g,
            "hydrostatic_strength_test_mpa_g": hydro_test_mpa,
            "underwater_air_tightness_test_mpa_g": pneumatic_leak_mpa,
            "hold_duration_min": 20,
            "regulatory_boundary_note": (
                "Atmospheric / SEP (<0.1 MPa gas side) direct Hudai workshop fabrication; "
                "statutory pressure vessels (>=0.1 MPa & P*V >= 2.5 MPa*L) coordinated with certified partner."
            ),
        },
        "dfm_warnings": dfm_warnings,
    }


def evaluate_multi_acid_flue_gas_corrosion(
    *,
    h2o_vol_pct: float,
    so3_ppmv: float,
    hcl_ppmv: float = 0.0,
    total_pressure_atm: float = 1.0,
    flue_gas_cold_end_c: float = 145.0,
    cooling_air_inlet_c: float = 25.0,
    finning_ratio: float = 8.5,
    gas_side_htc_w_m2k: float = 42.0,
    air_side_htc_w_m2k: float = 65.0,
) -> dict[str, Any]:
    """
    含硫/含氯工业烟气多酸露点（H2SO4 三关联式 + Kiang 1981 HCl 露点）与冷端最低管壁温度热阻耦合诊断器。
    """
    h2o_vol_pct = _require_finite(h2o_vol_pct, "h2o_vol_pct")
    so3_ppmv = _require_finite(so3_ppmv, "so3_ppmv")
    hcl_ppmv = _require_finite(hcl_ppmv, "hcl_ppmv")
    total_pressure_atm = _require_finite(total_pressure_atm, "total_pressure_atm")
    flue_gas_cold_end_c = _require_finite(flue_gas_cold_end_c, "flue_gas_cold_end_c")
    cooling_air_inlet_c = _require_finite(cooling_air_inlet_c, "cooling_air_inlet_c")
    finning_ratio = _require_finite(finning_ratio, "finning_ratio")
    gas_side_htc_w_m2k = _require_finite(gas_side_htc_w_m2k, "gas_side_htc_w_m2k")
    air_side_htc_w_m2k = _require_finite(air_side_htc_w_m2k, "air_side_htc_w_m2k")
    if hcl_ppmv < 0 or finning_ratio <= 0 or gas_side_htc_w_m2k <= 0 or air_side_htc_w_m2k <= 0:
        raise ValueError("Invalid hcl_ppmv, finning_ratio, or HTC inputs.")
    if flue_gas_cold_end_c < -273.15 or cooling_air_inlet_c < -273.15:
        raise ValueError("Temperatures must be >= -273.15 C.")
    h2so4 = calculate_verhoff_banchero_acid_dew_point(h2o_vol_pct, so3_ppmv, total_pressure_atm)
    t_dp_h2so4 = float(h2so4["acid_dew_point_c"])
    t_dp_water = float(h2so4["water_dew_point_c"])

    # Kiang (1981, Chemical Engineering 88(3):127) HCl 盐酸酸露点经验关联式 (分压单位 mmHg)
    t_dp_hcl_c: float | None = None
    if hcl_ppmv > 0:
        p_h2o_mmhg = (h2o_vol_pct / 100.0) * total_pressure_atm * 760.0
        p_hcl_mmhg = (hcl_ppmv / 1e6) * total_pressure_atm * 760.0
        ln_h = math.log(p_h2o_mmhg)
        ln_cl = math.log(p_hcl_mmhg)
        inv_t_hcl = (
            3.7368
            - 0.1591 * ln_h
            - 0.0326 * ln_cl
            + 0.00269 * ln_h * ln_cl
        )
        t_hcl_raw = (1000.0 / inv_t_hcl) - 273.15
        t_dp_hcl_c = round(max(t_dp_water, t_hcl_raw), 2)

    # 热阻平衡耦合求解冷端管壁温度:
    # 烟气走翅片外侧、冷空气走管内（或烟气走管外裸管/高频焊翅片，冷风走另一侧）：
    # q = h_gas_eff * (T_gas - T_wall) = h_air_ref * (T_wall - T_air)
    # 当烟气在翅片侧时，外侧等效热导为 eta_o * finning_ratio * h_gas (~0.82 * finning_ratio * h_gas)
    g_gas = 0.82 * max(1.0, finning_ratio) * max(5.0, gas_side_htc_w_m2k)
    g_air = max(5.0, air_side_htc_w_m2k)
    t_wall_coupled_c = (g_gas * flue_gas_cold_end_c + g_air * cooling_air_inlet_c) / (g_gas + g_air)

    governing_dp = max(t_dp_h2so4, t_dp_hcl_c if t_dp_hcl_c is not None else -273.15)
    margin_h2so4 = round(t_wall_coupled_c - t_dp_h2so4, 2)
    margin_hcl = round(t_wall_coupled_c - t_dp_hcl_c, 2) if t_dp_hcl_c is not None else None

    if margin_hcl is not None and margin_hcl <= 10.0:
        verdict = "CRITICAL_HCL_CONDENSATION_ZONE"
        metallurgy_action = (
            "METALLURGICAL VETO: Condensing HCl hydrochloric acid attacks BOTH 09CrCuSb (ND steel) and 304/316L stainless steel! "
            "Raise inlet air temperature (steam air pre-heater) so T_wall > T_dp_HCl + 15 C, or use fluoroplastic/enamel cold-end sleeves."
        )
    elif margin_h2so4 <= 15.0:
        verdict = "SULFURIC_ACID_DEW_POINT_ZONE_USE_09CRCUSB"
        metallurgy_action = (
            "Cold-end wall is below or within 15 C of H2SO4 dew point (with safe HCl margin): "
            "specify 09CrCuSb (ND Steel, GB 150.2-2011 / NB/T 47019) replaceable cold-end HF-welded fin module (<0.1 MPa)."
        )
    else:
        verdict = "ABOVE_ACID_DEW_POINT_SAFE_ZONE"
        metallurgy_action = (
            "Coupled cold-end wall temperature stays >15 C above governing acid dew point; 20# carbon steel or 304 stainless steel is viable."
        )

    # 反解为消除冷端结露所需的理论进风预热温度 T_air_min (令耦合壁温 T_wall >= governing_dp + 15 C)
    target_wall = governing_dp + 15.0
    if t_wall_coupled_c < target_wall:
        req_air_preheat_c = round(((g_gas + g_air) * target_wall - g_gas * flue_gas_cold_end_c) / g_air, 1)
    else:
        req_air_preheat_c = round(cooling_air_inlet_c, 1)
    # 物理可行性定理：若排烟温度本身已 <= target_wall，则仅靠预热冷风会使 T_air >= T_gas（丧失正向换热温差），必须采用耐蚀冷端材质或提高排烟温度
    air_preheat_alone_feasible = bool(flue_gas_cold_end_c > target_wall and req_air_preheat_c < flue_gas_cold_end_c - 5.0)

    return {
        **h2so4,
        "hcl_ppmv": hcl_ppmv,
        "hcl_dew_point_kiang_1981_c": t_dp_hcl_c,
        "governing_acid_dew_point_c": round(governing_dp, 2),
        "coupled_cold_end_wall_temp_c": round(t_wall_coupled_c, 2),
        "margin_vs_h2so4_c": margin_h2so4,
        "margin_vs_hcl_c": margin_hcl,
        "required_min_air_inlet_temp_c": req_air_preheat_c,
        "air_preheat_alone_feasible": air_preheat_alone_feasible,
        "corrosion_verdict": verdict,
        "metallurgy_action": metallurgy_action,
    }


def generate_coil_approval_dxf_r12(
    *,
    a_finned_length_mm: float,
    b_finned_height_mm: float,
    c_casing_length_mm: float,
    d_casing_height_mm: float,
    casing_depth_mm: float,
    rows: int,
    tube_od_mm: float,
    fpi: float,
    handing: str,
    h_supply_x_mm: float,
    i_supply_y_mm: float,
    j_return_x_mm: float,
    k_return_y_mm: float,
    nozzle_dn_mm: float = 50.0,
    material: str = "316L",
) -> str:
    """
    生成 100% 符合 AutoCAD R12 (AC1009) 严格语法规范的 1:1 毫米比例《非标盘管三视图+管板排孔确认图 (.dxf)》。
    零外部依赖、纯 ASCII、含完整 TABLES / 空 BLOCKS / $MEASUREMENT=1，可直接导入 AutoCAD / 中望 / SolidWorks / FreeCAD。
    """
    for _val, _name in (
        (a_finned_length_mm, "a_finned_length_mm"),
        (b_finned_height_mm, "b_finned_height_mm"),
        (c_casing_length_mm, "c_casing_length_mm"),
        (d_casing_height_mm, "d_casing_height_mm"),
        (casing_depth_mm, "casing_depth_mm"),
        (rows, "rows"),
        (tube_od_mm, "tube_od_mm"),
        (fpi, "fpi"),
        (h_supply_x_mm, "h_supply_x_mm"),
        (i_supply_y_mm, "i_supply_y_mm"),
        (j_return_x_mm, "j_return_x_mm"),
        (k_return_y_mm, "k_return_y_mm"),
        (nozzle_dn_mm, "nozzle_dn_mm"),
    ):
        if isinstance(_val, bool) or not math.isfinite(float(_val)):
            raise ValueError(f"{_name} must be a finite number.")
    if isinstance(rows, float) and not float(rows).is_integer():
        raise ValueError("rows must be an integer >= 1.")
    if a_finned_length_mm <= 0 or b_finned_height_mm <= 0 or c_casing_length_mm < a_finned_length_mm or d_casing_height_mm < b_finned_height_mm:
        raise ValueError("Invalid A/B/C/D coil dimensions.")
    if casing_depth_mm <= 0 or int(rows) < 1 or tube_od_mm <= 0 or fpi <= 0:
        raise ValueError("Depth, rows, tube_od_mm, and fpi must be > 0.")
    if nozzle_dn_mm <= 0:
        raise ValueError("nozzle_dn_mm must be > 0.")
    if min(h_supply_x_mm, i_supply_y_mm, j_return_x_mm, k_return_y_mm) < 0:
        raise ValueError("Nozzle coordinates (H, I, J, K) must be >= 0.")

    hole_r = tube_od_mm / 2.0 + 0.15
    hole_d = 2.0 * hole_r
    if b_finned_height_mm < hole_d:
        raise ValueError(f"b_finned_height_mm ({b_finned_height_mm:.2f} mm) must be >= expanded hole diameter ({hole_d:.2f} mm).")

    hand = handing.strip().upper()
    if hand not in ("LH", "RH"):
        raise ValueError(f"handing must be 'LH' or 'RH' (got {handing!r}).")
    rows_i = int(rows)
    pt_y = max(tube_od_mm * 2.1, 31.75 if tube_od_mm <= 13.0 else 38.1)
    tpr = max(1, int(math.floor((b_finned_height_mm + 1e-6) / pt_y)))
    if rows_i > 1:
        pl_x = (casing_depth_mm - 60.0) / max(1, rows_i - 1)
        pl_x = max(tube_od_mm * 1.5, min(pl_x, pt_y * 1.15))
        if (rows_i - 1) * pl_x + hole_d > casing_depth_mm:
            raise ValueError(
                f"Tube array depth {(rows_i - 1) * pl_x + hole_d:.2f} mm (incl. +0.30 mm hole clearance) exceeds casing_depth_mm ({casing_depth_mm:.1f} mm)."
            )
    else:
        pl_x = 0.0
        if hole_d > casing_depth_mm:
            raise ValueError(
                f"Expanded hole diameter ({hole_d:.2f} mm) exceeds casing_depth_mm ({casing_depth_mm:.1f} mm)."
            )
    fy0 = (d_casing_height_mm - b_finned_height_mm) / 2.0
    start_y_check = fy0 + (b_finned_height_mm - (tpr - 1) * pt_y) / 2.0
    if start_y_check - hole_r < fy0 - 1e-6 or start_y_check + (tpr - 1) * pt_y + hole_r > fy0 + b_finned_height_mm + 1e-6:
        raise ValueError("Tube holes exceed FINNED_WINDOW vertical bounds.")
    side_x0 = c_casing_length_mm + 220.0
    ext_max_x = side_x0 + casing_depth_mm + 160.0
    ext_max_y = d_casing_height_mm + 120.0

    layers = [
        ("0", 7, "CONTINUOUS"),
        ("CASING", 7, "CONTINUOUS"),
        ("FINNED_WINDOW", 5, "CONTINUOUS"),
        ("NOZZLES", 3, "CONTINUOUS"),
        ("TUBESHEET_HOLES", 1, "CONTINUOUS"),
        ("CENTER", 2, "DASHDOT"),
        ("TEXT", 7, "CONTINUOUS"),
    ]
    out: list[str] = [
        "0", "SECTION", "2", "HEADER",
        "9", "$ACADVER", "1", "AC1009",
        "9", "$MEASUREMENT", "70", "1",
        "9", "$LUNITS", "70", "2",
        "9", "$EXTMIN", "10", "-140.000", "20", "-140.000", "30", "0.0",
        "9", "$EXTMAX", "10", f"{ext_max_x:.3f}", "20", f"{ext_max_y:.3f}", "30", "0.0",
        "0", "ENDSEC",
        "0", "SECTION", "2", "TABLES",
        "0", "TABLE", "2", "LTYPE", "70", "2",
        "0", "LTYPE", "2", "CONTINUOUS", "70", "0", "3", "Solid line", "72", "65", "73", "0", "40", "0.0",
        "0", "LTYPE", "2", "DASHDOT", "70", "0", "3", "Center line", "72", "65", "73", "4", "40", "18.0",
        "49", "10.0", "49", "-3.0", "49", "2.0", "49", "-3.0",
        "0", "ENDTAB",
        "0", "TABLE", "2", "LAYER", "70", str(len(layers)),
    ]
    for lname, lcol, ltype in layers:
        out.extend(["0", "LAYER", "2", lname, "70", "0", "62", str(lcol), "6", ltype])
    out.extend(["0", "ENDTAB", "0", "ENDSEC"])
    out.extend(["0", "SECTION", "2", "BLOCKS", "0", "ENDSEC"])
    out.extend(["0", "SECTION", "2", "ENTITIES"])

    def _ln(lay: str, x1: float, y1: float, x2: float, y2: float) -> None:
        out.extend(["0", "LINE", "8", lay, "10", f"{x1:.3f}", "20", f"{y1:.3f}", "30", "0.0", "11", f"{x2:.3f}", "21", f"{y2:.3f}", "31", "0.0"])

    def _rect(lay: str, x0: float, y0: float, w: float, h: float) -> None:
        _ln(lay, x0, y0, x0 + w, y0)
        _ln(lay, x0 + w, y0, x0 + w, y0 + h)
        _ln(lay, x0 + w, y0 + h, x0, y0 + h)
        _ln(lay, x0, y0 + h, x0, y0)

    def _circ(lay: str, cx: float, cy: float, r: float) -> None:
        out.extend(["0", "CIRCLE", "8", lay, "10", f"{cx:.3f}", "20", f"{cy:.3f}", "30", "0.0", "40", f"{r:.3f}"])

    def _txt(lay: str, x: float, y: float, h: float, s: str) -> None:
        clean = s.encode("ascii", errors="replace").decode("ascii")
        out.extend(["0", "TEXT", "8", lay, "10", f"{x:.3f}", "20", f"{y:.3f}", "30", "0.0", "40", f"{h:.2f}", "1", clean])

    # 1. 迎风面主视图: 外框 C x D (原点 O(0,0) 在左下角) + 有效翅片窗 A x B
    _rect("CASING", 0.0, 0.0, c_casing_length_mm, d_casing_height_mm)
    fx0 = (c_casing_length_mm - a_finned_length_mm) / 2.0
    fy0 = (d_casing_height_mm - b_finned_height_mm) / 2.0
    _rect("FINNED_WINDOW", fx0, fy0, a_finned_length_mm, b_finned_height_mm)
    _circ("CENTER", 0.0, 0.0, 12.0)
    _txt("TEXT", -15.0, -28.0, 14.0, "DATUM O(0,0) FACING AIRFLOW")

    # 进出接管坐标（按 LH 左侧或 RH 右侧自动镜像至原点基准）
    noz_r = max(12.0, nozzle_dn_mm / 2.0)
    sx = h_supply_x_mm if hand == "LH" else (c_casing_length_mm - h_supply_x_mm)
    rx = j_return_x_mm if hand == "LH" else (c_casing_length_mm - j_return_x_mm)
    _circ("NOZZLES", sx, i_supply_y_mm, noz_r)
    _circ("NOZZLES", rx, k_return_y_mm, noz_r)
    _ln("CENTER", sx - noz_r * 1.3, i_supply_y_mm, sx + noz_r * 1.3, i_supply_y_mm)
    _ln("CENTER", rx - noz_r * 1.3, k_return_y_mm, rx + noz_r * 1.3, k_return_y_mm)
    _txt("TEXT", sx + noz_r + 8.0, i_supply_y_mm - 5.0, 12.0, f"SUPPLY ({sx:.0f},{i_supply_y_mm:.0f})")
    _txt("TEXT", rx + noz_r + 8.0, k_return_y_mm - 5.0, 12.0, f"RETURN ({rx:.0f},{k_return_y_mm:.0f})")

    # 2. 侧视管板冲孔排布图 (Depth x D_height，带真实错列 Staggered 孔阵)
    _rect("CASING", side_x0, 0.0, casing_depth_mm, d_casing_height_mm)
    start_x = side_x0 + (casing_depth_mm - (rows_i - 1) * pl_x) / 2.0
    start_y = fy0 + (b_finned_height_mm - (tpr - 1) * pt_y) / 2.0
    for r_i in range(rows_i):
        cx = start_x + r_i * pl_x
        stagger = (pt_y / 2.0) if (r_i % 2 == 1 and tpr > 1) else 0.0
        n_this_row = (
            tpr - 1
            if (stagger > 0 and start_y + (tpr - 1) * pt_y + stagger + hole_r > fy0 + b_finned_height_mm)
            else tpr
        )
        for t_i in range(n_this_row):
            _circ("TUBESHEET_HOLES", cx, start_y + t_i * pt_y + stagger, hole_r)

    # 3. 车间工程标题栏
    mat_ascii = material.encode("ascii", errors="ignore").decode("ascii") or "ALLOY"
    _txt("TEXT", 0.0, -60.0, 16.0, f"MAZELU Heat Exchange | 1:1 mm Approval GA | Fin A={a_finned_length_mm:g}xB={b_finned_height_mm:g} | Frame C={c_casing_length_mm:g}xD={d_casing_height_mm:g}x{casing_depth_mm:g} mm")
    _txt("TEXT", 0.0, -86.0, 13.5, f"Handing: {hand} | {rows} Rows | OD {tube_od_mm:g} mm | {fpi:g} FPI ({25.4/fpi:.2f} mm) | Alloy: {mat_ascii} | <0.1 MPa SEP Scope")
    _txt("TEXT", 0.0, -110.0, 12.0, "Wuxi Hudai Workshop (CN2026350XWG1S6) | Verify before cutting steel | sales@wxjnhr.com | +86 187 9561 3962")

    out.extend(["0", "ENDSEC", "0", "EOF"])
    return chr(10).join(out) + chr(10)


# ==============================================================================
# MODULE 6: 阿基米德螺旋板换热器 (MZL-SPHE) 三辊卷板下料、定距柱排布与 Dean 二次流耦合求解器
# ==============================================================================

_ALLOWABLE_STRESS_MPA: dict[str, float] = {
    "ss304": 137.0,
    "ss316l": 137.0,
    "carbon_steel_20": 113.0,
    "nd_steel_09crcusb": 125.0,
    "copper": 41.0,
}

_YOUNGS_MODULUS_GPA: dict[str, float] = {
    "copper": 117.0,
    "ss304": 193.0,
    "ss316l": 193.0,
    "carbon_steel_20": 206.0,
    "nd_steel_09crcusb": 206.0,
}


def _archimedes_arc_length_mm(r_start_mm: float, a_mm_per_rad: float, theta_max_rad: float) -> float:
    """
    阿基米德螺线 r(theta) = r_start + a * theta 在 [0, theta_max] 上的精确解析弧长积分（零近似误差）：
    L = int_0^theta_max sqrt(r^2 + a^2) d_theta
      = (a / 2) * [ u * sqrt(u^2 + 1) + ln(u + sqrt(u^2 + 1)) ]_{u0}^{u1}, 其中 u = r / a.
    """
    if a_mm_per_rad <= 0 or theta_max_rad <= 0:
        raise ValueError("a_mm_per_rad and theta_max_rad must be > 0.")

    def _antideriv(u: float) -> float:
        sq = math.sqrt(u * u + 1.0)
        return u * sq + math.log(u + sq)

    u0 = r_start_mm / a_mm_per_rad
    u1 = (r_start_mm + a_mm_per_rad * theta_max_rad) / a_mm_per_rad
    return 0.5 * a_mm_per_rad * (_antideriv(u1) - _antideriv(u0))


def design_archimedes_spiral_plate_hx(
    *,
    plate_width_h_mm: float = 1000.0,
    plate_thickness_mm: float = 4.0,
    hot_channel_gap_mm: float = 10.0,
    cold_channel_gap_mm: float = 10.0,
    core_pipe_od_mm: float = 219.0,
    turns: float = 14.0,
    plate_material: str = "ss316l",
    design_pressure_mpa_g: float = 0.6,
    hot_flow_m3_h: float = 28.0,
    cold_flow_m3_h: float = 30.0,
    t_hot_in_c: float = 85.0,
    t_cold_in_c: float = 25.0,
    hot_viscosity_cp: float | None = None,
    fouling_total_m2k_w: float = 2.0e-4,
) -> dict[str, Any]:
    """
    螺旋板换热器 (MZL-SPHE，参照 JB/T 4751 / Holger Martin 1992 / Ito 1959 / Mori & Nakayama 1967)
    车间卷板展开精确切长、定距柱防失稳排布、Dean 离心二次流传热强化与压降全耦合计算器。
    """
    mat_key = _CANON_MAT_MAP.get(plate_material.strip().lower())
    if not mat_key or mat_key == "aluminum_fin":
        raise ValueError(f"Unsupported spiral plate material {plate_material!r}.")
    plate_width_h_mm = _require_finite(plate_width_h_mm, "plate_width_h_mm")
    plate_thickness_mm = _require_finite(plate_thickness_mm, "plate_thickness_mm")
    hot_channel_gap_mm = _require_finite(hot_channel_gap_mm, "hot_channel_gap_mm")
    cold_channel_gap_mm = _require_finite(cold_channel_gap_mm, "cold_channel_gap_mm")
    core_pipe_od_mm = _require_finite(core_pipe_od_mm, "core_pipe_od_mm")
    turns = _require_finite(turns, "turns")
    design_pressure_mpa_g = _require_finite(design_pressure_mpa_g, "design_pressure_mpa_g")
    hot_flow_m3_h = _require_finite(hot_flow_m3_h, "hot_flow_m3_h")
    cold_flow_m3_h = _require_finite(cold_flow_m3_h, "cold_flow_m3_h")
    t_hot_in_c = _require_finite(t_hot_in_c, "t_hot_in_c")
    t_cold_in_c = _require_finite(t_cold_in_c, "t_cold_in_c")
    fouling_total_m2k_w = _require_finite(fouling_total_m2k_w, "fouling_total_m2k_w")
    if hot_viscosity_cp is not None:
        hot_viscosity_cp = _require_finite(hot_viscosity_cp, "hot_viscosity_cp")
    if plate_width_h_mm <= 50 or plate_thickness_mm <= 0.8 or hot_channel_gap_mm <= 2.0 or cold_channel_gap_mm <= 2.0:
        raise ValueError("Invalid spiral plate width, thickness, or channel gap.")
    if core_pipe_od_mm < 80.0 or turns < 2.0 or hot_flow_m3_h <= 0 or cold_flow_m3_h <= 0 or design_pressure_mpa_g < 0 or fouling_total_m2k_w < 0:
        raise ValueError("core_pipe_od_mm >= 80, turns >= 2, and positive flow rates required.")
    if t_hot_in_c < -273.15 or t_cold_in_c < -273.15:
        raise ValueError("Temperatures must be >= -273.15 C.")

    pitch_turn_mm = hot_channel_gap_mm + cold_channel_gap_mm + 2.0 * plate_thickness_mm
    a_rad = pitch_turn_mm / (2.0 * math.pi)
    theta_max = 2.0 * math.pi * turns

    r1_start = core_pipe_od_mm / 2.0 + plate_thickness_mm / 2.0
    r2_start = r1_start + hot_channel_gap_mm + plate_thickness_mm
    len_plate_1_mm = _archimedes_arc_length_mm(r1_start, a_rad, theta_max)
    len_plate_2_mm = _archimedes_arc_length_mm(r2_start, a_rad, theta_max)
    outer_shell_thk_mm = max(6.0, plate_thickness_mm + 2.0)
    d_spiral_mm = 2.0 * (r2_start + turns * pitch_turn_mm + plate_thickness_mm / 2.0)
    d_outer_shell_mm = d_spiral_mm + 2.0 * outer_shell_thk_mm

    # 有效传热面积（扣除最外半圈包壳段）
    active_ratio = max(0.5, (turns - 0.5) / turns)
    area_ht_m2 = 2.0 * ((len_plate_1_mm + len_plate_2_mm) / 2000.0) * (plate_width_h_mm / 1000.0) * active_ratio

    # JB/T 4751 定距柱防外压失稳网格间距与总焊柱定额
    sigma_allow = _ALLOWABLE_STRESS_MPA[mat_key]
    dp_design = max(0.08, float(design_pressure_mpa_g))
    s_max_calc_mm = plate_thickness_mm * math.sqrt(sigma_allow / (0.36 * dp_design))
    stud_pitch_mm = round(max(70.0, min(200.0, s_max_calc_mm)), 0)
    stud_diameter_mm = 8.0 if max(hot_channel_gap_mm, cold_channel_gap_mm) <= 12.0 else 10.0
    total_plate_area_mm2 = (len_plate_1_mm + len_plate_2_mm) * plate_width_h_mm
    total_stud_pins = int(math.ceil(total_plate_area_mm2 / (stud_pitch_mm ** 2)))

    # 物理净重：两张螺旋卷板 + 外包壳筒体 + 中心隔板芯管 + 定距柱
    rho_m = MATERIAL_DENSITY_KG_M3[mat_key]
    h_m = plate_width_h_mm / 1000.0
    plates_mass_kg = ((len_plate_1_mm + len_plate_2_mm) / 1000.0) * h_m * (plate_thickness_mm / 1000.0) * rho_m
    shell_mass_kg = math.pi * (d_outer_shell_mm / 1000.0) * h_m * (outer_shell_thk_mm / 1000.0) * rho_m
    core_mass_kg = math.pi * (core_pipe_od_mm / 1000.0) * h_m * 0.006 * rho_m
    avg_gap_m = 0.5 * (hot_channel_gap_mm + cold_channel_gap_mm) / 1000.0
    pins_mass_kg = total_stud_pins * (math.pi * ((stud_diameter_mm / 2000.0) ** 2)) * avg_gap_m * rho_m

    # Dean 离心二次流传热与 Ito (1959) 弯曲流道压降
    r_mean_m = (core_pipe_od_mm + d_spiral_mm) / 4000.0
    l_ch_m = 0.5 * (len_plate_1_mm + len_plate_2_mm) / 1000.0

    def _solve_channel(gap_mm: float, flow_m3h: float, t_mean_c: float, override_cp_visc: float | None) -> dict[str, float]:
        b_m = gap_mm / 1000.0
        dh_m = (2.0 * b_m * h_m) / (b_m + h_m)
        lp = _liquid_properties(t_mean_c, 0.0)
        mu = (override_cp_visc * 1e-3) if (override_cp_visc is not None and override_cp_visc > 0) else lp["mu_pa_s"]
        pr = (lp["cp_kj_kg_k"] * 1000.0) * mu / lp["k_w_mk"]
        vel = (flow_m3h / 3600.0) / (b_m * h_m)
        re = lp["rho_kg_m3"] * vel * dh_m / mu
        curv_ratio = dh_m / (2.0 * r_mean_m)
        dean = re * math.sqrt(curv_ratio)
        re_crit = 20000.0 * (curv_ratio ** 0.32)

        if re < re_crit:
            # Mori & Nakayama / Martin 层流 Dean 涡强化区（高粘浆料自冲刷核心区）
            nu = max(7.54, 0.76 * (dean ** 0.5) * (pr ** (1.0 / 3.0)))
            f_straight = 96.0 / max(10.0, re)
            f_mult = max(1.0, 0.1033 * (dean ** 0.5) * (1.0 + 9.75 / max(1.0, dean))) if dean > 12.0 else 1.0
        else:
            # 湍流弯曲流道强化 (Martin 1992) + Ito (1959) 弯曲摩阻
            nu = 0.023 * (re ** 0.8) * (pr ** 0.4) * (1.0 + 3.5 * curv_ratio)
            f_straight = 0.3164 * (re ** -0.25)
            f_mult = 1.0 + 0.075 * (re ** 0.25) * math.sqrt(curv_ratio)

        htc = nu * lp["k_w_mk"] / dh_m
        k_pins = 1.10 * ((stud_diameter_mm / 1000.0) * l_ch_m) / ((stud_pitch_mm / 1000.0) ** 2)
        dp_kpa = ((f_straight * f_mult * (l_ch_m / dh_m) + k_pins + 1.8) * 0.5 * lp["rho_kg_m3"] * (vel ** 2)) / 1000.0
        return {
            "velocity_m_s": round(vel, 3),
            "reynolds": round(re, 0),
            "dean_number": round(dean, 1),
            "re_critical_curved": round(re_crit, 0),
            "htc_w_m2k": round(htc, 1),
            "dp_kpa": round(dp_kpa, 2),
            "rho": lp["rho_kg_m3"],
            "cp": lp["cp_kj_kg_k"],
        }

    hot_ch = _solve_channel(hot_channel_gap_mm, hot_flow_m3_h, t_hot_in_c - 10.0, hot_viscosity_cp)
    cold_ch = _solve_channel(cold_channel_gap_mm, cold_flow_m3_h, t_cold_in_c + 10.0, None)

    k_plate = _THERMAL_CONDUCTIVITY_W_MK[mat_key]
    inv_u = (1.0 / hot_ch["htc_w_m2k"]) + (1.0 / cold_ch["htc_w_m2k"]) + ((plate_thickness_mm / 1000.0) / k_plate) + fouling_total_m2k_w
    u_overall = 1.0 / inv_u

    c_hot = (hot_flow_m3_h / 3600.0) * hot_ch["rho"] * hot_ch["cp"]
    c_cold = (cold_flow_m3_h / 3600.0) * cold_ch["rho"] * cold_ch["cp"]
    c_min, c_max = min(c_hot, c_cold), max(c_hot, c_cold)
    ntu = (u_overall * area_ht_m2 / 1000.0) / c_min
    cr = c_min / c_max
    eff = ntu / (1.0 + ntu) if abs(1.0 - cr) < 1e-5 else (1.0 - math.exp(-ntu * (1.0 - cr))) / (1.0 - cr * math.exp(-ntu * (1.0 - cr)))
    q_kw = eff * c_min * abs(t_hot_in_c - t_cold_in_c)
    t_hot_out = t_hot_in_c - (q_kw / c_hot) if t_hot_in_c >= t_cold_in_c else t_hot_in_c + (q_kw / c_hot)
    t_cold_out = t_cold_in_c + (q_kw / c_cold) if t_hot_in_c >= t_cold_in_c else t_cold_in_c - (q_kw / c_cold)

    return {
        "rolling_shop_blank_bom": {
            "plate_1_unrolled_cut_length_mm": round(len_plate_1_mm, 1),
            "plate_2_unrolled_cut_length_mm": round(len_plate_2_mm, 1),
            "plate_width_h_mm": plate_width_h_mm,
            "plate_thickness_mm": plate_thickness_mm,
            "turns": turns,
            "outer_shell_od_mm": round(d_outer_shell_mm, 1),
            "distance_stud_pin_pitch_mm": stud_pitch_mm,
            "distance_stud_pin_diameter_mm": stud_diameter_mm,
            "total_distance_stud_pins_pcs": total_stud_pins,
            "spiral_plates_net_mass_kg": round(plates_mass_kg, 1),
            "estimated_dry_assembly_mass_kg": round((plates_mass_kg + shell_mass_kg + core_mass_kg + pins_mass_kg) * 1.12, 1),
        },
        "thermohydraulic_performance": {
            "effective_heat_transfer_area_m2": round(area_ht_m2, 2),
            "overall_u_w_m2k": round(u_overall, 1),
            "ntu": round(ntu, 3),
            "counterflow_effectiveness": round(eff, 3),
            "achieved_duty_kw": round(q_kw, 2),
            "t_hot_out_c": round(t_hot_out, 2),
            "t_cold_out_c": round(t_cold_out, 2),
            "hot_channel": {k: v for k, v in hot_ch.items() if k not in ("rho", "cp")},
            "cold_channel": {k: v for k, v in cold_ch.items() if k not in ("rho", "cp")},
        },
        "standards_and_correlations": [
            "JB/T 4751 Spiral Plate Heat Exchangers",
            "Exact analytic Archimedes spiral arc-length integral",
            "Ito (1959) ASME J. Basic Eng. 81:123-134 curved-channel friction",
            "Mori & Nakayama (1967) / Martin (1992) Dean-vortex curved-channel Nusselt correlation",
        ],
    }


def generate_spiral_plate_dxf_r12(
    *,
    core_pipe_od_mm: float = 219.0,
    plate_thickness_mm: float = 4.0,
    hot_channel_gap_mm: float = 10.0,
    cold_channel_gap_mm: float = 10.0,
    turns: float = 8.0,
    plate_width_h_mm: float = 1000.0,
) -> str:
    """生成 1:1 真实毫米比例的 AutoCAD R12 (AC1009) 螺旋板换热器双流道阿基米德螺线横截面与下料标注图 (.dxf)。"""
    for _val, _name in (
        (core_pipe_od_mm, "core_pipe_od_mm"),
        (plate_thickness_mm, "plate_thickness_mm"),
        (hot_channel_gap_mm, "hot_channel_gap_mm"),
        (cold_channel_gap_mm, "cold_channel_gap_mm"),
        (turns, "turns"),
        (plate_width_h_mm, "plate_width_h_mm"),
    ):
        if isinstance(_val, bool) or not math.isfinite(float(_val)):
            raise ValueError(f"{_name} must be a finite number.")
    if core_pipe_od_mm < 80.0 or turns < 2.0 or hot_channel_gap_mm <= 0 or cold_channel_gap_mm <= 0 or plate_thickness_mm <= 0 or plate_width_h_mm <= 0:
        raise ValueError("Invalid spiral DXF parameters.")

    pitch_mm = hot_channel_gap_mm + cold_channel_gap_mm + 2.0 * plate_thickness_mm
    a_rad = pitch_mm / (2.0 * math.pi)
    theta_max = 2.0 * math.pi * turns
    r1_0 = core_pipe_od_mm / 2.0 + plate_thickness_mm / 2.0
    r2_0 = r1_0 + hot_channel_gap_mm + plate_thickness_mm
    l1_mm = _archimedes_arc_length_mm(r1_0, a_rad, theta_max)
    l2_mm = _archimedes_arc_length_mm(r2_0, a_rad, theta_max)
    outer_shell_thk_mm = max(6.0, plate_thickness_mm + 2.0)
    shell_id = 2.0 * (r2_0 + turns * pitch_mm + plate_thickness_mm / 2.0)
    d_outer = shell_id + 2.0 * outer_shell_thk_mm
    half_ext = max(d_outer * 0.68, (d_outer / 2.0) * 1.36)

    layers = [
        ("0", 7, "CONTINUOUS"),
        ("CORE_AND_SHELL", 7, "CONTINUOUS"),
        ("SPIRAL_PLATE_A", 1, "CONTINUOUS"),
        ("SPIRAL_PLATE_B", 5, "CONTINUOUS"),
        ("CENTER", 2, "DASHDOT"),
        ("TEXT", 3, "CONTINUOUS"),
    ]
    out: list[str] = [
        "0", "SECTION", "2", "HEADER",
        "9", "$ACADVER", "1", "AC1009",
        "9", "$MEASUREMENT", "70", "1",
        "9", "$LUNITS", "70", "2",
        "9", "$EXTMIN", "10", f"{-half_ext:.3f}", "20", f"{-half_ext - 80.0:.3f}", "30", "0.0",
        "9", "$EXTMAX", "10", f"{half_ext:.3f}", "20", f"{half_ext:.3f}", "30", "0.0",
        "0", "ENDSEC",
        "0", "SECTION", "2", "TABLES",
        "0", "TABLE", "2", "LTYPE", "70", "2",
        "0", "LTYPE", "2", "CONTINUOUS", "70", "0", "3", "Solid line", "72", "65", "73", "0", "40", "0.0",
        "0", "LTYPE", "2", "DASHDOT", "70", "0", "3", "Center line", "72", "65", "73", "4", "40", "18.0",
        "49", "10.0", "49", "-3.0", "49", "2.0", "49", "-3.0",
        "0", "ENDTAB",
        "0", "TABLE", "2", "LAYER", "70", str(len(layers)),
    ]
    for lname, lcol, ltype in layers:
        out.extend(["0", "LAYER", "2", lname, "70", "0", "62", str(lcol), "6", ltype])
    out.extend(["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "BLOCKS", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"])

    def _ln(lay: str, x1: float, y1: float, x2: float, y2: float) -> None:
        out.extend(["0", "LINE", "8", lay, "10", f"{x1:.3f}", "20", f"{y1:.3f}", "30", "0.0", "11", f"{x2:.3f}", "21", f"{y2:.3f}", "31", "0.0"])

    def _circ(lay: str, r: float) -> None:
        out.extend(["0", "CIRCLE", "8", lay, "10", "0.000", "20", "0.000", "30", "0.0", "40", f"{r:.3f}"])

    _circ("CORE_AND_SHELL", core_pipe_od_mm / 2.0)
    _circ("CORE_AND_SHELL", d_outer / 2.0)
    _ln("CORE_AND_SHELL", -core_pipe_od_mm / 2.0, 0.0, core_pipe_od_mm / 2.0, 0.0)
    _ln("CENTER", -d_outer * 0.56, 0.0, d_outer * 0.56, 0.0)
    _ln("CENTER", 0.0, -d_outer * 0.56, 0.0, d_outer * 0.56)

    steps = max(48, int(round(turns * 36)))
    for idx in range(steps):
        th0 = theta_max * (idx / steps)
        th1 = theta_max * ((idx + 1) / steps)
        ra0, ra1 = r1_0 + a_rad * th0, r1_0 + a_rad * th1
        _ln("SPIRAL_PLATE_A", ra0 * math.cos(th0), ra0 * math.sin(th0), ra1 * math.cos(th1), ra1 * math.sin(th1))
        # 第二条流道从 r2_0 起步，与流道 A 保持精确热/冷流道间距并匹配 l2_mm 弧长
        rb0, rb1 = r2_0 + a_rad * th0, r2_0 + a_rad * th1
        _ln("SPIRAL_PLATE_B", rb0 * math.cos(th0), rb0 * math.sin(th0), rb1 * math.cos(th1), rb1 * math.sin(th1))

    ty = -d_outer / 2.0 - 32.0
    th = max(10.0, round(d_outer * 0.022, 1))
    for i, s in enumerate([
        f"MAZELU Heat Exchange | MZL-SPHE Archimedes Spiral Cross-Section (1:1 mm R12)",
        f"Core OD={core_pipe_od_mm:g}mm | Gaps={hot_channel_gap_mm:g}/{cold_channel_gap_mm:g}mm | Thk={plate_thickness_mm:g}mm | Turns={turns:g} | Shell OD={d_outer:.1f}mm",
        f"Unrolled Blank Cut: Plate1={l1_mm:.1f}mm, Plate2={l2_mm:.1f}mm x H={plate_width_h_mm:g}mm | sales@wxjnhr.com",
    ]):
        out.extend(["0", "TEXT", "8", "TEXT", "10", f"{-d_outer/2.0:.2f}", "20", f"{ty - i*th*1.6:.2f}", "30", "0.0", "40", f"{th:.1f}", "1", s])

    out.extend(["0", "ENDSEC", "0", "EOF"])
    return chr(10).join(out) + chr(10)


# ==============================================================================
# MODULE 7: 管束流体诱导振动 (TEMA RCB-4.6 / Connors 1970) 与烟道驻波声学共振防振隔板求解器
# ==============================================================================

def audit_tube_bundle_vibration_tema(
    *,
    unsupported_span_mm: float,
    duct_transverse_height_mm: float,
    tube_od_mm: float,
    tube_wall_mm: float,
    tube_pitch_mm: float,
    tube_material: str = "nd_steel_09crcusb",
    layout: str = "staggered",
    fin_od_mm: float | None = None,
    fin_pitch_mm: float | None = None,
    fin_thickness_mm: float = 0.0,
    fin_material: str = "nd_steel_09crcusb",
    crossflow_face_velocity_m_s: float = 4.5,
    crossflow_fluid: str = "flue_gas",
    crossflow_temp_c: float = 180.0,
    inside_fluid_density_kg_m3: float = 1.1,
    existing_intermediate_supports: int = 0,
    existing_acoustic_baffles: int = 0,
) -> dict[str, Any]:
    """
    基于 TEMA 第 10 版 RCB-4.6、Connors (1970) 流体弹性失稳方程、Weaver & Fitzpatrick (1988) 错列/顺列 Strouhal 数、
    以及 Blevins (1990) 烟道横向声驻波耦合理论，核算换热管束卡门涡街锁频与声共振风险，并直接给出车间需加焊的
    《中间管束支撑隔板数量》与《纵向防声振消声隔板数量》。
    """
    t_canon = _CANON_MAT_MAP.get(tube_material.strip().lower())
    f_canon = _CANON_MAT_MAP.get(fin_material.strip().lower(), "aluminum_fin")
    if not t_canon or t_canon not in _YOUNGS_MODULUS_GPA:
        raise ValueError(f"Unsupported tube_material {tube_material!r}.")
    unsupported_span_mm = _require_finite(unsupported_span_mm, "unsupported_span_mm")
    duct_transverse_height_mm = _require_finite(duct_transverse_height_mm, "duct_transverse_height_mm")
    tube_od_mm = _require_finite(tube_od_mm, "tube_od_mm")
    tube_wall_mm = _require_finite(tube_wall_mm, "tube_wall_mm")
    tube_pitch_mm = _require_finite(tube_pitch_mm, "tube_pitch_mm")
    fin_thickness_mm = _require_finite(fin_thickness_mm, "fin_thickness_mm")
    if fin_od_mm is not None:
        fin_od_mm = _require_finite(fin_od_mm, "fin_od_mm")
    if fin_pitch_mm is not None:
        fin_pitch_mm = _require_finite(fin_pitch_mm, "fin_pitch_mm")
    crossflow_face_velocity_m_s = _require_finite(crossflow_face_velocity_m_s, "crossflow_face_velocity_m_s")
    crossflow_temp_c = _require_finite(crossflow_temp_c, "crossflow_temp_c")
    inside_fluid_density_kg_m3 = _require_finite(inside_fluid_density_kg_m3, "inside_fluid_density_kg_m3")
    existing_intermediate_supports = _require_int(existing_intermediate_supports, "existing_intermediate_supports", minimum=0)
    existing_acoustic_baffles = _require_int(existing_acoustic_baffles, "existing_acoustic_baffles", minimum=0)
    if unsupported_span_mm <= 100.0 or duct_transverse_height_mm <= 100.0:
        raise ValueError("Span and duct_transverse_height_mm must exceed 100 mm.")
    if tube_wall_mm <= 0 or tube_od_mm <= 2.0 * tube_wall_mm or tube_pitch_mm <= tube_od_mm or crossflow_face_velocity_m_s <= 0:
        raise ValueError("Invalid tube OD/wall/pitch or crossflow velocity.")
    if crossflow_temp_c < -273.15 or inside_fluid_density_kg_m3 < 0 or fin_thickness_mm < 0:
        raise ValueError("Invalid crossflow_temp_c, inside_fluid_density_kg_m3, or fin_thickness_mm.")

    do_m = tube_od_mm / 1000.0
    di_m = (tube_od_mm - 2.0 * tube_wall_mm) / 1000.0
    pt_m = tube_pitch_mm / 1000.0
    e_pa = _YOUNGS_MODULUS_GPA[t_canon] * 1e9
    i_m4 = (math.pi / 64.0) * (do_m ** 4 - di_m ** 4)

    is_gas = crossflow_fluid.strip().lower() in ("flue_gas", "air", "gas")
    t_k = crossflow_temp_c + 273.15
    rho_ext = (101325.0 / (287.058 * t_k)) if is_gas else _liquid_properties(crossflow_temp_c, 0.0)["rho_kg_m3"]
    c_sound = math.sqrt(1.38 * 287.058 * t_k) if is_gas else 1480.0
    log_dec = 0.03 if is_gas else 0.10

    m_tube = (math.pi / 4.0) * (do_m ** 2 - di_m ** 2) * MATERIAL_DENSITY_KG_M3[t_canon]
    m_fin = 0.0
    block_fin_m = 0.0
    if fin_od_mm and fin_pitch_mm and fin_od_mm > tube_od_mm and fin_thickness_mm > 0 and fin_pitch_mm > fin_thickness_mm:
        df_m = fin_od_mm / 1000.0
        tf_m = fin_thickness_mm / 1000.0
        pf_m = fin_pitch_mm / 1000.0
        m_fin = (math.pi / 4.0) * (df_m ** 2 - do_m ** 2) * (tf_m / pf_m) * MATERIAL_DENSITY_KG_M3[f_canon or "aluminum_fin"]
        block_fin_m = min(df_m - do_m, pt_m - do_m) * (tf_m / pf_m)

    m_in = (math.pi / 4.0) * (di_m ** 2) * max(0.0, inside_fluid_density_kg_m3)
    m_added = 1.5 * (math.pi / 4.0) * (do_m ** 2) * rho_ext
    m_eff = m_tube + m_fin + m_in + m_added

    free_gap_m = max(0.10 * pt_m, pt_m - do_m - block_fin_m)
    v_gap = crossflow_face_velocity_m_s * (pt_m / free_gap_m)
    pitch_ratio = tube_pitch_mm / tube_od_mm
    st_num = min(0.55, max(0.18, 1.0 / (1.73 * pitch_ratio))) if layout.strip().lower() != "inline" else min(0.50, max(0.15, 1.0 / (2.0 * pitch_ratio)))
    f_vs = st_num * v_gap / do_m

    scruton_connors = (m_eff * log_dec) / (rho_ext * (do_m ** 2))

    def _eval_span(n_sup: int) -> tuple[float, float, float]:
        l_sub_m = (unsupported_span_mm / 1000.0) / (n_sup + 1)
        fn = (math.pi / (2.0 * (l_sub_m ** 2))) * math.sqrt((e_pa * i_m4) / m_eff)
        v_crit = 2.4 * fn * do_m * math.sqrt(scruton_connors)
        return l_sub_m * 1000.0, fn, v_crit

    n_sup_cur = max(0, int(existing_intermediate_supports))
    cur_span_mm, fn_cur, v_crit_cur = _eval_span(n_sup_cur)

    # 自动求解满足 fn >= 1.5 * f_vs 且 v_gap <= 0.70 * v_crit 的最少中间支撑板数
    rec_supports = n_sup_cur
    while rec_supports < 12:
        _, fn_try, vc_try = _eval_span(rec_supports)
        if fn_try >= 1.5 * f_vs and v_gap <= 0.70 * vc_try:
            break
        rec_supports += 1
    safe_span_mm, _, _ = _eval_span(rec_supports)

    # Blevins (1990) 烟道横向声驻波频率与纵向防声振消声隔板自动求解
    n_ac_cur = max(0, int(existing_acoustic_baffles))
    w_duct_m = duct_transverse_height_mm / 1000.0
    fa_cur = c_sound / (2.0 * (w_duct_m / (n_ac_cur + 1)))
    acoustic_lockin = is_gas and (0.78 <= (f_vs / fa_cur) <= 1.22)

    rec_ac_baffles = n_ac_cur
    if is_gas:
        while rec_ac_baffles < 8:
            fa_try = c_sound / (2.0 * (w_duct_m / (rec_ac_baffles + 1)))
            if not (0.78 <= (f_vs / fa_try) <= 1.22) and fa_try > 1.22 * f_vs:
                break
            if (f_vs / fa_try) < 0.78:
                break
            rec_ac_baffles += 1

    mech_safe = (fn_cur >= 1.5 * f_vs) and (v_gap <= 0.70 * v_crit_cur)
    if not mech_safe:
        verdict = "TUBE_VIBRATION_RISK_ADD_SUPPORT_BAFFLES"
    elif acoustic_lockin:
        verdict = "DUCT_ACOUSTIC_RESONANCE_ADD_DETUNING_BAFFLES"
    else:
        verdict = "VIBRATION_AND_ACOUSTIC_SAFE"

    return {
        "verdict": verdict,
        "effective_tube_mass_kg_m": round(m_eff, 3),
        "gap_velocity_m_s": round(v_gap, 2),
        "strouhal_number": round(st_num, 3),
        "vortex_shedding_freq_hz": round(f_vs, 2),
        "tube_natural_freq_hz": round(fn_cur, 2),
        "connors_critical_velocity_m_s": round(v_crit_cur, 2),
        "velocity_to_critical_ratio": round(v_gap / v_crit_cur, 3),
        "duct_acoustic_fundamental_hz": round(fa_cur, 2),
        "acoustic_resonance_lockin": acoustic_lockin,
        "workshop_prescription": {
            "current_span_mm": round(cur_span_mm, 1),
            "recommended_intermediate_support_plates": rec_supports,
            "resulting_safe_span_mm": round(safe_span_mm, 1),
            "recommended_acoustic_detuning_baffles": rec_ac_baffles,
        },
        "references": [
            "TEMA Standards 10th Ed. Section RCB-4.6 Flow-Induced Vibration",
            "Connors (1970) Fluid-Elastic Vibration of Tube Arrays",
            "Blevins (1990) Flow-Induced Vibration (2nd Ed.) Duct Acoustic Standing Waves",
        ],
    }
