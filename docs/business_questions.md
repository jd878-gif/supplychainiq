# Business questions answered by the star schema

The Gold star schema (`notebooks/databricks/32_gold_star_schema`) was built for these questions.
Each one was hard to answer consistently on the wide Gold tables. Run them in the Databricks SQL editor.

| # | Who asks | Question | What makes it work |
|---|---|---|---|
| 1 | Procurement manager | Which suppliers caused the most lost sales last quarter? | SCD2 product + as-of supplier key resolved at load time |
| 2 | Supply-chain ops | Do suppliers with worse delivery performance cause more stockouts? | Conformed supplier and date dimensions (drill-across two facts) |
| 3 | Procurement | Which purchase orders are overdue right now, and how late are deliveries by month? | Accumulating snapshot + role-playing dates |
| 4 | Finance / BI | What was the average inventory per store per month? | Semi-additive `on_hand`: average over days, never sum |
| 5 | Store ops / marketing | Do stockouts rise on SNAP days and event days? | Conformed `dim_date` with SNAP and event attributes |

## 1. Lost sales by supplier, latest quarter (point-in-time attribution)
```sql
WITH q AS (
  SELECT MAX(d.year * 10 + d.quarter) AS yq
  FROM supplychainiq.gold.fct_inventory_daily f JOIN supplychainiq.gold.dim_date d USING (date_key))
SELECT sp.supplier_id,
       ROUND(SUM(f.est_lost_revenue), 0)                                          AS est_lost_revenue,
       ROUND(SUM(f.est_lost_units) / (SUM(f.units_sold) + SUM(f.est_lost_units)), 4) AS lost_sales_rate
FROM supplychainiq.gold.fct_inventory_daily f
JOIN supplychainiq.gold.dim_date d      USING (date_key)
JOIN supplychainiq.gold.dim_supplier sp USING (supplier_key)
WHERE d.year * 10 + d.quarter = (SELECT yq FROM q)
GROUP BY sp.supplier_id
ORDER BY est_lost_revenue DESC
LIMIT 10;
```
The supplier is the one that supplied the item **on that day** (products switch suppliers over time).
It is resolved once at load time, so every analyst gets the same answer from a plain join.

## 2. Drill-across: delivery performance vs stockouts (supplier x month)
```sql
WITH deliveries AS (
  SELECT sp.supplier_id, d.year, d.month, AVG(f.is_otif) AS otif_rate, COUNT(*) AS pos_delivered
  FROM supplychainiq.gold.fct_po_delivery f
  JOIN supplychainiq.gold.dim_date d ON d.date_key = f.arrival_date_key
  JOIN supplychainiq.gold.dim_supplier sp USING (supplier_key)
  WHERE f.arrival_date_key <> -1
  GROUP BY ALL),
inventory AS (
  SELECT sp.supplier_id, d.year, d.month, AVG(f.stockout_flag) AS stockout_rate,
         SUM(f.est_lost_revenue) AS est_lost_revenue
  FROM supplychainiq.gold.fct_inventory_daily f
  JOIN supplychainiq.gold.dim_date d USING (date_key)
  JOIN supplychainiq.gold.dim_supplier sp USING (supplier_key)
  GROUP BY ALL),
joined AS (SELECT * FROM deliveries JOIN inventory USING (supplier_id, year, month))
SELECT ROUND(CORR(otif_rate, stockout_rate), 3) AS corr_otif_vs_stockout_rate,
       COUNT(*)                                 AS supplier_months
FROM joined;
```
Two facts with different grains (one row per PO, one row per store-item-day) are each aggregated to a
common grain (supplier x month), then joined. That is only possible because both facts use the same
**conformed** supplier and date dimensions.

## 3. Overdue purchase orders now, and lateness by month (accumulating snapshot)
```sql
-- overdue right now
SELECT sp.supplier_id, COUNT_IF(f.is_overdue_open = 1) AS overdue_open_pos
FROM supplychainiq.gold.fct_po_delivery f
JOIN supplychainiq.gold.dim_supplier sp USING (supplier_key)
GROUP BY sp.supplier_id
ORDER BY overdue_open_pos DESC
LIMIT 10;

-- lateness trend by expected-delivery month (dim_date playing the "expected date" role)
SELECT d.year, d.month,
       ROUND(AVG(f.is_on_time), 3)                                   AS on_time_rate,
       ROUND(AVG(CASE WHEN f.days_late > 0 THEN f.days_late END), 1) AS avg_days_late_when_late
FROM supplychainiq.gold.fct_po_delivery f
JOIN supplychainiq.gold.dim_date d ON d.date_key = f.expected_date_key
WHERE f.arrival_date_key <> -1
GROUP BY ALL
ORDER BY d.year, d.month;
```

## 4. Average inventory per store per month (semi-additive measure)
```sql
SELECT s.store_id, d.year, d.month,
       SUM(f.on_hand)                                      AS wrong_sum_over_days,
       ROUND(SUM(f.on_hand) / COUNT(DISTINCT f.date_key))  AS avg_daily_on_hand
FROM supplychainiq.gold.fct_inventory_daily f
JOIN supplychainiq.gold.dim_date d  USING (date_key)
JOIN supplychainiq.gold.dim_store s USING (store_key)
GROUP BY ALL
ORDER BY s.store_id, d.year, d.month;
```
`on_hand` can be summed across stores and items on one day, but not across days. The first column is
the classic dashboard bug: about 30x too large for a month.

## 5. Stockouts on SNAP days and event days
```sql
SELECT CASE WHEN (s.state_id = 'CA' AND d.snap_ca = 1) OR (s.state_id = 'TX' AND d.snap_tx = 1)
              OR (s.state_id = 'WI' AND d.snap_wi = 1) THEN 'SNAP day' ELSE 'non-SNAP day' END AS snap,
       d.has_event,
       ROUND(AVG(f.stockout_flag), 4)  AS stockout_rate,
       ROUND(AVG(f.units_sold), 3)     AS avg_units_per_item_day
FROM supplychainiq.gold.fct_inventory_daily f
JOIN supplychainiq.gold.dim_date d  USING (date_key)
JOIN supplychainiq.gold.dim_store s USING (store_key)
GROUP BY ALL
ORDER BY snap, d.has_event;
```
