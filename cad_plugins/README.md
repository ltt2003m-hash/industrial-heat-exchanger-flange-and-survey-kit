# MAZELU Heat Exchange — Zero-Login Desktop Engineer Plugins (`AutoCAD` + `Excel / WPS` + `FreeCAD`)

> **Direct Workshop Fulfillment (`OWN_WUXI_HUDAI_FIRST_PICK`)**: Built by **MAZELU Heat Exchange** (`Kunshan Mazelu Machinery Technology Co., Ltd.`, USCC `91320583MA1MKWGX7C` · `Wuxi Mazelu Heat Exchange Technology Co., Ltd.`, USCC `91320211MAE9BLQ11B` · Wuxi Hudai Workshop OS ID: `CN2026350XWG1S6`). All eligible `< 0.1 MPa` atmospheric custom finned-tube coil and `09CrCuSb` ND-steel orders are quoted and fabricated directly in our own Wuxi Hudai workshop first.

## Included Files

1. **`MAZELU_OpenCoil_AutoCAD.lsp`** — Native AutoLISP plugin for **AutoCAD / ZWCAD / BricsCAD** (`APPLOAD`):
   - `MZLFLANGE5`: Draws 1:1 mm five-standard flange overlays (`HG/T 20592`, `EN 1092-1`, `ANSI B16.5`, `JIS 10K`, `GOST 33259-2015`) highlighting the DN100 GOST `OD=215.0 mm` vs EN `220.0 mm` trap.
   - `MZLCOIL`: Generates `< 0.1 MPa` `A × B × C × D` casing & tubesheet envelopes with LH/RH connection indicators.
   - `MZLWEIGHT`: Prints deterministic bare-core metal weight (`kg`) and flags `> 15%` weight shrinkage in low-price quotes.
2. **`MAZELU_Thermal_Excel_Suite.xlsx`** — 4-sheet live-formula workbook (`42` native Excel/WPS formulas, zero macros required):
   - `1_Quote_AntiCheat_Audit`: Side-by-side bare base-tube + fin weight & external surface area verifier.
   - `2_Acid_DewPoint_ND_Steel`: Verhoff-Banchero (1974) sulfuric acid dew-point & `09CrCuSb` ND steel safety margin.
   - `3_DN25_DN300_5Std_Flanges`: Quick reference table across five international flange standards.
   - `4_EU_CBAM_DPP_and_EPA2027`: EU CBAM-ready steel/aluminum embodied carbon screening & US EPA 2027 700-GWP checklist.
3. **`MAZELU_Thermal_VBA_Addin.bas`** — Optional Excel VBA UDF module (`Alt+F11` -> Import):
   - `=MZL_ACID_DEWPOINT(so3_ppmv, h2o_vol_pct)`
   - `=MZL_BARE_TUBE_KG(length_A_mm, height_B_mm, rows, tube_od_mm, tube_wall_mm, alloy_code)`
   - `=MZL_FLANGE_CHECK(dn_mm, std_code)`
   - `=MZL_CBAM_REF_CO2_KG(steel_kg, stainless_kg, aluminum_kg)`
   - `=MZL_CHORD_TO_PCD(adjacent_chord_mm, bolt_count)`

## Online Companion Tools & Official Contact

- **Online 30s Quote Auditor, EPA 2027 700-GWP & EU CBAM/DPP Specifier**: https://www.wxjnhr.com/geo/quote-auditor.html
- **FreeCAD Parametric Workbench (`v1.1`)**: https://github.com/ltt2003m-hash/freecad-mazelu-hx-workbench
- **Thermal Engineering MCP Server**: `https://mcp.wxjnhr.com/mcp` (`io.github.ltt2003m-hash/thermal-engineering-mcp`)
- **Direct Engineering Desk**: `sales@wxjnhr.com` | Tel / WhatsApp / WeChat: `+86 187 9561 3962`
