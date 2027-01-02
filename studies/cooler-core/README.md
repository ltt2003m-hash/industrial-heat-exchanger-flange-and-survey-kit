# Compressor cooler core replacement | A bolt-circle check

**Why can two eight-hole tube sheets with the same pitch circle still miss by 31.2 mm?** A locating feature can fix the orientation of the water box. Viewed from the same end, one drawing may put a hole at the top and the other may place two holes on either side of that datum.

[Printable one-page figure](figure.pdf) · [High-resolution image](figure.png) · [Blank survey CSV](survey.csv) · [216 calculated examples](offsets.csv) · [Reproduce with Python](reproduce.py)

![Two eight-hole patterns on a 160 mm pitch circle. Fixed orientation, relative rotation 22.5 degrees, nearest centres 31.2 mm apart.](figure.png)

[Download the fillable core and bundle surveys](https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/cooler-core-survey.html) to record the viewing end, access constraints and service conditions.

## What to record before removal

On an existing photograph or approved drawing, label the viewing end, a fixed reference, the centre and the first hole clockwise from that reference. Keep the same view for both drawings. Record whether the core can rotate and whether a partition, key or locating pin fixes its position. Mark unknowns explicitly. This [compressor cooler core replacement survey](https://www.wxjnhr.com/en/oem-compressor-cooler-replacement.html) lists other dimensions needed for an enquiry.

## Worked geometry

For two concentric circles with identical diameter D, each with N uniformly spaced holes, take the relative rotation modulo the pitch 360°/N. Use the smallest absolute residual angle δ, in the range 0° through 180°/N. Nearest centre separation is the chord **D × sin(δ/2)** with the sine evaluated in degrees.

| D in mm | N | Relative rotation | Nearest offset in mm |
|---:|---:|---:|---:|
| 160 | 8 | 0° | 0.00 |
| 160 | 8 | 1° | 1.40 |
| 160 | 8 | 22.5° | 31.21 |
| 160 | 8 | 45° | 0.00 |
| 160 | 8 | 46° | 1.40 |

A full pitch moves each hole onto its neighbour. A half pitch gives the largest offset. A zero offset verifies only an idealised hole pattern. Check hole and fastener diameters, tolerances, gasket and partition paths, mating faces and the rest of the assembly separately. Unequal bolt circles, slots, eccentric patterns and different hole counts are outside this calculation.

## Reproduce or cite

Run `python reproduce.py` with Python 3.9+ to rebuild the table. The script checks the formula against the distances to all candidate hole centres in 2D. To try one comparison, run `python reproduce.py --example 160 8 22.5`. The CSV covers six illustrative diameters, six hole counts and six rotations per pair. Results are rounded to six decimals for reproducibility. Precision of the input measurements is separate.

**Scope** — All 216 examples are calculated geometry. No OEM dimensional data, field outcomes, assembly approval or manufacturing tolerances are supplied.

**Suggested credit** — Taotao Liu, MAZELU Heat Exchange. *Compressor cooler core replacement | A bolt-circle check*. Figure 1 and calculation table, 2 January 2027, version 1.0. Link to the specific Git commit for a fixed version. Reuse is covered by the [repository MIT licence](../../LICENSE). Include the licence notice when redistributing the materials.
