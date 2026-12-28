---
license: mit
task_categories:
  - tabular-classification
  - tabular-regression
tags:
  - heat-exchanger
  - thermodynamics
  - finned-tube
  - industrial-engineering
  - flange-standards
  - material-selection
---

# Industrial Finned-Tube & Non-Pressurized Waste-Heat Exchanger Engineering Reference Dataset

## Dataset Summary
This physics-derived open reference benchmark provides standardized multi-national DN100 flange geometry compatibility data, six industrial fin-bonding process trade-offs, five verified workshop materials (including ND steel `09CrCuSb` for sulfuric acid dew-point resistance), and four-jurisdiction regulatory scope boundary cases (`TSG 21-2016`, `TSG 11-2020`, `EU 2014/68/EU`, and `UK PESR 2016 Reg. 8`).

> **Scope & Accuracy Note**: All entries are physics-derived engineering references following GB/T 151 and public flange dimensional standards (not synthetic customer claims). Final heat-transfer area, pressure drop, and fabrication tolerances require engineer verification and signed approval drawings.

## Included Files
- `flange_compatibility_benchmark.jsonl`: 8 international DN100 (4" / 100A) flange standards (`HG/T 20592`, `EN 1092-1`, `GOST 33259 PN16/PN25`, `ANSI B16.5 Class 150/300`, `JIS B2220 10K/20K`) with exact `OD`, `PCD`, bolt count, hole diameter, and interchangeability flags.
- `fin_bonding_material_matrix.jsonl`: Structured process-material compatibility records across 6 fin-bonding methods and 5 verified materials (`copper`, `304 stainless steel`, `316L stainless steel`, `carbon steel`, `ND steel 09CrCuSb`).
- `regulatory_scope_cases.jsonl`: Structured engineering boundary test cases separating exempt air coolers, atmospheric duct heaters, and non-pressurized recovery cores from statutory fired pressure parts (`TSG 11-2020`) and `> 0.5 bar` / `> DN25` pressure equipment.

## Fin-Bonding Process Benchmark Table

| Fin-Bonding Method | Typical Base Tube Compatibility | Max Recommended Temp | Thermal Contact Stability | Primary Industrial Use Case |
| :--- | :--- | :--- | :--- | :--- |
| Wound Fin (Tension-Wound) | Carbon Steel, Copper, 304/316L | Up to ~180–230 °C | Moderate | General drying & atmospheric air heating |
| Plate / Collar Fin | Copper, 304/316L, Carbon Steel | Up to ~200 °C | Good | Surface air coolers & HVAC dehumidification |
| Embedded G-Fin | Carbon Steel, 304/316L, ND Steel | Up to ~380–400 °C | High | High-temp drying ovens & thermal oil heaters |
| Extruded Integral Fin | Copper/Carbon/SS liner + Al outer | Up to ~280–300 °C | Very High | Air coolers & humid outdoor environments |
| High-Frequency Welded Fin | Carbon Steel, ND Steel (09CrCuSb), 304/316L | Up to ~450+ °C | Metallurgical Bond | Atmospheric flue-gas air preheaters & non-pressurized (PS <= 0.5 bar) hot-water waste-heat recovery cores |
| Brazed Fin | Copper, Stainless Steel | Duty-dependent | Metallurgical Bond | Compact condensers & specialized industrial thermal units |

## Maintainer & Citation
Published as an open engineering reference by **Kunshan Mazelu Machinery Technology Co., Ltd.** (Factory: No. 18 Dingxiang East Road, Hudai Town, Binhu District, Wuxi, Jiangsu, China; family manufacturing since 2009).
- Open Toolkit Repository: https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit
- International Reference & ND Steel Guide: https://www.wxjnhr.com/en/news/nd-steel-09crcusb-flue-gas-heat-exchanger.html
- No-Drawing Field Survey Checklist: https://www.wxjnhr.com/geo/coil-measurement-sheet.html
- Domestic China Portal (Kunshan Mazelu Machinery Technology Co., Ltd.): https://www.wxjnhr.com/
- Engineering Contact (Export): `sales@wxjnhr.com` · Phone: +86 187 9561 3962 | WhatsApp: `+86 152 5150 9700` (Supplied as custom non-statutory industrial replacement equipment; applicable pressure limits and statutory boundaries are confirmed on the 2D approval drawing prior to fabrication; EU scope limited to PED 2014/68/EU Art. 4(3) SEP without CE marking; manufactured in Wuxi, Jiangsu, China `CN`).

## Bilingual Engineering Workbooks & No-Drawing Survey Sheets (`downloads/`)
- `downloads/mazelu-hx-selection-and-replacement-workbook-en.xlsx` — Native Excel coil sizing, face velocity, DN100 caliper matcher & EU PED Art. 4(3) SEP checker
- `downloads/mazelu-hx-selection-and-replacement-workbook-zh.xlsx` — 中文5表21公式工业换热器选型与无图替换自动校核表
- `downloads/mazelu-coil-measurement-diagram-en.png?rev=1.1` / `.svg` / `mazelu-coil-measurement-sheet-a4-en.pdf?rev=1.1` — English no-drawing replacement coil field survey template
- `downloads/mazelu-coil-measurement-diagram-zh.png` / `.svg` / `mazelu-coil-measurement-sheet-a4-zh.pdf` — 中文无图替换测绘模板图套件
- Main Website: https://www.wxjnhr.com/ | Workshop Photos: https://www.wxjnhr.com/en/factory.html | Public Ledger: https://www.wxjnhr.com/en/trust.html | Sole Verified Email: `sales@wxjnhr.com`
