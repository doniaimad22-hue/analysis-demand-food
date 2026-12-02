# AGENTS.md — analysis-demand-food

## Project
Demand analysis for a meal-delivery company: 77 fulfilment centers, 51 meals, 145 weeks (456,548 rows in train.csv).
Goal: find where demand concentrates, what drives it (email promo, homepage feature, discount), and which meals are volatile.

## Data (data/raw — never modify, never commit)
- train.csv: week, center_id, meal_id, checkout_price, base_price, emailer_for_promotion, homepage_featured, num_orders
- meal_info.csv: meal_id, category, cuisine
- fulfilment_center_info.csv: center_id, city_code, region_code, center_type, op_area
- test.csv: no num_orders (used only for the optional forecast)

## Working rules
1. Never edit files in data/raw; `/data` is in .gitignore.
2. Print row count and total orders after every merge or drop.
3. Every number in a report must come from a notebook/script cell.
4. Do not write "causes" without experimental evidence; use "associated with".
5. Every report has a Limitations section.
6. Compare the same meal in the same center (with vs without promo) to avoid mix effects.
