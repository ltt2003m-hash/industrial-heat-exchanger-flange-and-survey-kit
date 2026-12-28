# Open-Source Parametric Replacement Finned-Tube Coil CAD Pack (3D STL / OpenSCAD / 2D DXF)

Maintained by **Kunshan Mazelu Machinery Technology Co., Ltd. (MAZELU Heat Exchange)**  
- Official Website: https://www.wxjnhr.com/en/  
- Interactive DFM, CAD & Inch/mm RFQ Builder: https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/overseas-coil-rfq-builder.html  
- Parametric Coil Catalog (15+ Base Configs): https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/parametric-coil-catalog.html  
- Direct Engineering Desk: `sales@wxjnhr.com` | Phone: +86 187 9561 3962 | WhatsApp: `+86 152 5150 9700`<br>
- Workshop: Hudai Industrial Park, Wuxi, Jiangsu, China (MOQ 1 custom drop-in builds; 2D confirmation drawing before cutting; factory pressure-hold test record, heat-number MTR, and factory pressure-hold logs and mill MTRs available per project specification / on request)

## Included Files
1. `mazelu_custom_replacement_coil_template.scad` — Fully parametric OpenSCAD 3D model (`FL`, `FH`, casing depth, tube rows, independent four-way `inlet_hand`/`outlet_hand` facing air-entering side for `RH`/`LH`/`OE_LR`/`OE_RL`, `nozzle_dn_od_mm = 114.3`, `flange_thk_mm = 20`, and `flange_od_mm` with `0` threaded branch). Adjust numbers in OpenSCAD and export `.STL` / `.3MF` / `.DXF` in seconds.
2. `mazelu_replacement_coil_1500x1000.dxf` — Ready-to-open AutoCAD R12 2D envelope & field-survey layout drawing (origin `O(0,0)` at bottom-left of air-entering finned core `0..1500 x 0..1000 mm`, outer casing `-95..1595 x -45..1045 mm`, RH supply/return DN100 stubs & EN PN16 flange side profile, plus separate right-hand end view).
3. `mazelu_replacement_coil_demo.stl` — Lightweight 3D mesh envelope of a standard 1500 x 1000 x 220 mm industrial finned-tube replacement coil with RH top-supply / bottom-return flanged stubs for rapid AHU / dryer clearance checks in SolidWorks, Inventor, Fusion 360, FreeCAD, or Revit.

## How to Use for Drop-In Replacement Coils (MOQ 1)
1. Drop the `.STL` or `.DXF` into your AHU / dryer / duct assembly to verify rigging clearance and whether a **Split-Coil** (stacked or side-by-side) is needed.
2. Edit dimensions in `mazelu_custom_replacement_coil_template.scad` (or configure directly in the [Custom DFM, CAD & RFQ Builder](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/overseas-coil-rfq-builder.html) and [Parametric Coil Catalog](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/parametric-coil-catalog.html)).
3. Send your updated dimensions or photos via `sales@wxjnhr.com` or WhatsApp `+86 152 5150 9700`. MAZELU Heat Exchange aims to return a budgetary quote within 1 working day (EXW / FOB Shanghai / CIF / Air Freight per project specification) and a **2D fabrication confirmation drawing** prior to cutting metal.

## Compliance & Material Scope (Truthful Engineering Disclosure)
- Verified workshop tube/fin materials: **TP2 Copper, 304 SS, 316L SS, 20# Carbon Steel, 09CrCuSb (ND Steel)** for sulfuric-acid dew-point atmospheric flue-gas heat recovery.
- Flanges: **ANSI/ASME B16.5 Class 150/300, EN 1092-1 PN16, JIS B2220 10K/20K, GOST 33259-2015 PN16/PN25, HG/T 20592 PN16**, plus NPT/BSPT threads and copper sweat stubs.
- Regulatory scope: Supplied as custom non-statutory industrial replacement equipment; applicable pressure limits and specifications are confirmed on the 2D approval drawing prior to fabrication (see [EU/UK PED Art. 4(3) SEP Guide](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/eu-uk-ped-sep-heat-exchanger-replacement-guide-2026.html) for statutory conformity boundaries).
