# Three checks before replacing a finned coil

**MAZELU Heat Exchange · Engineering notes 2026.12 · 30 December 2026**

Prepared by Kunshan Mazelu Machinery Technology Co., Ltd. This manufacturer-authored collection combines a data audit, a synthetic software experiment and a tube-mass calculation. It contains no field failure rates, customer cases or fabrication approvals.

| Question | Printable figure | Inputs and results |
|---|---|---|
| Do equal bolt circles imply equal holes? | [Figure 1 · PDF](flange.pdf) | [40 rows](inputs.csv) · [80 pairs](pairs.csv) |
| Can a positive gap disappear? | [Figure 2 · PDF](clearance.pdf) | [11 observations](observations.csv) · [hand calculation](clearance.csv) |
| When do smaller tubes use as much metal? | [Figure 3 · PDF](copper.pdf) | [30 combinations](tube.csv) |

## 1. A second check after the bolt circle

![Flange comparison](flange.png)

**Six of 30 pairs with matching count and pitch circle have different hole diameters.** They occur at DN32 and DN250. At DN250 the EN and JIS rows both have 12 holes on a 355 mm pitch circle, but list 26 and 25 mm holes respectively. For a replacement survey, record the diameter of a hole as well as the bolt count and pitch circle. When holes are equally spaced and the count is even, measure between diametrically opposite hole centres.

The sample uses HG/T 20592-2009 PN16, EN 1092-1 PN16, ASME B16.5 Class 150, JIS B2220 10K and GOST 33259-2015 PN16 Row 1. These series are grouped by nominal size only. Their pressure designations are not equivalent. Each of eight sizes yields ten unordered pairs. The first difference is classified in this order: count, pitch circle diameter (PCD), hole diameter. The residual code “same” covers only those three fields. OD is included for context. Radial offset equals half the absolute PCD difference for aligned angular positions. Hole clearance, clocking, facing, gasket, bolts, tolerances and operating limits require separate checks.

**Data trail.** We compared the [60-row reference kit](https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit/blob/24cd4e613825dc6f0743d8dcf489ef0e1163356d/data/global_flange_dimensions_dn25_dn300_5std.csv) with [OpenHX Studio](https://github.com/ltt2003m-hash/open-hx-studio/blob/316273db94a71d52cbfb07de0700d8a775b45b88/src/open_hx/data/flanges_dn15_dn600_5std.json). Both are maintained by the same organisation. We excluded the entire size if a selected row disagreed. HG DN65 has 4 vs 8 holes. ASME Class 150 at DN125, DN150 and DN200 has 22.4 vs 22.2 mm holes. The audit does not resolve which value applies. Do not use any table here as a substitute for the applicable standard or approved drawing.

External spot checks for the EN/JIS examples: [HISAKA, JIS 10K](https://www.hisaka.co.jp/valve/english/techdoc-en/techdoc04-en/) and [EN 1092-1 PN16 table](https://cballast.com/documents/pn16-flange-dimensions-en-1092-1). The other rows have not been independently certified.

## 2. Clearance under dimensional variation

![Gap sensitivity](clearance.png)

For parallel nozzles with overlapping flange thicknesses, assume aligned centres on a vertical line. Subtract both radii from centre spacing. Two independent position limits of ±1 mm along that line and two OD limits of ±1 mm consume up to 3 mm of nominal clearance. At 223 mm the limiting geometry touches. These are deliberately selected bounds, not recommended manufacturing tolerances.

Experiment: ReFit by MAZELU Heat Exchange development build 4ccfabd, first sample, duplicate existing geometry for both units, withdrawal clearance 2,000 mm, both ports on left, x = 0, z = −125 mm, projection 125 mm, flange thickness 20 mm. Fix nominal upper y at 650 mm, set lower y to 650 minus spacing. Sweep integer spacings from 215 to 225 mm. For each row run comparison and strict candidate STEP/STL and overlay DXF export. A 1 means export permitted, not installation approval. Equality at the lower bound is retained for review. The observed decisions cover only this fixture. The independent arithmetic can be rerun without ReFit. Regenerating the software observations requires that development build. This exercise does not test circuit routing or validate the software for field release.

## 3. The length at which the metal saving disappears

![Copper tube mass](copper.png)

For a smooth circular tube with OD D and uniform wall t in millimetres, metal area A = πt(D − t). With a common assumed density of 8,930 kg/m³, mass in kg = A × length in metres × 0.00893. Equal-mass length depends only on the area ratio. The 5 × 0.30 mm tube needs 165.0709 m to equal 100 m of 7 × 0.35 mm tube. The ratio is independent of the common density. For a quotation, request actual developed lengths and manufacturer linear mass for grooved tube. The table does not model forming losses, dimensional tolerances or total unit weight. Equal mass says nothing about equal performance.

## Reproduce and cite

Download this folder, then run **python reproduce.py** with Python 3.10+ and assertions enabled. No packages or network required. It regenerates pairs.csv, clearance.csv and tube.csv and checks all three recorded export flags at each spacing. Keep inputs.csv and observations.csv unchanged. The PDF and PNG figures are static snapshots.

Suggested citation: Kunshan Mazelu Machinery Technology Co., Ltd. (2026). *Three checks before replacing a finned coil*, Engineering notes 2026.12, figure number and CSV row. Use the GitHub permanent link for the revision you consulted. Reuse under the [repository MIT license](../../LICENSE); retain the notice when redistributing. Manufacturer disclosure: [MAZELU Heat Exchange](https://www.wxjnhr.com/en/).
