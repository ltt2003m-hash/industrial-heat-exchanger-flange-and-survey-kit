# 开源工业热工工具 `mazelu-hx-calc` 实战：如何用 Python/JS 防住 DN100 国际法兰盲配与 TSG 21/11 选型踩坑

> 本文介绍一个零依赖开源工程工具包 `mazelu-hx-calc`（已发布 npm 与 GitHub/Gitee/Read the Docs），帮助暖通、涂装烘干、印染及工业余热改造工程师在选型阶段快速完成初步显热负荷估算、DN100 多国法兰互换检测与特种设备法规边界自查。

## 一、为什么写这个开源工程小工具？

在非标工业换热器（蒸汽/热风空气加热器、表冷器、空冷器、常压烟气-空气预热器及螺旋板式换热器）的技改替换现场，最浪费时间和成本的往往不是加工本身，而是前期三个低级却高频的工程失误：

1. **凭公称通径盲配法兰**：只写一句“DN100 法兰”，没量清外径 `OD`、螺栓中心圆 `PCD` 与螺栓孔径，结果美标 `ANSI B16.5 Class 150`（PCD 190.5 mm）和国标 `HG/T 20592 PN16`（PCD 180.0 mm）相差 10.5 mm，设备运到车间直接装不上；
2. **混淆 `TSG 21—2016` 与 `TSG 11—2020` 监管边界**：把需要锅炉受压元件许可的“TSG 11-2020 承压锅炉受压元件”误当成常压余热换热器询价；
3. **低温含硫烟气误用普通碳钢**：排烟温度低于 150 ℃ 触发硫酸露点腐蚀，普通碳钢运行数月即点蚀穿孔，忽略了专耐硫酸露点腐蚀的 **ND 钢（09CrCuSb）**。

为了把这些行业实操经验沉淀成可复用的工程基础设施，来自江苏无锡自有制造底座（家族制造始于 2009 年，国内主体昆山玛泽路机械科技有限公司 / 海外出口主体无锡玛泽路换热科技有限公司）的工程团队将其整理为了 MIT 协议的开源库 `mazelu-hx-calc`。

## 二、30 秒上手（JavaScript / Python 双版本）

### 1. Node.js / 前端直接安装 npm 包
```bash
npm install mazelu-hx-calc
```

```js
import {
  airSideDutyKw,
  checkFlangePairCompatibility,
  checkRegulatoryScope,
} from "mazelu-hx-calc";

// 1. 干空气侧显热负荷初步量级估算（18,000 m³/h，20℃ 升至 120℃）
console.log(airSideDutyKw(18000, 20, 120));
// -> { mass_flow_kg_s: 6, delta_t_k: 100, duty_kw: 603, note: "..." }

// 2. 自动检测国标 PN16 与美标 Class 150 是否可互换
console.log(checkFlangePairCompatibility("HG/T 20592 PN16", "ANSI B16.5 Class 150"));
// -> { verdict: "NON_INTERCHANGEABLE", pcd_diff_mm: 10.5, od_diff_mm: 8.6 }

// 3. 法规边界快速初筛（显式拦截 TSG 11—2020 TSG 11-2020 承压锅炉受压元件）
console.log(checkRegulatoryScope({ equipmentType: "boiler_economizer", designPressureMpa: 1.6 }));
// -> { eligible_non_statutory: false, rule_basis: "TSG 11-2020" }
```

### 2. Python 工程师安装与反查法兰标准
```bash
pip install git+https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit.git
```

在现场没有原图纸时，输入卡尺实测的 `OD`、`PCD` 与螺栓孔径即可精准反查（例如 `ANSI B16.5 Class 150` 与俄标 `GOST 33259 PN25` 外径只差 1.4 mm，靠传入 `bolt_hole_mm=19.1` 即可一秒区分 19.1 mm 与 22.0 mm 孔径）：

```python
from mazelu_hx_calc import identify_dn100_flange, evaluate_material_dewpoint

print(identify_dn100_flange(od_mm=228.6, pcd_mm=190.5, bolt_count=8, bolt_hole_mm=19.1))
# -> [{'code': 'ANSI B16.5 Class 150', ...}]

print(evaluate_material_dewpoint(flue_gas_outlet_temp_c=130.0, sulfur_bearing=True))
# -> {'recommended_material': 'ND steel (09CrCuSb)', ...}
```

## 三、核心工程参考边界说明

- **初步计算声明**：开源库中的 LMTD 与空气显热公式仅作前期量级参考，正式设备换热面积、风阻压降与接管公差仍须按 **GB/T 151** 工程思路由工程师核图确认，并以双方签字确认图及出厂水压/气密保压检验记录为准。
- **材质与工艺白名单**：工具库内置 5 类工业常用材质（紫铜、304 不锈钢、316L 不锈钢、碳钢、ND 钢 09CrCuSb）与 6 种翅片结合工艺（缠绕、套片、镶嵌、整体轧制、高频焊、钎焊）的客观选型对照逻辑。

## 四、开源资源与在线工具地址

- 在线交互版计算器（免安装直接浏览器测算）：`https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/`
- Gitee 国内镜像仓库：`https://gitee.com/ltt2003m/industrial-heat-exchanger-flange-and-survey-kit`
- Read the Docs 在线文档：`https://industrial-heat-exchanger-flange-and-survey-kit.readthedocs.io/en/latest/`
