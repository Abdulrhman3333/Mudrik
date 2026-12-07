# Real estate slide pack (R5.2)

Three charts for the "next sector" part of the 9 Dec presentation. 1600 × 900 PNG, Arabic labels.
Rebuild: `python data/real_estate/scripts/06_slide_charts.py` (numbers in `numbers.json`).

Arabic: matplotlib 3.11+ shapes Arabic itself; older versions need `arabic_reshaper` + `python-bidi`,
which the script applies automatically. Check the PNGs after any rebuild.

## Takeaways (one line per chart)

| Chart | Takeaway | Source |
|---|---|---|
| `01_land_price_map.png` | سعر متر الأرض السكنية في الرياض يتراوح بين حوالي 150 و 13,750 ريال حسب الحي (أعلاها الخزامى والنخيل والازدهار)، فالحي هو أول مدخل يحتاجه السيناريو. | REGA sales indicators 2024-Q1 to 2025-Q3, residential land, 174 of 189 districts, deed-weighted, adjusted to today's SAR with the GASTAT Riyadh price index |
| `02_built_vs_land.png` | في نفس الحي ونفس الربع، متر الفيلا يُباع بـ 1.7 ضعف متر الأرض ومتر الشقة بـ 1.8 ضعف (الوسيط). | REGA sales indicators 2024–2025, district × quarter cells with 3+ deeds; villa n = 629, apartment n = 524 |
| `03_rental_yield.png` | العائد الإيجاري الإجمالي في الرياض بين 3% و 5% سنويًا: 4.5% للفلل، 4.3% للشقق والدوبلكس، 3.3% للأدوار (الوسيط). | REGA rental and sales indicators 2025, same district, type and quarter, cells with 3+ records |

English:
1. Residential land in Riyadh ranges from about 150 to 13,750 SAR/m² by district (highest: Al Khuzama, Al Nakheel, Al Ezdihar), so district is the first input a scenario needs.
2. In the same district and quarter, villas sell at a median 1.7× the land price per m² and apartments at 1.8×.
3. Gross rental yield in Riyadh is 3–5% a year: villas 4.5%, apartments and duplexes 4.3%, floors 3.3% (medians).

Not used as a headline on purpose: the city-wide MOJ trend (index 165). EDA finding 4 shows it is a mix effect, not a real price rise.
