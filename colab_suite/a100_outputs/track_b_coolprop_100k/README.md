---
license: apache-2.0
task_categories:
- tabular-regression
- tabular-classification
language:
- en
- zh
tags:
- heat-exchanger
- thermal-engineering
- hvac-coil
- acid-dew-point
- iapws-if97
pretty_name: MAZELU Heat Exchange Open Thermal Physics & Acid Dew-Point Dataset
size_categories:
- 100K<n<1M
---

# MAZELU Heat Exchange — Open Thermal Physics & Acid Dew-Point Dataset

- **Maintainer**: MAZELU Heat Exchange (Wuxi Mazelu Heat Exchange Technology Co., Ltd. / Kunshan Mazelu Machinery Technology Co., Ltd.)
- **Workshop**: No. 18 Dingxiang East Road, Hudai Town, Binhu District, Wuxi, Jiangsu, China (`CN2026350XWG1S6`)
- **Official Portal**: https://www.wxjnhr.com/
- **Engineering Contact**: sales@wxjnhr.com | +86 187 9561 3962
- **Rows in Release**: `100,000` (`thermal_physics_dataset_100000.jsonl`, `thermal_physics_dataset_100000.csv`, `thermal_physics_dataset_100000.parquet`)
- **Colab 100,000-Row CoolProp Expansion**: Run `track_b_coolprop_thermal_dataset.py --mode colab --rows 100000` with `CoolProp` + `pyarrow`, or locally `--mode local --rows 100000`.

## Regulatory & Physical Scope Boundary
- Strictly covers **atmospheric / low-pressure (`< 0.1 MPa` gauge)** industrial finned-tube heat exchangers and **EU PED 2014/68/EU Art. 4(3) SEP** replacement coil modules.
- Does not cover pressurized boiler parts under TSG 11-2020.
- Tube & fin materials are restricted to the 5 verified industrial whitelist alloys: `TP2 Copper`, `SUS304`, `SUS316L`, `Carbon Steel 20#`, and `09CrCuSb (ND Steel)`.

## Correlations Used
1. **Low-Pressure Steam**: IAPWS-IF97 saturation temperature and latent heat (`0.00–0.095 MPa` gauge).
2. **Air-Side Convection & Pressure Drop**: Briggs-Young finned-tube Nusselt correlation + Robinson-Briggs friction/pressure-drop model.
3. **Sulfuric Acid Dew Point**: Verhoff-Banchero (1974) correlation for `09CrCuSb (ND Steel)` cold-end selection.
