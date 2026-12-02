---
name: promo-effect
description: Test the effect of email promotions or homepage features on orders. Use when asked whether a promotion raises demand and by how much.
---
1. Build key = center_id + meal_id.
2. For each key, average num_orders with the flag on vs off; keep keys that have both.
3. Report mean % lift, median % lift, share of keys with higher orders.
4. Run a paired Wilcoxon test on on/off means.
5. State that discounts often coincide with promotions; check discount separately inside non-promo rows.
6. Wording: "associated with", never "causes".
Do not use for forecasting or data cleaning.
