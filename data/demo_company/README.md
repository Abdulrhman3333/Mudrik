# Demo company (task 0.4)

**Everything in this folder is invented demo data, not from a real company.** Say so in the demo and the report. Replace it if a real Riyadh studio shares its catalog.

| File | Holds | Schema (`backend/schemas.py`) |
|---|---|---|
| `catalog.csv` | 66 features: 25 shared, 16 ordering, 12 booking, 13 listings | `CatalogRow` |
| `rates.csv` | Hourly rate per role in SAR | `RateRow` |
| `company.json` | Name, minimum project size, timeline, integrations, client settings | `CompanyProfile` |
| `past_projects.json` | 10 past projects with feature lists and actual hours | `PastProject` |

## How the numbers were made
- Effort ranges are rough developer-hour guesses per feature, not measured.
- `requires` lists other catalog ids. `variant_group` marks alternatives: a spec picks at most one feature per group (e.g. `order_tracking_status` or `order_tracking_live_map`).
- `status`: `supported`, `needs_provider_setup` (needs an outside account such as a payment gateway or Nafath), `not_offered`, `unknown`.
- Past projects: each feature list was closed under `requires`. Actual hours = sum of feature midpoints x 1.35 (design, QA and PM overhead) x random noise between 0.85 and 1.3, rounded to 10. Duration assumes about 50 to 70 team hours per week, minimum 3 weeks.
- Because past hours were generated from the catalog midpoints, **they cannot be used to prove an estimator works**. They only let the pipeline run end to end.

`python -m pytest backend/tests/test_contracts.py` checks every file against its schema.
