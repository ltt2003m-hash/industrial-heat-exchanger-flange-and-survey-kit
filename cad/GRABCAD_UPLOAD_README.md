# Open-Source Parametric Replacement Finned-Tube Coil CAD Pack (3D STL / OpenSCAD / 2D DXF)

Maintained by **Wuxi Mazelu Heat Exchange Technology Co., Ltd. (MAZELU Heat Exchange)**  
- Official Website: https://www.wxjnhr.com/en/  
- Interactive 30-Sec Inch/mm RFQ Builder: https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/overseas-coil-rfq-builder.html  
- Direct Engineering Desk: `sales@wxjnhr.com` | WhatsApp / Tel: `+86 187 9561 3962`  
- Workshop: Hudai Industrial Park, Wuxi, Jiangsu, China (MOQ 1 custom drop-in builds, 2D confirmation drawing before cutting, 100% factory pressure test + heat-number MTR)

## Included Files
1. `mazelu_custom_replacement_coil_template.scad` — Fully parametric OpenSCAD 3D model (`FL`, `FH`, casing depth, tube rows, `LH/RH` handedness facing air-entering side, and flange OD/connection coordinates). Adjust numbers in OpenSCAD and export `.STL` / `.3MF` / `.DXF` in seconds.
2. `mazelu_replacement_coil_1500x1000.dxf` — Ready-to-open AutoCAD R12 2D envelope & field-survey layout drawing (1500 x 1000 mm finned core, RH supply/return stubs, entering-air origin `O(0,0)`, flange verification notes).
3. `mazelu_replacement_coil_demo.stl` — Lightweight 3D mesh envelope of a standard 1500 x 1000 x 220 mm industrial finned-tube replacement coil with RH top-supply / bottom-return flanged stubs for rapid AHU / dryer clearance checks in SolidWorks, Inventor, Fusion 360, FreeCAD, or Revit.

## How to Use for Drop-In Replacement Coils (MOQ 1)
1. Drop the `.STL` or `.DXF` into your AHU / dryer / duct assembly to verify rigging clearance and whether a **Split-Coil** (stacked or side-by-side) is needed.
2. Edit dimensions in `mazelu_custom_replacement_coil_template.scad` (or fill the 5-field [30-Sec Overseas RFQ Builder](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/overseas-coil-rfq-builder.html)).
3. Send your updated dimensions or photos via `sales@wxjnhr.com` or WhatsApp `+86 187 9561 3962`. MAZELU returns a budgetary quote (EXW / FOB Shanghai / CIF / Air Freight) within 24 hours and a **2D fabrication confirmation drawing** prior to cutting metal.

## Compliance & Material Scope (Truthful Engineering Disclosure)
- Verified workshop tube/fin materials: **TP2 Copper, 304 SS, 316L SS, 20# Carbon Steel, 09CrCuSb (ND Steel)** for sulfuric-acid dew-point atmospheric flue-gas heat recovery.
- Flanges: **ASME B16.5 Class 150/300, EN 1092-1 PN16, JIS B2220 10K, GOST 33259-2015 PN16, HG/T 20592 PN16**, plus NPT/BSPT threads and copper sweat stubs.
- Regulatory scope: Non-pressure-vessel / atmospheric process scope and EU **PED 2014/68/EU Art. 4(3) SEP** (no CE mark on SEP items; MAZELU does not hold active ISO 9001, ASME U-Stamp, AHRI 410, or third-party PED Cat. I–IV certificates).
