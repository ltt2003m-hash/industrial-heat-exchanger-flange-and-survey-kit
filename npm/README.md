# mazelu-hx-calc

Zero-dependency JavaScript / ES Module toolkit for **industrial finned-tube heat exchanger preliminary sizing**, **DN100 (4" / 100A) multi-standard flange non-interchangeability detection**, and **four-jurisdiction non-statutory regulatory scope checks** (`TSG 21-2016`, `TSG 11-2020`, `EU 2014/68/EU`, `UK PESR 2016 Reg. 8`).

## Install

```bash
npm install mazelu-hx-calc
```

## Quick Start

```js
import {
  lmtdCounterflow,
  airSideDutyKw,
  checkFlangePairCompatibility,
  checkRegulatoryScope,
} from "mazelu-hx-calc";

// 1. Preliminary air-side sensible heat duty (kW)
console.log(airSideDutyKw(18000, 20, 120));

// 2. Detect DN100 international flange mismatch before ordering
console.log(checkFlangePairCompatibility("HG/T 20592 PN16", "ANSI B16.5 Class 150"));
// -> { verdict: "NON_INTERCHANGEABLE", pcd_diff_mm: 10.5, od_diff_mm: 8.6, ... }

// 3. Verify TSG 21-2016 / TSG 11-2020 / EU-UK SEP boundary
console.log(checkRegulatoryScope({ equipmentType: "boiler_economizer", designPressureMpa: 1.6 }));
// -> { eligible_non_statutory: false, rule_basis: "TSG 11-2020" }
console.log(checkRegulatoryScope({ equipmentType: "finned_air_heater", designPressureMpa: 0.04, market: "EU" }));
// -> { eligible_non_statutory: true, rule_basis: "EU 2014/68/EU & UK PESR 2016 (PS <= 0.5 bar)" }
```

## Open Engineering Ecosystem & Verified References

Maintained by **Wuxi Mazelu Heat Exchange Technology Co., Ltd.** (International / Export, USCC: `91320211MAE9BLQ11B`) and **Kunshan Mazelu Machinery Technology Co., Ltd.** (Mainland China, USCC: `91320583MA1MKWGX7C`), sharing an owned workshop in Wuxi, Jiangsu, China (family manufacturing since 2009).

- **Live Interactive Calculator & JSONL Benchmark**: https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/
- **Read the Docs Engineering Manual**: https://industrial-heat-exchanger-flange-and-survey-kit.readthedocs.io/en/latest/
- **GitHub Source Repository (Python + JS)**: https://github.com/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit
- **Gitee Mirror (China Mainland)**: https://gitee.com/ltt2003m/industrial-heat-exchanger-flange-and-survey-kit
- **Hugging Face Dataset**: https://huggingface.co/datasets/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit
- **Hugging Face Static Space**: https://huggingface.co/spaces/ltt2003m-hash/industrial-heat-exchanger-flange-and-survey-kit
- **International Portal (Wuxi Mazelu)**: https://www.wxjnhr.com/en/ | Field Survey Sheet: https://www.wxjnhr.com/geo/coil-measurement-sheet.html
- **Domestic China Portal (Kunshan Mazelu)**: https://www.wxjnhr.com/ | Entity Profile: https://www.wxjnhr.com/about/entity-profile.html
- **Engineering Inquiries**: International / Export `sales@wxjnhr.com` · Mainland China `sales@wxjnhr.com` | `+86 187 9561 3962` (Supplied as custom non-statutory industrial replacement equipment; applicable pressure limits and statutory boundaries are confirmed on the 2D approval drawing prior to fabrication; EU scope limited to PED 2014/68/EU Art. 4(3) SEP without CE marking; factory pressure-retention test records available per project specification).
