# Sulfuric-Acid Dew Point (Verhoff-Banchero) & 09CrCuSb (ND Steel) Air Preheater Manual

> Maintained by **MAZELU Heat Exchange** (https://www.wxjnhr.com/en/equipment/fgc.html | `sales@wxjnhr.com` | `+86 187 9561 3962`).
> Live Browser Calculator (EN/RU): https://ltt2003m-hash.github.io/flue-gas-acid-dew-point-nd-steel-calculator.html

## 1. Verhoff-Banchero (1974) Sulfuric-Acid Dew-Point Equation

When sulfur-bearing flue gas from industrial kilns, paint/coating ovens, or biomass dryers cools toward 110–155 °C, trace $SO_3$ combines with water vapor to condense corrosive sulfuric acid on cold-end finned tubes. The industry-standard **Verhoff & Banchero (1974)** correlation predicts the dew point $T_{dp}$ (in Kelvin):

```text
1000 / T_dp(K) = 2.276 - 0.02943 * ln(P_H2O) - 0.0858 * ln(P_SO3) + 0.0062 * ln(P_H2O) * ln(P_SO3)
```

where $P_{H_2O}$ and $P_{SO_3}$ are partial pressures in **mmHg** ($1\text{ atm} = 760\text{ mmHg}$).

- **Calibration Example**: At $8\%\text{ H}_2\text{O}$ ($60.8\text{ mmHg}$) and $10\text{ ppm SO}_3$ ($0.0076\text{ mmHg}$) at $1.0\text{ atm}$, $T_{dp} \approx 135.1\,^\circ\text{C}$.

## 2. Metallurgical Selection: 09CrCuSb (ND Steel) vs 316L vs 20# Carbon Steel

| Material | Cold-End Acid Dew-Point Behavior (110–150 °C) | Recommended Fin Structure | Non-Statutory Scope Boundary |
| :--- | :--- | :--- | :--- |
| **09CrCuSb (ND Steel)** | Forms Cu/Sb-enriched passive layer resisting dilute $H_2SO_4$ dew-point corrosion | High-frequency helical welded fin (8–12 mm anti-dust spacing) | Strictly atmospheric (&lt;0.1 MPa) flue-gas air preheaters; excludes statutory TSG 11-2020 pressure-retaining boiler components |
| **316L Stainless Steel** | Strong in wet chloride/coastal environments; susceptible to localized pitting in hot dilute sulfuric acid | Extruded, G-embedded, or HF-welded fin | Preferred for coastal AHU coils and washdown air heaters |
| **20# Carbon Steel** | Rapid thinning once tube wall drops below $T_{dp}$ | HF-welded or wound fin for hot-end sections (&gt;$T_{dp} + 30\,^\circ\text{C}$) | Pair with replaceable ND-steel cold-end cassette for maintenance |

## 3. Dusty Exhaust Anti-Fouling & Inspection Clearances

- Keep fin pitch at **8–12 mm** for dusty exhaust; avoid narrow 2.5–3.2 mm HVAC spacing.
- Split the exchanger into a **removable cold-end ND-steel cassette** with bolted access doors, soot-blowing clearance, and tube-wall thermocouple monitoring points at the coldest air-inlet corner.
- Official Technical Reference: https://www.wxjnhr.com/en/news/nd-steel-09crcusb-flue-gas-heat-exchanger.html | Russian Portal: https://www.wxjnhr.com/ru/
