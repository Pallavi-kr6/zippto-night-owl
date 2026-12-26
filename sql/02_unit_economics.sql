-- fact: one row per order. Margin is computed for DELIVERED orders only.
CREATE OR REPLACE TABLE fact AS
WITH b AS (
  SELECT *, hour(created_ist) AS hr, CAST(created_ist AS DATE) AS d,
    1 + date_diff('day', DATE '2026-08-03', CAST(created_ist AS DATE))//7 AS week,
    created_ist >= TIMESTAMP '2026-09-28' AS post_launch
  FROM orders_clean),
night AS (  -- night store cost spread over that store-night's delivered orders
  SELECT store_id, d, 2300.0/count(*) AS store_cost FROM b
  WHERE hr < 4 AND status='DELIVERED' GROUP BY 1,2)
SELECT b.order_id, b.customer_id, b.store_id, b.city, b.d, b.week, b.hr, b.post_launch,
  CASE WHEN hr<4 THEN '1 Night 00-04' WHEN hr<12 THEN '2 Morning 06-12' WHEN hr<17 THEN '3 Afternoon 12-17'
       WHEN hr<22 THEN '4 Evening 17-22' ELSE '5 Late 22-24' END AS hour_band,
  a.experiment_group AS grp, b.status, b.gmv, b.refund, b.discount, b.delivery_fee, b.promo_code,
  b.promised_minutes, b.delivered_minutes,
  CASE WHEN b.status='DELIVERED' THEN 0.22*(b.gmv-b.refund-b.discount)+b.delivery_fee ELSE 0 END AS net_revenue,
  CASE WHEN b.status='DELIVERED' THEN r.rider_cost_per_order ELSE 0 END AS rider_cost,
  CASE WHEN b.status='DELIVERED' THEN 7.0 ELSE 0 END AS packaging_cost,
  CASE WHEN b.status='DELIVERED' THEN coalesce(n.store_cost,0) ELSE 0 END AS store_cost
FROM b
JOIN rider_cost r ON r.hour=b.hr
JOIN assignment a USING (customer_id)
LEFT JOIN night n ON n.store_id=b.store_id AND n.d=b.d AND b.hr<4;

ALTER TABLE fact ADD COLUMN cm DOUBLE;
UPDATE fact SET cm = net_revenue - rider_cost - packaging_cost - store_cost;
