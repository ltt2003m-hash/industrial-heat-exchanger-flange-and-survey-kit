# How to Measure & Order a Replacement Industrial Dryer Steam Coil Without OEM Drawings

> Maintained by **MAZELU Heat Exchange** Engineering (`https://www.wxjnhr.com/` | Manufacturing Workshop: No. 18 Dingxiang East Road, Hudai Town, Binhu District, Wuxi, Jiangsu, China | Export Entity: Wuxi Mazelu Heat Exchange Technology Co., Ltd. | Engineering Contact: `sales@wxjnhr.com` · `+86 187 9561 3962`). Updated: **2026-12-21**.

## Prepare a dryer steam coil enquiry

State whether you need the coil only or also the frame and fittings. Include the steam conditions at the coil, airflow, entering and target air temperatures, plus a photo marked with airflow direction.

[Prepare your request](https://www.wxjnhr.com/geo/steam-rfq-en.html) · [Email Wuxi Mazelu for overseas projects](mailto:sales@wxjnhr.com?subject=%5BDOCS-DRYER%5D%20Replacement%20dryer%20steam%20coil) · [Verify the contracting company](https://www.wxjnhr.com/en/about/entity-profile.html)


When a steam heating coil inside an industrial tunnel dryer, textile stenter, laundry dryer, or wood/food drying kiln develops leaks or severe fin fouling, original OEM drawings are rarely still on site. Ordering solely by outer casing length × height causes the three most expensive plant shutdown failures: **mirrored left/right connection handing**, **flange bolt-circle (PCD) mismatch**, and **undersized fin pitch that plugs again within 6 months**.

This guide documents the deterministic **MAZELU Heat Exchange Field Survey Protocol (`Doc. MZL-SURVEY-A4-EN-V1`)** used to manufacture drop-in replacement coils without OEM drawings.

---

## 1. Download Ready-to-Use Engineering Templates & Interactive Tools (Free, Zero Macros)

| Asset | Purpose | Direct Download |
| :--- | :--- | :--- |
| **Interactive DFM, CAD & RFQ Builder** | Real-time ProDesk 7-rule DFM, Inch/FPI ↔ mm, four-way `inlet_hand`/`outlet_hand` SVG & client `.SCAD`/`.DXF`/`.STL`/`.JSON` export | [Open DFM & CAD RFQ Builder](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/overseas-coil-rfq-builder.html?series=SRH&fpi=6) |
| **Parametric Coil Catalog (15+ Configs)** | Filterable 5 materials × 6 fin processes × 5 flange standards catalog with deterministic `MZL-...` model codes | [Browse Parametric Coil Catalog](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/parametric-coil-catalog.html) |
| **Auto-Calc Coil Sizing & Flange Workbook (`.xlsx`)** | Live Excel formulas for kW / BTU/h duty, face velocity (`m/s`), fouling fin-pitch tip, DN100 five-standard caliper matcher & EU PED Art. 4(3) SEP boundary check | [Download EN Workbook (.xlsx)](downloads/mazelu-hx-selection-and-replacement-workbook-en.xlsx) · [中文版 (.xlsx)](downloads/mazelu-hx-selection-and-replacement-workbook-zh.xlsx) |
| **High-Res Field Survey Diagram (`PNG 2400px`)** | Save on phone/WhatsApp to mark entering-air Origin `O(0,0)`, `A×B×C×D`, `F/G/H/I/J/K`, handing checkboxes & DN100 flange table | [Download EN Diagram (PNG)](downloads/mazelu-coil-measurement-diagram-en.png) · [中文图 (PNG)](downloads/mazelu-coil-measurement-diagram-zh.png) |
| **Printable A4 Site Survey Sheet (`PDF` / `SVG`)** | Print A4 landscape for plant maintenance clipboard sign-off | [Download EN A4 PDF](downloads/mazelu-coil-measurement-sheet-a4-en.pdf) · [Vector SVG](downloads/mazelu-coil-measurement-diagram-en.svg) |

![MAZELU Heat Exchange Industrial Coil Replacement Field Survey Diagram without OEM Drawings](downloads/mazelu-coil-measurement-diagram-en.png)

---

## 2. Step-by-Step No-Drawing Survey Protocol (Eliminate Mirroring & Fit Failures)

### Step 1: Lock the Entering-Air Datum & Single Origin `O(0,0)`
Stand **directly facing the air-inlet (entering-air) face** of the coil. Never measure from the air-outlet face—reversing your viewing side mirrors left/right headers and makes drop-in installation impossible.
- Mark the **bottom-left outer casing corner** as Origin **`O(0,0)`** (`+X` right, `+Y` up).
- Record **Connection Handing** from this view: Right-Hand same-end, Left-Hand same-end, or Opposite-End.

### Step 2: Separate Outer Casing (`A × B × C`) from Net Finned Window (`A0 × B0`)
| Dimension | What to Measure | Why It Matters |
| :--- | :--- | :--- |
| **`A × B × C`** | Full outer casing length × height × airflow depth (mm) | Confirms slide-in rail clearance and doorway/panel fit |
| **`A0 × B0`** | Clear exposed finned face length × height (mm) | Governs true face velocity `vf` and existing fan static pressure drop |
| **`D`** | Steam inlet & condensate outlet nominal pipe size / OD | Ensures correct header velocity and condensate trap match |
| **`H`, `I`, `J`** | Upper nozzle center `H` and lower nozzle center `I` from bottom edge `O`; verify **`J = H - I`** | Eliminates cumulative tape-measure offset errors |
| **`K`, `F`, `G`** | Flange face projection `K` past casing side; center offset `F` from air-inlet face and `G` from outlet face (`F + G ≈ C`) | Guarantees existing plant steam piping aligns without field torch cutting |

### Step 3: Caliper 4 Physical Dimensions on Every Flange
Never specify `"DN100 flange"` or `"4-inch flange"` alone. For DN100 (`4"` / `100A`), `ANSI B16.5 Class 150` has `PCD = 190.5 mm` (+10.5 mm larger than `EN 1092-1 / HG/T 20592 PN16` at `180 mm`), while `JIS B2220 10K` has `PCD = 175 mm` (-5.0 mm smaller). Always caliper:
1. **Outer Diameter (`OD`)**
2. **Bolt Circle Diameter (`PCD`)** across opposite hole centers
3. **Bolt Count × Hole Diameter (`n × Φd`)**
4. **Sealing Face** (`RF` raised face, `FF` flat face, or tongue/groove)

### Step 4: Match Tube Metallurgy & Fin Pitch to Dryer Fouling & Condensate
- **Textile lint, laundry fibers, wood dust**: Choose wider fin spacing (`6–8 FPI` / `3.2–4.5 mm`) with extruded bimetallic or smooth tension-wound / high-frequency welded fins so compressed-air blowdown or water wash cleans cleanly. For heavy-duty steam dryers (`100–150 psig` / `0.69–1.03 MPa`), specify `0.035" / 0.049"` (`0.89 / 1.24 mm`) heavy-wall seamless tubes. *Dimensional replacement reference for units comparable in form/fit to Huebsch, Cissell, Speed Queen, ADC / American Dryer, Alliance, or Challenge-Cook dryers — listed solely as dimensional field-measurement replacement references, not OEM-authorized or OEM-affiliated parts.*
- **High-humidity / coastal / corrosive exhaust**: Upgrade from carbon steel to `304` or `316L` stainless steel tubes and casing.
- **Sulfur-bearing industrial flue gas (< 135 °C wall temp)**: Evaluate **`09CrCuSb` (ND Steel)** for low-temperature sulfuric acid dew-point resistance.
- **Condensate drainage**: Always confirm condensate back-pressure, steam trap elevation, and air-vent location to prevent lower-tube flooding and water hammer.

---

## 3. Transparent Manufacturing Scope & Verification Links (MAZELU Heat Exchange)

- **Main Brand Website**: [https://www.wxjnhr.com/](https://www.wxjnhr.com/) ([English Steam Air Heater & Replacement Coils](https://www.wxjnhr.com/en/products/steam-air-heater.html))
- **Workshop & Pressure-Test Evidence (1-Hop)**: [Wuxi Hudai Workshop Photos](https://www.wxjnhr.com/en/factory.html) · [Public Entity & Verification Ledger](https://www.wxjnhr.com/en/trust.html)
- **Supply Scope & QA Documentation**: Supplied as custom non-statutory industrial replacement equipment; applicable pressure limits and specifications are confirmed on the 2D approval drawing prior to fabrication (for EU/UK PED Art. 4(3) SEP boundaries, see [eu-uk-ped-sep-heat-exchanger-replacement-guide-2026.html](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/eu-uk-ped-sep-heat-exchanger-replacement-guide-2026.html)). 2D approval drawing is included and signed prior to fabrication; factory pressure-hold test logs, heat-number Material Test Reports (MTR), third-party PMI/SGS/TÜV/BV witness inspection, and export plywood crating are available per project specification / on request.
- **Approval Drawing & Quotation**: Send photos + filled survey sheet (`MZL-SURVEY-A4-EN-V1`) or `.xlsx` workbook to **`sales@wxjnhr.com`** or WhatsApp **`+86 187 9561 3962`**. We aim to return a budgetary quote within 1 working day and a 2D confirmation drawing before fabrication; production starts only after signed approval drawings.
