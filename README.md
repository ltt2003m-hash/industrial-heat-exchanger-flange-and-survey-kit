# Industrial Heat Exchanger Engineering Reference Kit (DN100 Flanges, Field Survey & TSG 21-2016)

[![Engineering CI](https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit/actions/workflows/ci-verify.yml/badge.svg)](https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit/actions/workflows/ci-verify.yml) [![OpenSSF Best Practices](https://www.bestpractices.dev/projects/18252/badge)](https://www.bestpractices.dev/en/projects/18252) [![Release kit-2026-12-20](https://img.shields.io/badge/Release-kit--2026--12--20-blue)](https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit/releases/tag/kit-2026-12-20)

[采购核验指南](docs/supplier-review-zh.md) · [烘干机蒸汽加热器无图纸替换指南](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/dryer-steam-coil-survey-zh.html) · [中文 · 表冷器与空冷器更换工况表](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/cooling-survey.html) · [空白 CSV](docs/cooling-survey.csv) · [字段 JSON](docs/cooling-survey.json)

Open, machine-readable engineering reference tables and field-measurement checklists for **industrial finned-tube steam air heaters**, **surface air coolers**, **flue-gas waste-heat recovery units (ND steel 09CrCuSb)**, and **cleanable spiral plate heat exchangers**.

**[Which flange measurement breaks the tie?](studies/flange-identity/)** · 40 reference rows, 15 measurement combinations and a lookup table.

**[ReFit 51.2 evidence and geometry benchmark](studies/refit-51-check/)** · 360 numerical checks and 48 synthetic comparison runs with an open checker.

**[Compressor cooler core replacement | Why two eight-hole patterns can miss by 31.2 mm](studies/cooler-core/)**

Printable drawing, field worksheet and 216 geometric examples with a reproducible calculation.

[Fillable compressor cooler core and tube bundle survey forms](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/cooler-core-survey.html) · Two A4 PDFs and a CSV worksheet for comparing existing and proposed parts.

**[Three coil replacement checks: 80 flange pairs, 11 clearance tests and 30 tube-mass examples](studies/2026-12/)**

Printable figures, CSV data and a reproducible Python calculation.

## Field tools for replacement projects

- **Have a flange but no drawing?** [Compare flange dimensions and download a DXF](https://www.wxjnhr.com/en/flange-match-dxf.html). Check the outside diameter, bolt circle, hole count and hole diameter. A dimensional match alone does not establish interchangeability.
- **Replacing a finned tube coil?** [Record measurements without an OEM drawing](https://www.wxjnhr.com/en/replacement-coil-survey.html). Mark the airflow direction and the side of each connection before measuring offsets.

**MAZELU Heat Exchange** · [Kunshan Mazelu Machinery Technology Co., Ltd.](https://www.wxjnhr.com/) (昆山玛泽路机械科技有限公司, USCC: `91320583MA1MKWGX7C`) handles domestic and international projects. Workshop: No. 18 Dingxiang East Road, Hudai Town, Binhu District, Wuxi, Jiangsu, China.

### Project documentation and mirrors
- **Live Interactive Web Calculator & JSONL Benchmark (GitHub Pages)**: https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/
- **Read the Docs Engineering Manual**: https://industrial-heat-exchanger-flange-and-survey-kit.readthedocs.io/en/latest/
- **npm Package (`mazelu-hx-calc`)**: https://www.npmjs.com/package/mazelu-hx-calc
- **Hugging Face Open Dataset**: https://huggingface.co/datasets/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit
- **Hugging Face Interactive Space**: https://huggingface.co/spaces/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit
- **Gitee Mirror (Mainland China)**: https://gitee.com/ltt2003m/industrial-heat-exchanger-flange-and-survey-kit
- **GitHub Release & Source**: https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit/releases/tag/kit-2026-12-20

---

## 0. Downloadable Bilingual Engineering Kit (`kit-2026-12-20` · Zero Macros)

Direct downloads hosted on GitHub Pages ([Live Engineering Kit Portal](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/), e.g. [EN A4 Survey PDF](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/downloads/mazelu-coil-measurement-sheet-a4-en.pdf?rev=1.1)) and official GitHub Release `kit-2026-12-20`:

| Engineering Asset | Language | Format | Direct Download |
| :--- | :---: | :---: | :--- |
| **Auto-Calc Industrial Coil Sizing, Face Velocity, DN100 Flange & SEP Workbook** | EN | `.xlsx` (4 sheets, 13 native formulas) | [`mazelu-hx-selection-and-replacement-workbook-en.xlsx`](docs/downloads/mazelu-hx-selection-and-replacement-workbook-en.xlsx) |
| **工业换热器选型、空冷管束与无图替换自动校核工作簿** | ZH | `.xlsx` (5 sheets, 21 native formulas) | [`mazelu-hx-selection-and-replacement-workbook-zh.xlsx`](docs/downloads/mazelu-hx-selection-and-replacement-workbook-zh.xlsx) |
| **No-Drawing Replacement Coil Field Survey Sheet (`MZL-SURVEY-A4-EN-V1`)** | EN | `PNG (2400px)` / `A4 PDF` / `SVG` | [PNG](docs/downloads/mazelu-coil-measurement-diagram-en.png?rev=1.1) · [A4 PDF](docs/downloads/mazelu-coil-measurement-sheet-a4-en.pdf?rev=1.1) · [SVG](docs/downloads/mazelu-coil-measurement-diagram-en.svg?rev=1.1) |
| **工业翅片盘管/表冷器无图替换现场测绘模板图（`MZL-SURVEY-A4-ZH-V1`）** | ZH | `PNG (2400px)` / `A4 PDF` / `SVG` | [PNG](docs/downloads/mazelu-coil-measurement-diagram-zh.png) · [A4 PDF](docs/downloads/mazelu-coil-measurement-sheet-a4-zh.pdf) · [SVG](docs/downloads/mazelu-coil-measurement-diagram-zh.svg) |

![MAZELU Heat Exchange No-Drawing Replacement Coil Field Survey Diagram (EN)](docs/downloads/mazelu-coil-measurement-diagram-en.png?rev=1.1)

### Field Retrofit Engineering Guides, Interactive RFQ Builder & Open CAD Pack (Updated 2026-12-21)
- **Interactive DFM, CAD & Overseas Coil RFQ Builder (ProDesk 7-Rule DFM + Client `.SCAD`/`.DXF`/`.STL`/`.JSON`/Print Spec)**: https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/overseas-coil-rfq-builder.html
- **Parametric Coil Catalog (5 Materials × 6 Fin Processes × 5 Flanges + Deterministic `MZL-...` Codes)**: https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/parametric-coil-catalog.html
- **Open-Source Parametric Replacement Coil CAD Pack (`cad/` · MIT)**: [`mazelu_custom_replacement_coil_template.scad`](cad/mazelu_custom_replacement_coil_template.scad) · [`mazelu_replacement_coil_1500x1000.dxf`](cad/mazelu_replacement_coil_1500x1000.dxf) · [`mazelu_replacement_coil_demo.stl`](cad/mazelu_replacement_coil_demo.stl)
- **2026 Regional Overseas Engineering Guides**:
  - [US & Canada Custom Replacement AHU Coil Guide (Inch/FPI & ANSI 150#)](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/us-canada-ahu-replacement-coil-fpi-inch-guide-2026.html)
  - [EU & UK PED Art. 4(3) SEP Replacement Heat Exchanger Guide](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/eu-uk-ped-sep-heat-exchanger-replacement-guide-2026.html)
  - [Coastal & Tropical 316L HVAC Replacement Coil Guide (SG / MY / VN / AU / Gulf)](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/southeast-asia-coastal-316l-hvac-coil-guide-2026.html)
  - [Industrial Laundry, Textile & Food Dryer Steam Coil Replacement Guide (6–8 FPI Anti-Lint)](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/industrial-laundry-textile-dryer-steam-coil-guide-2026.html)
  - [CIS GOST 33259 Flange & 09CrCuSb (ND Steel) Acid Dew-Point Guide (EN / RU)](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/cis-gost-33259-nd-steel-heat-exchanger-guide-2026.html)
- **Industrial Dryer Steam Coil Replacement Without OEM Drawings**: [`docs/dryer_steam_coil_replacement_without_drawings_en.md`](docs/dryer_steam_coil_replacement_without_drawings_en.md)
- **Coastal AHU Chilled-Water & Split-Coil Replacement Guide**: [`docs/coastal_ahu_split_coil_replacement_guide_en.md`](docs/coastal_ahu_split_coil_replacement_guide_en.md)
- **Anonymised Real Fabrication CAD Drawings (PDF)**: [BWBL12 100 m² SUS304 Cooler GA](docs/downloads/mazelu-ga-bwbl12-100m2-coil-drawing.pdf) · [BWBL4 50 m² SUS304 Cooler GA](docs/downloads/mazelu-ga-bwbl4-50m2-coil-drawing.pdf) · [AHU Coil Module Sample](docs/downloads/mazelu-drawing-ahu-coil-module-sample.pdf) · [4-Row Coil Sample](docs/downloads/mazelu-drawing-4row-coil-sample-a.pdf)
- **44s Uncut Workshop Walkthrough Video, Machinery Ledger & Buyer Guarantees**: [Wuxi Hudai Plant Audit (ZH)](https://www.wxjnhr.com/factory.html) · [Wuxi Hudai Plant Audit (EN)](https://www.wxjnhr.com/en/factory.html) · [Quality & Buyer Guarantees (EN)](https://www.wxjnhr.com/en/trust.html) · [质量交付档案与透明承诺 (ZH)](https://www.wxjnhr.com/trust.html)

> **Engineering contact:** `sales@wxjnhr.com` · Phone / WeChat: `+86 187 9561 3962` · [WhatsApp: +86 152 5150 9700](https://wa.me/8615251509700). Ask for the individual unit test record and material test report (MTR) when reviewing a replacement.

---

## 1. DN100 (4" / 100A) Multi-Standard Flange Non-Interchangeability Table

Never order replacement industrial heat exchangers by nominal pipe size (`DN100` / `4"`) alone. Always measure **4 physical dimensions on site**: Outer Diameter (`OD`), Bolt Circle Diameter (`PCD`), Bolt Count × Hole Diameter, and Facing Type.

| Standard | Nominal Size | Rating | OD (mm) | PCD (mm) | Bolts × Hole | Facing | Key Compatibility Warning |
|---|---|---|---:|---:|---|---|---|
| **HG/T 20592-2009** | DN100 | PN16 | 220.0 | 180.0 | 8 × Ø18 | RF / MFM / TG | Matches EN 1092-1 PN16 drilling; NOT compatible with ANSI/JIS |
| **EN 1092-1** | DN100 | PN16 | 220.0 | 180.0 | 8 × Ø18 | Type B1 (RF) | Verify raised-face height before pairing with HG/T |
| **GOST 33259** | DN100 | PN16 | 215.0 | 180.0 | 8 × Ø18 | Type B / E | OD is 5 mm smaller than EN 1092-1; verify facing B/C/D/E/F |
| **GOST 33259** | DN100 | PN25 | 230.0 | 190.0 | 8 × Ø22 | Type B / C / E | Different PCD and bolt holes from PN16 |
| **ANSI B16.5** | 4" | Class 150 | 228.6 | 190.5 | 8 × Ø19.1 | RF / FF | PCD 190.5 mm differs by 10.5 mm from PN16 (180 mm) |
| **ANSI B16.5** | 4" | Class 300 | 254.0 | 200.2 | 8 × Ø22.4 | RF / RTJ | Strictly non-interchangeable with Class 150 / PN / JIS |
| **JIS B2220** | 100A | 10K | 210.0 | 175.0 | 8 × Ø19 | RF / FF | PCD 175 mm differs by 5 mm from PN16 |
| **JIS B2220** | 100A | 20K | 225.0 | 185.0 | 8 × Ø23 | RF / FF | Strictly non-interchangeable with 10K / PN / ANSI |

- Machine-readable datasets: [`data/dn100_multi_standard_flanges.json`](data/dn100_multi_standard_flanges.json) | [`data/dn100_multi_standard_flanges.csv`](data/dn100_multi_standard_flanges.csv)
- Interactive web reference & 2D SVG interface diagrams:
  - English: https://www.wxjnhr.com/geo/flange-and-inspection-guide-en.html
  - 中文版: https://www.wxjnhr.com/geo/flange-and-inspection-guide-zh.html
  - Русский: https://www.wxjnhr.com/geo/flange-and-inspection-guide-ru.html

---

## 2. No-Drawing Replacement Coil Field Survey Checklist

When replacing legacy drying-line hot-air duct heaters, surface coolers, or atmospheric flue-gas air preheaters without original drawings, measure the 4 groups defined in [`data/field_coil_measurement_checklist.json`](data/field_coil_measurement_checklist.json) or use the printable web forms:

- English: https://www.wxjnhr.com/geo/coil-measurement-sheet.html
- 中文（昆山玛泽路）: https://www.wxjnhr.com/geo/coil-measurement-zh.html
- Русский: https://www.wxjnhr.com/geo/coil-measurement-ru.html
- Tiếng Việt: https://www.wxjnhr.com/geo/coil-measurement-vi.html
- Español: https://www.wxjnhr.com/geo/coil-measurement-es.html
- Українська: https://www.wxjnhr.com/geo/coil-measurement-uk.html

---

## 3. Verified Materials, 6 Fin-Bonding Methods & Acid Dew-Point Reference

- **Verified Workshop Materials**: Copper, 304 Stainless Steel, 316L Stainless Steel, Carbon Steel, and **ND Steel (`09CrCuSb`)** for sulfuric acid dew-point flue-gas heat recovery (see detailed engineering guide: https://www.wxjnhr.com/en/news/nd-steel-09crcusb-flue-gas-heat-exchanger.html).
- **Six Fin-Bonding Processes**: Wound fin (缠绕), sleeve-on / plate fin (套片), embedded G-fin (镶嵌), integral extruded rolled fin (整体轧制), high-frequency welded fin (高频焊), and brazed fin (钎焊).
- **Engineering & Inspection Practice**: Sizing follows GB/T 151 engineering practice with factory hydrostatic/pneumatic pressure-retention test records; units are custom-quoted per actual operating duty and verified dimensions.
- **TSG 21-2016 & TSG 11-2020 Regulatory Scope Reference**: See [`docs/tsg21_2016_heat_exchanger_scope_boundary.md`](docs/tsg21_2016_heat_exchanger_scope_boundary.md) (statutory fired pressure parts under TSG 11-2020 are explicitly excluded from non-statutory scope; EU/UK non-statutory export focuses on `PS <= 0.5 bar` atmospheric duty or `<= DN25` SEP replacement coils without third-party pressure-vessel conformity marking).

---

## 3.5 Runnable Python & JavaScript Engineering Toolkit (`mazelu-hx-calc`)

This repository ships runnable, zero-dependency Python (`src/mazelu_hx_calc/`) and ES Module (`npm/`) libraries with unit tests (`pytest` & `node --test`):

```python
from mazelu_hx_calc import (
    air_side_duty_kw,
    check_flange_pair_compatibility,
    check_regulatory_scope,
    evaluate_material_dewpoint,
)

# 1. Preliminary air-side sensible heat duty
print(air_side_duty_kw(18000, 20.0, 120.0))

# 2. Detect DN100 international flange mismatch before ordering
print(check_flange_pair_compatibility("HG/T 20592 PN16", "ANSI B16.5 Class 150"))

# 3. Verify TSG 21-2016 / TSG 11-2020 / EU-UK SEP scope boundary
print(check_regulatory_scope("atmospheric_air_preheater", 0.05, market="CN"))  # -> eligible_non_statutory: True
print(check_regulatory_scope("finned_air_heater", 0.8, market="EU", dn_mm=100))  # -> eligible_non_statutory: False
print(check_regulatory_scope("finned_air_heater", 0.04, market="EU")) # -> eligible_non_statutory: True

# 4. Sulfuric acid dew-point material check
print(evaluate_material_dewpoint(130.0, sulfur_bearing=True))
```

### 3.6 One-Click Google Colab 1,800 CU Parametric CAD, 100k Thermal Dataset & Benchmark Suite

Run all 124 parametric coil/flange STEP/DXF/STL blueprints, the 100,000-row CoolProp `< 0.1 MPa` thermodynamic dataset, and the 500-item `ThermalEquip-Bench v1.0` evaluation directly in Google Colab:

- [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit/blob/main/colab_suite/MAZELU_1800CU_Master_Colab.ipynb)
- **Notebook Source**: [`colab_suite/MAZELU_1800CU_Master_Colab.ipynb`](colab_suite/MAZELU_1800CU_Master_Colab.ipynb)
- **Parametric CAD Factory (124 Models)**: [`colab_suite/track_a_parametric_cad_factory.py`](colab_suite/track_a_parametric_cad_factory.py)
- **100,000-Row Thermal Physics Generator**: [`colab_suite/track_b_coolprop_thermal_dataset.py`](colab_suite/track_b_coolprop_thermal_dataset.py)
- **500-Item Benchmark Evaluator**: [`colab_suite/track_c_thermalequip_bench_eval.py`](colab_suite/track_c_thermalequip_bench_eval.py)

### 3.7 Free Zero-Login Desktop Engineer Plugins (`cad_plugins/` — AutoCAD / Excel & WPS / FreeCAD)

- **Online 30s Quote Anti-Cheat Auditor, US EPA 2027 700-GWP & EU CBAM/ESPR DPP Specifier**: https://www.wxjnhr.com/geo/quote-auditor.html
- **AutoCAD / ZWCAD / BricsCAD AutoLISP Plugin (`MZLFLANGE5`, `MZLCOIL`, `MZLWEIGHT`)**: [`cad_plugins/MAZELU_OpenCoil_AutoCAD.lsp`](cad_plugins/MAZELU_OpenCoil_AutoCAD.lsp) (Direct mirror: https://www.wxjnhr.com/downloads/MAZELU_OpenCoil_AutoCAD.lsp)
- **Excel / WPS 4-Sheet Live-Formula Thermal & Anti-Cheat Suite (`42` native formulas)**: [`cad_plugins/MAZELU_Thermal_Excel_Suite.xlsx`](cad_plugins/MAZELU_Thermal_Excel_Suite.xlsx)
- **Excel VBA User-Defined Function Add-in (`=MZL_ACID_DEWPOINT()`, `=MZL_BARE_TUBE_KG()`, `=MZL_FLANGE_CHECK()`, `=MZL_CBAM_REF_CO2_KG()`)**: [`cad_plugins/MAZELU_Thermal_VBA_Addin.bas`](cad_plugins/MAZELU_Thermal_VBA_Addin.bas)
- **FreeCAD Parametric Workbench (`v1.1` with Bare-Core Anti-Cheat Audit + Acid Dew Point + CBAM DPP)**: https://github.com/ltt2003m-hash/freecad-mazelu-hx-workbench
- **Fulfillment Policy (`OWN_WUXI_HUDAI_FIRST_PICK`)**: All eligible `< 0.1 MPa` atmospheric custom coil and `09CrCuSb` ND-steel inquiries route directly to our Wuxi Hudai workshop (`CN2026350XWG1S6`) first.

---

## 4. 中文与俄语工程说明 (Chinese & Russian Quick Summary)

### 中文说明（玛泽路换热 · 中国大陆业务归口：昆山玛泽路机械科技有限公司）
本开源工具库面向 **finned tube heat exchanger**、**表冷器**（`AHU replacement coil`）、**烘干机蒸汽盘管**、**工业空冷器**与常压（`< 0.1 MPa`）**ND 钢 `09CrCuSb` 烟气余热空气预热器**（参照 `GB/T 41999`、`GB 150.2-2011`、`NB/T 47019`、`SH/T 3096`）及螺旋板式换热器，整理了老旧设备无图纸替换中最常踩坑的 **DN100 八组多国法兰不可互换几何参数**（重点区分 `GOST 33259-2015` `OD=215.0 mm` 与 `EN 1092-1` `OD=220.0 mm`）、**4 组现场实测清单**与 **TSG 21—2016 / TSG 11—2020 监管豁免边界**。
- 中国大陆官方网站：https://www.wxjnhr.com/
- 昆山单核主体档案与透明履约保障：https://www.wxjnhr.com/about/entity-profile.html · https://www.wxjnhr.com/trust.html
- 44 秒胡埭车间无滤镜实拍与设备台账：https://www.wxjnhr.com/factory.html
- 中文工程技术专贴（GitHub Discussions）：[#12 表冷器无图测绘防镜像](https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit/discussions/12) · [#13 烘干机蒸汽盘管防绒毛堵塞](https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit/discussions/13) · [#14 工业空冷器利旧换管束校核](https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit/discussions/14) · [#15 ND钢 09CrCuSb 常压预热器边界](https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit/discussions/15)
- 共享制造基地：江苏省无锡市滨湖区胡埭镇丁香东路 18 号（园区独立加工跨间与试压区，2009 家族制造延续） | 联系邮箱：`sales@wxjnhr.com` | 工程电话：`+86 187 9561 3962`

### Краткая справка (Экспортные проекты: Kunshan Mazelu Machinery Technology Co., Ltd.)
Открытый инженерный справочник по несовместимости фланцев DN100 (ГОСТ 33259, EN 1092-1, HG/T 20592, ANSI B16.5, JIS B2220), замерам оребрённых паровых калориферов без чертежей и подбору кислотостойкой стали ND (`09CrCuSb`) для утилизации тепла дымовых газов.
- Русская версия сайта: https://www.wxjnhr.com/ru/
- Контакты и запрос расчёта: https://www.wxjnhr.com/ru/contact.html | Email: `sales@wxjnhr.com` | Тел./Telegram: `+86 187 9561 3962` (`https://t.me/+8618795613962`)
