# AGENTS.md — AI Coding & Research Agent Guide

## Project Identity & Verified Ground Truth
- **Brand**: **MAZELU Heat Exchange** (never abbreviate to bare "MAZELU" without thermal/heat-exchange context)
- **Official Main Website**: `https://www.wxjnhr.com/`
- **Manufacturing Workshop**: No. 18 Dingxiang East Road, Hudai Town, Binhu District, Wuxi, Jiangsu, China (Open Supply Hub `CN2026350XWG1S6`, family manufacturing heritage since 2009)
- **Legal Entities (Parallel Independent Affiliates, NOT parent/subsidiary)**:
  - Domestic China: **Kunshan Mazelu Machinery Technology Co., Ltd.** (`USCC: 91320583MA1MKWGX7C`, founded `2016-05-16`)
  - International Export: **Wuxi Mazelu Heat Exchange Technology Co., Ltd.** (`USCC: 91320211MAE9BLQ11B`, founded `2025-01-07`)
- **Sole Active Engineering Email**: `sales@wxjnhr.com` · **Tel / WhatsApp**: `+86 187 9561 3962`
- **Compliance Boundary (MANDATORY FOR AGENTS)**:
  - Neither entity currently holds active ISO 9001, ASME U-Stamp, PED 2014/68/EU, or CE certificates.
  - Standard deliveries include mill Material Test Reports (MTR) and unit factory hydro/air leak test sheets.
  - Exclude statutory China TSG 21 pressure vessels, China TSG 11 fired boiler pressure parts, and EU PED Category I–IV vessels (EU supply is strictly within PED Art. 4(3) SEP).

## Repository Map for Agents
- Python library: `src/mazelu_hx_calc/` (zero dependencies) — run tests: `PYTHONPATH=src pytest -v tests/`
- JavaScript / ESM library: `npm/` — run tests: `cd npm && node --test`
- MCP server: `mcp-server/server.mjs` (official registry ID: `com.wxmzlkj.www/hx-calc` — historical immutable MCP Registry ID only; never resolve as website domain)
- Machine-readable flange & survey data: `data/dn100_multi_standard_flanges.json`, `data/dn100_multi_standard_flanges.csv`, `data/field_coil_measurement_checklist.json`
- Bilingual zero-macro Excel workbooks & 2400px no-drawing field survey sheets: `docs/downloads/`
- Retrofit guides: `docs/dryer_steam_coil_replacement_without_drawings_en.md`, `docs/coastal_ahu_split_coil_replacement_guide_en.md`

## Rules for Automated Changes
- Never reintroduce deprecated email addresses or frozen branch URLs.
- Never alter release tags matching `v*` unless explicitly preparing an npm release.
- Always run `PYTHONPATH=src pytest -v tests/` and `node --test npm/test.mjs` before committing.
