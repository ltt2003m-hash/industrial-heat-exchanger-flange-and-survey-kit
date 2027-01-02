# ReFit 51.2 | What changes when a measured hole becomes an estimate?

**MAZELU Heat Exchange · 2 January 2027 · Software benchmark 1.0**

A replacement drawing can look complete while the provenance of a dimension changes. We kept the hole diameter numerically unchanged and varied its evidence label in a synthetic two-port comparison. In all 12 pairs of runs inside the demonstration window, the confirmed input allowed a marked reference overlay and the inferred input blocked it. No run approved production.

[One-page results](refit.pdf) · [360 numerical observations](phase.csv) · [48 comparison runs](replay.csv) · [Independent checker](reproduce.py)

## Experiment 1. Is one degree always the same distance?

A 1° rotation moves a hole centre by 1.396 mm on a 160 mm pitch circle and by 3.491 mm on a 400 mm circle. The demonstration rule requires both a residual rotation of at most 1° and a centre offset of at most 1.5 mm. These values describe the software under test. They have no status as installation tolerances.

We used six diameters (100, 160, 200, 250, 315, 400 mm), six counts (4, 6, 8, 10, 12, 16) and ten rotations relative to 15° (0, 0.4, 0.5, 0.75, 1, 1.01, half a pitch, a full pitch, −1 and one pitch plus 1 degree). All patterns were uniform and concentric. The comparison function returned 192 inside and 168 outside. The largest discrepancy between the three-decimal output and independently calculated nearest-centre distance was **0.000496 mm** when rounded to six places. This is a numerical rounding check on ideal inputs. It cannot measure instrument, image recognition or field accuracy.

## Experiment 2. Which outputs were permitted?

We varied one connection at a time on internal synthetic sample 5. Both ports start with eight holes on a 160 mm circle, 22.5° from the common reference. Each run changed the candidate angle by 0, 0.5, 1, 1.01, 5, 22.5, 45, −0.5, −1.01, −22.5, 45.5 or 46.01 degrees. The candidate hole diameter was either confirmed in the fixture or labelled inferred. Each combination started from a fresh copy.

| Diameter evidence | Inside demo window | Outside demo window |
|---|---|---|
| Confirmed | 12 review, reference DXF only | 12 conflict |
| Inferred | 12 pending, exports blocked | 12 conflict |

All 12 nonempty overlays contained a fabrication prohibition. The 48 comparisons produced zero candidate STEP or STL exports and zero manufacturing approvals. The comparison fixture has nominal connection data without the measured bore geometry needed for those solid exports. Other workflows were outside this test.

## How to verify

Run `python reproduce.py` in this directory with Python 3.9 or newer. The checker generates every expected test key, locates the nearest centre using 2D coordinates and checks classifications, file flags and missing or repeated combinations. In the CSV files, 1 indicates true and 0 false. Source states are experimental labels.

The captured results came from ReFit 51.2 by MAZELU Heat Exchange, build `2df58f114d92e1dbd3fa378a9d5f0681a8f5af51`. This is a manufacturer-run test. The open checker verifies the recorded outputs and the geometry independently. Re-running the application itself requires the private build. The two tables cover one mathematical function and one synthetic fixture. They do not represent 408 installations or establish a field error rate.

[Illustrated bolt-circle example](../cooler-core/) · [Dimensions to collect for a replacement cooler core](https://www.wxjnhr.com/en/oem-compressor-cooler-replacement.html)

**Suggested citation** — Taotao Liu, MAZELU Heat Exchange. *ReFit 51.2 | What changes when a measured hole becomes an estimate?* Software benchmark 1.0, 2 January 2027. Please specify the experiment and use its commit permalink. [Reuse terms](../../LICENSE).
