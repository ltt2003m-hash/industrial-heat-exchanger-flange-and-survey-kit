# Which flange measurement breaks the tie?

**A drawing review for compressor cooler replacements** · MAZELU Heat Exchange · 2 January 2027

When the existing water box stays in place, matching the pitch circle does not identify the drilling series. In our 80 comparisons at equal nominal sizes, 30 pairs had the same count and pitch circle. Adding the outside diameter reduced that to 15. Adding both outside and hole diameters left **14 pairs indistinguishable by all four measurements**. A tie means only that four tabulated numbers match.

[One-page PDF](identity.pdf) · [40-row candidate lookup](lookup.csv) · [All 780 pairs](pairs.csv) · [15 measurement sets](field-sets.csv) · [Recalculation script](reproduce.py)

![DN32 hole diameter and DN80 flange outside diameter comparisons](comparison.png)

## What to ask for

1. **Look beyond the outside diameter.** The DN32 entries labelled JIS 10K and GOST PN16 Row 1 both list 135 mm outside diameter and four holes on a 100 mm circle. The listed hole diameters differ by 1 mm.
2. **Look beyond the holes.** For DN80, three rows list eight 18 mm holes on a 160 mm circle. A 195 mm outside diameter separates one row from two 200 mm rows. EN and HG remain tied.
3. **Identify the reference face.** The four numbers omit rotation. Our [fixed-datum example](../cooler-core/) illustrates how pattern orientation changes the comparison. Include the drawing designation and revision, rating, viewing end, locating features, sealing face, gasket and partition geometry in a [cooler core replacement enquiry](https://www.wxjnhr.com/en/oem-compressor-cooler-replacement.html).

## Reproduce the calculation

Download this repository and run `python studies/flange-identity/reproduce.py` with Python 3.9 or newer. The script reads the [frozen study inputs](../2026-12/inputs.csv), compares all 40 × 39 / 2 unordered pairs and cross-checks each count by grouping exact decimal values. Filter `same_nominal = 1` for eight sizes × ten pairs. The other 700 comparisons span different sizes. In this sample they add no ties for count plus pitch circle. The full four-field signature identifies 21 rows uniquely **within this sample**. The remaining 19 rows fall into eight groups and account for the 14 tied pairs.

| Fields, starting with count and pitch circle | Tied pairs of 80 |
|---|---:|
| Starting fields only | 30 |
| Add hole diameter alone | 24 |
| Add outside diameter alone | 15 |
| Add both diameters | 14 |

The first-difference column checks count, pitch circle, hole diameter and outside diameter in that order. All dimensional differences are absolute millimetres. The lookup returns row identifiers, including the starting row. There is no allowance for measurement error or rounding.

## Data limits and credit

The [December data audit](../2026-12/#1-a-second-check-after-the-bolt-circle) covers HG/T 20592-2009 PN16, EN 1092-1 PN16, ASME B16.5 Class 150, JIS B2220 10K and GOST 33259-2015 PN16 Row 1 for DN25, 32, 40, 50, 80, 100, 250 and 300. It excluded DN65, 125, 150 and 200 after inconsistencies between two same-publisher tables. Outside cross-checks for the illustrated series include [HISAKA, JIS 10K](https://www.hisaka.co.jp/valve/english/techdoc-en/techdoc04-en/) and [cBallast, EN PN16](https://cballast.com/documents/pn16-flange-dimensions-en-1092-1). Reference tables may use different rounding conventions, including for ASME dimensions. We have not verified every entry against a controlling standard. The counts describe the frozen dataset alone.

Nominal size does not establish bore. No pressure equivalence, approval for fit, fabrication or service is implied. Confirm the governing specification and approved drawings with the responsible engineer.

**Suggested citation** — Taotao Liu, MAZELU Heat Exchange. *Which flange measurement breaks the tie?* Version 1.0, 2 January 2027. Cite the figure and field set used, with the Git commit permalink. [Reuse terms](../../LICENSE).
