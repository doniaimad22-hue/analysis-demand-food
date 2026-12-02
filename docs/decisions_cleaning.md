# Cleaning decisions (decisions_cleaning)

| Problem | Count | Decision | Reason |
|---|---|---|---|
| Missing values in train | 0 | None needed | Nothing to fix |
| Duplicate rows (id or week+center+meal) | 0 | None | Clean |
| Merge row/order change | 0 (456,548 rows and 119,557,485 orders before and after) | Merge with validate="m:1" | Verifies no duplication |
| checkout_price > base_price | 116,101 (25.4%); median markup 0.37%, only 814 rows above 10% | Kept; discount may be negative | Tiny markups look like pricing noise; dropping would remove a quarter of the data |
| Outliers (orders > Q3+3×IQR = 1,134) | 13,245 (2.9%), 20.7% of orders; 65% are promoted rows | Kept and flagged | Mostly real promo peaks, not errors |
| Zero orders | 0 | None | Weeks with no sales are absent rows |
| Incomplete weeks per meal-center | 2,129 of 3,597 series have gaps; 2,350 lack the full 145 weeks | Not filled with zeros; means use observed weeks | A missing row may mean "not offered", not zero demand |
