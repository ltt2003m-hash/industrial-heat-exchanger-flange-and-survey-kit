---
title: Finned-Coil Sizing & DN100 Flange Compatibility Checker
emoji: 🔧
colorFrom: blue
colorTo: green
sdk: static
pinned: false
license: mit
---

# Finned-Coil Preliminary Sizing, DN100 Flange Checker & Regulatory Scope Helper

Zero-dependency interactive static engineering tool and server-readable specification reference published by **Wuxi Mazelu Heat Exchange Technology Co., Ltd.** (`https://www.wxjnhr.com/about/entity-profile.html`, USCC `91320211MAE9BLQ11B`, family heat-exchanger manufacturing since 2009; shared Wuxi Hudai workshop with domestic Mainland China affiliate **Kunshan Mazelu Machinery Technology Co., Ltd.**, `https://www.wxjnhr.com/`).

## DN100 (4" / 100A) Multi-Standard Flange Reference Matrix

| Standard | Nominal | OD (mm) | PCD (mm) | Bolts × Hole (mm) | Facing | Bolt-Circle Matches |
|---|---|---:|---:|---|---|---|
| HG/T 20592 PN16 | DN100 | 220.0 | 180.0 | 8 × Ø18.0 | RF / MFM / TG | EN 1092-1 PN16, GOST 33259 PN16 |
| EN 1092-1 PN16 | DN100 | 220.0 | 180.0 | 8 × Ø18.0 | Type B1 (RF) | HG/T 20592 PN16, GOST 33259 PN16 |
| GOST 33259 PN16 | DN100 | 215.0 | 180.0 | 8 × Ø18.0 | Type B / E | HG/T 20592 PN16, EN 1092-1 PN16 |
| GOST 33259 PN25 | DN100 | 230.0 | 190.0 | 8 × Ø22.0 | Type B / C / E | None |
| ANSI B16.5 Class 150 | 4 inch | 228.6 | 190.5 | 8 × Ø19.1 | RF / FF | None |
| ANSI B16.5 Class 300 | 4 inch | 254.0 | 200.2 | 8 × Ø22.4 | RF / RTJ | None |
| JIS B2220 10K | 100A | 210.0 | 175.0 | 8 × Ø19.0 | RF / FF | None |
| JIS B2220 20K | 100A | 225.0 | 185.0 | 8 × Ø23.0 | RF / FF | None |

## Verified Workshop Materials & Six Fin-Bonding Processes

- **Verified tube materials**: copper, 304 stainless steel, 316L stainless steel, carbon steel, ND steel (`09CrCuSb`).
- **Six fin-bonding methods**: wound fin, plate/collar fin, embedded G-fin, extruded integral fin, high-frequency welded fin, brazed fin.
- **Compliance & inspection**: sizing and interfaces follow `GB/T 151` engineering practice with factory hydrostatic/pneumatic pressure-retention test records per unit; EU/UK exports strictly follow `PS <= 0.5 bar` atmospheric coils or `<= DN25` Sound Engineering Practice (SEP) replacement cores without third-party pressure-vessel conformity marking; CN projects follow `TSG 21-2016` Art. 1.5 and exclude `TSG 11-2020` statutory fired pressure parts.

## Engineering Resources

- **Official Export Site**: https://www.wxjnhr.com/
- **No-Drawing 4-Group Field Measurement Sheet**: https://www.wxjnhr.com/geo/coil-measurement-sheet.html
- **GitHub Repository**: https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit
- **Live GitHub Pages Mirror**: https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/
- **npm Package**: https://www.npmjs.com/package/mazelu-hx-calc
- **Engineering Contact (Export)**: `sales@wxjnhr.com` | `+86 187 9561 3962` (Supplied as custom non-statutory industrial replacement equipment; applicable pressure limits and statutory boundaries are confirmed on the 2D approval drawing prior to fabrication; EU scope limited to PED 2014/68/EU Art. 4(3) SEP without CE marking; manufactured in Wuxi, Jiangsu, China `CN`).
