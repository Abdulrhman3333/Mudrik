# Real estate gold scenarios (R5.3)

`re_gold_scenarios.json`: 12 demo plots with known answers for the rules engine and the land price lookup, shaped like `data/gold_scenarios.json` (list of scenarios: `id`, `category`, `brief_type`, `language`, `messages`, `budget_sar_max`, `tags`) plus `plot`, `request`, `expected_rules`, `expected_violations` and `expected_land_price`.

**Synthetic plots in real districts.** Every plot is made up (area, frontage, street widths, budget), but the district, its id and its land prices are real (`clean/district_prices.csv`). Synthetic share: 100% of the plots, 0% of the prices.

| Group | Scenarios | What it tests |
|---|---|---|
| Busy districts | RE001–RE004 | normal villas, interior and corner plots, high-confidence prices |
| Thin districts | RE005–RE008 | 1–3 deeds: the engine must flag a weak price |
| Edge cases | RE009–RE012 | street 36 m (front setback 6 m), 400 vs 410 m² parking boundary (with RE005), apartment building, a district with no REGA land deals |
| Illegal requests | RE003, RE006, RE009, RE012 | coverage above 75%, front setback under the minimum (twice), a second full floor on a villa |

How the answers were made:
- **By hand from `clean/zoning_rules.json`** (MOMAH 2024, pages 17, 21, 25), not with engine code, so the test can catch engine bugs. Each scenario has a `working` line with the arithmetic.
- Rectangular plots. Envelope = (frontage − side setbacks) × (depth − front − rear). Max ground footprint = min(envelope, coverage cap × area). Upper annex = 70% of the first or typical floor.
- Setbacks: street side = street width ÷ 5, minimum 3 m (front) or 2 m (side street); 6 m minimum on streets 30 m or wider; neighbours 1.5 m for villas, 2 m for apartment buildings up to 5 floors.
- Parking: villas 1 space up to 400 m², 2 above; apartment buildings 1.5 per apartment, rounded up.
- Ground-floor annexes inside the setbacks (allowed up to 70% of the perimeter, 4.5 m high) are left out on purpose.
- Land price: `district_prices.csv`, type land, the district's last 4 quarters with data. `confidence` is `high` for busy districts and `low` when cells are thin or quarters disagree a lot (RE011, Al Narjis: 170 to 8,475 SAR/m²).

Open points for the reviewer (Abdulrhman):
- RE009: for streets 30 m or wider, is the front setback "at least 6 m" or "street ÷ 5 (7.2 m), at least 6 m"? The answer here uses 6 m.
- The rules are still `verified: false` (R5.7). If a number in `zoning_rules.json` changes, update the scenarios that use it.
