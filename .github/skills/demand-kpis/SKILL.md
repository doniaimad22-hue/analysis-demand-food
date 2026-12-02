---
name: demand-kpis
description: Compute demand KPIs: total orders, average weekly orders, revenue, average discount, promo share, and per-meal volatility (CV). Use when asked for performance indicators.
---
- Total orders = sum(num_orders); weekly average = mean of weekly sums.
- Revenue = checkout_price * num_orders.
- Discount = (base_price - checkout_price) / base_price.
- Promo share = share of rows with email or homepage flag = 1.
- CV per meal = std / mean of num_orders; rank by CV and volume together.
Print each KPI with its formula. Do not use for hypothesis tests.
