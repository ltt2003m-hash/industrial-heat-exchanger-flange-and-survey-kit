---
title: Why DN100 Industrial Heat Exchanger Flanges Fail to Mate Across HG/T, EN 1092-1, GOST 33259, ANSI B16.5 & JIS B2220 (Open Python/JS Checker)
published: true
canonical_url: https://www.wxmzlkj.com/geo/flange-and-inspection-guide-en.html
tags: engineering, opensource, javascript, python
---

One of the most expensive site delays in industrial plant retrofits happens when a maintenance team orders a replacement **DN100 / 4" finned-tube air heater, air cooler, or atmospheric flue-gas air preheater** using only the nominal pipe size.

When the unit arrives on site, the bolt holes do not line up.

## The Exact Geometry Behind DN100 Non-Interchangeability

Below is the verified dimensional comparison across eight common DN100 (4" / 100A) flange ratings encountered on European, CIS/Russian, North American, East Asian, and Chinese industrial lines:

| Standard | Rating | OD (mm) | PCD (mm) | Bolts × Hole | Key Site Trap |
|---|---|---:|---:|---|---|
| **HG/T 20592-2009** | PN16 | 220.0 | 180.0 | 8 × Ø18 | Matches EN 1092-1 PN16 bolt circle; incompatible with ANSI & JIS |
| **EN 1092-1** | PN16 | 220.0 | 180.0 | 8 × Ø18 | Verify Type B1 raised-face height before mating with HG/T |
| **GOST 33259** | PN16 | 215.0 | 180.0 | 8 × Ø18 | OD is 5 mm smaller than EN 1092-1; check facing B/C/D/E/F |
| **GOST 33259** | PN25 | 230.0 | 190.0 | 8 × Ø22 | Close to ANSI Class 150 OD/PCD, but bolt hole is 22 mm vs 19.1 mm! |
| **ANSI B16.5** | Class 150 | 228.6 | 190.5 | 8 × Ø19.1 | PCD is 10.5 mm larger than PN16 (180 mm) — strictly non-interchangeable |
| **ANSI B16.5** | Class 300 | 254.0 | 200.2 | 8 × Ø22.4 | Incompatible with Class 150, PN, and JIS |
| **JIS B2220** | 10K | 210.0 | 175.0 | 8 × Ø19 | PCD is 5 mm smaller than PN16 (180 mm) |
| **JIS B2220** | 20K | 225.0 | 185.0 | 8 × Ø23 | Incompatible with 10K, PN, and ANSI |

## Open-Source Checker (`mazelu-hx-calc`)

To prevent blind flange pairing and regulatory boundary mistakes during preliminary scoping, our engineering team at **Wuxi Mazelu Heat Exchange Technology Co., Ltd.** published a zero-dependency JavaScript (`npm`) and Python toolkit under the MIT license.

```bash
npm install mazelu-hx-calc
```

```js
import { checkFlangePairCompatibility, checkRegulatoryScope } from "mazelu-hx-calc";

console.log(checkFlangePairCompatibility("HG/T 20592 PN16", "ANSI B16.5 Class 150"));
// { standard_a: 'HG/T 20592 PN16', standard_b: 'ANSI B16.5 Class 150', pcd_diff_mm: 10.5, od_diff_mm: 8.6, verdict: 'NON_INTERCHANGEABLE' }

// Check EU/UK non-statutory boundary (PS <= 0.5 bar exempt or <= DN25 SEP)
console.log(checkRegulatoryScope({ equipmentType: "finned_air_heater", designPressureMpa: 0.04, market: "EU" }));
```

## Four Mandatory Field Measurements Before Ordering Without Drawings

1. **Flange OD, PCD, Bolt Count × Hole Diameter, and Facing Type** (never guess from DN alone).
2. **Finned Core Area (`FH × FL`) and Casing Envelope (mm)**.
3. **Handing (`LH` / `RH` facing airflow)** and nozzle centerlines from bottom/inlet edges.
4. **Operating Conditions & Material Selection**: Verify whether sulfur-bearing flue gas cools below ~150 °C (where **ND steel `09CrCuSb`** outperforms ordinary carbon steel in sulfuric acid dew-point condensation).

## Try It Live & Reference Docs

- **Live Browser Calculator & Open JSONL Dataset**: https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/
- **Read the Docs Manual**: https://industrial-heat-exchanger-flange-and-survey-kit.readthedocs.io/en/latest/
- **GitHub Repository**: https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit
- **Printable Field Measurement Sheet**: https://www.wxmzlkj.com/geo/coil-measurement-sheet.html
