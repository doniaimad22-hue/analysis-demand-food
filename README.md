# Demand Analysis for a Meal-Delivery Company

**Summary**
1. Demand is concentrated: 5 of 14 categories and 22 of 51 meals make about 80% of the 119.6M orders; Beverages alone are 33.9%.
2. Meals featured by email or on the homepage sell about 2.5× more than the same meal in the same center without promotion (+151%, 3,110 meal-center pairs, p < 0.001).
3. Discount alone shows no consistent lift: 0–10% discounts have the same average orders as no discount (205 vs 206); most of the discount–orders link comes from discounts bundled with promotions.
4. Weekly demand swings between 380K and 1.30M orders, and 13 high-volume meals with above-median volatility make 43% of all orders.
5. Center type matters: TYPE_B centers average 2.0M orders each, TYPE_A 1.6M, TYPE_C 1.1M.

Data: 77 centers, 51 meals, 145 weeks, 456,548 rows. The merge changed neither the rows nor the total orders.

## KPIs
| KPI | Value |
|---|---|
| Total orders | 119,557,485 |
| Average weekly orders | 824,534 |
| Revenue (price × orders) | 31.92 billion (currency units) |
| Average discount | 5.7% |
| Rows with a promotion (email or homepage) | 14.8% (email 8.1%, homepage 10.9%) |
| Volatility (CV) per meal | mean 0.93, range 0.58–1.45 |

## Answers
**Q1 Weekly demand** — Average 824,534 orders per week; low 380,065 (week 62), high 1,303,457 (week 48). The last 10 weeks average 746K versus 830K in the first 10: slightly lower, with large swings. ![](reports/figures/1_weekly_demand.png)

**Q2 Categories and meals** — Beverages 33.9%, Rice Bowl 17.5%, Sandwich 14.8%, Salad 9.2%, Pizza 6.2% (together 81.6%). Meal 2290 alone is 8.2% of orders. ![](reports/figures/2_categories.png) ![](reports/figures/3_pareto_meals.png)

**Q3 Centers** — No single center dominates (the largest has 3.6%; the top 8 have 22%). Total orders per center: TYPE_B 2.0M, TYPE_A 1.6M, TYPE_C 1.1M; the difference between types is statistically significant (Kruskal–Wallis p = 0.0014). Operating area correlates with total orders (r = 0.73), so larger areas may explain part of the gap. ![](reports/figures/4_center_types.png)

**Q4 Promotions** — Comparing the same meal in the same center with and without the flag: email +165% (237 → 629 orders, 2,830 pairs), homepage +153% (234 → 590, 2,928 pairs), either +151% (216 → 541, 3,110 pairs). 97.5% of pairs sold more with a promotion; paired Wilcoxon p < 0.001. Both flags together average 816 orders versus 211 with neither. ![](reports/figures/5_promo_box.png)

**Q5 Discount** — Raw correlation with orders is 0.21, but promoted rows carry an 18% average discount versus 3.5% otherwise, so the two effects are mixed. Among non-promoted rows: no discount 206, 0–10% 205, 10–20% 264, above 20% 211 orders. The relationship is weak and not monotonic. ![](reports/figures/6_discount_scatter.png)

**Q6 Volatility** — Highest priority (volatile and large): meals 1971 (CV 1.45), 2290, 1754, 1727, 2490, then 1109. 13 meals are above the median in both volume and CV and make 43% of orders. ![](reports/figures/7_volatility.png)

**Extra (own touch) — promotion dependence by category** — Promotion lift is largest in Seafood (+348%), Sandwich (+271%) and Rice Bowl (+264%), and smallest in Extras (+15%) and Biryani (+29%); promoted rows account for 31.2% of all orders (60% for Pizza, 56% for Seafood). Purchasing should follow the promotion calendar most closely for these categories. ![](reports/figures/8_promo_lift_by_category.png)

## Forecast (optional) — next 10 weeks
Validation on weeks 136–145 (trained on weeks 1–135), MAE per meal-center-week: previous-week baseline 110.3, Linear Regression 75.6, Random Forest 71.2 (35.5% lower than baseline). For weekly totals the Random Forest and the baseline are similar (6.2% vs 6.0% error), so the benefit is in per-center ordering, not in the company total. Forecasts for `test.csv` (weeks 146–155) are in `reports/forecast_test.csv`. Use: order the forecast plus a safety buffer, larger for the volatile meals of Q6, and raise it when a promotion is scheduled. ![](reports/figures/9_forecast_validation.png)

## Recommendations
1. **Hold extra safety stock for the 13 high-volume, high-volatility meals** (start with 1971, 2290, 1754). Evidence: 43% of orders, CV up to 1.45. KPI: stock-out rate and waste on these meals.
2. **Plan purchasing from the promotion calendar.** Promoted meals sell about 2.5× more, so raise orders before an email or homepage feature. KPI: forecast error (MAE) in promotion weeks, and waste after them.
3. **Test discounts and promotions in a controlled way** (stagger across similar centers) before spending more on deep discounts, since discounts under 10% show no lift alone. KPI: incremental orders and margin per promotion.

## Limitations
- This is observational data: association is not causation. Promotions may be given to meals that were already about to sell well.
- Promotions and discounts overlap, so their separate effects cannot be fully split.
- The assignment brief says there are no real dates, but train.csv contains week_start/week_end (2024-01-01 to 2026-10-05); I used week numbers only and did not model seasonality.
- Cities and regions are coded; no costs or margins, so revenue is not profit.
- Missing meal-center weeks may mean "not offered", so averages cover observed weeks only.
- Outliers were kept (mostly promotion peaks); see `docs/decisions_cleaning.md`.

## Find Skills
I asked GitHub Copilot to look for ready-made skills that could help with this demand analysis. I did not adopt an off-the-shelf skill unchanged; instead, I wrote two project-specific skills:
- **Found:** The search informed the workflows needed for this project; no ready-made skill was adopted unchanged.
- **Used / adapted:** `promo-effect` applies a matched comparison of the same meal in the same center, with paired testing and careful association (not causation) wording.
- **Used / adapted:** `demand-kpis` defines the project's demand, revenue, discount, promotion-share and meal-volatility metrics.
- **Not used:** Skills unrelated to these analyses. The tests in `docs/skills_tests.md` also confirm that the promotion skill did not trigger for an unrelated string-reversal request.

The promotion skill was used for the matched promotion analysis. KPI guidance from `demand-kpis` was applied, although Copilot reported that the skill could not be activated in that test. Test details are in [`docs/skills_tests.md`](docs/skills_tests.md).

## How AI was used
Claude (Anthropic) helped write the analysis code, notebook, report and slides; I reviewed the notebook's numbers and conclusions. GitHub Copilot helped find relevant skill ideas and test the two project-specific skills against `data/raw/train.csv`. When Copilot made an unrequested Arabic translation in `README.md`, I reverted that edit. All reported values come from [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb), run on the raw CSV files, which were not modified. Findings are observational and are described as associations, not causes.

## Repository
`AGENTS.md`, `.github/skills/` (2 skills), `.github/instructions/` (rules), `docs/` (cleaning decisions, skill tests), `notebooks/analysis.ipynb`, `reports/figures/` (10 figures), `reports/forecast_test.csv`. Put the CSV files in `data/raw/` (ignored by git).
