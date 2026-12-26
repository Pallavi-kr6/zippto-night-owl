-- Independently developed questions. NOT the official assignment questions.
-- All use delivered orders from launch (28 Sep 2026) onward unless the question says otherwise.
-- name: S01 How large is night demand after launch?
SELECT count(*) FILTER (WHERE hr<4) AS night_orders, round(100.0*avg((hr<4)::INT),1) AS night_share_pct
FROM fact WHERE post_launch AND status='DELIVERED';
-- name: S02 What is night margin by city?
SELECT city, count(*) orders, round(avg(cm),1) margin_per_order, round(sum(cm)) total_margin
FROM fact WHERE hr<4 AND status='DELIVERED' GROUP BY 1 ORDER BY 1;
-- name: S03 How many night stores made money over the 8 weeks?
SELECT count(*) stores, count(*) FILTER (WHERE m>0) profitable
FROM (SELECT store_id, sum(cm) m FROM fact WHERE hr<4 AND status='DELIVERED' GROUP BY 1);
-- name: S04 Which three night stores make the most and lose the most?
SELECT * FROM (SELECT store_id, city, round(sum(cm)) total_margin, round(count(*)/56.0,1) orders_per_night
  FROM fact WHERE hr<4 AND status='DELIVERED' GROUP BY 1,2)
QUALIFY row_number() OVER (ORDER BY total_margin DESC)<=3 OR row_number() OVER (ORDER BY total_margin)<=3
ORDER BY total_margin DESC;
-- name: S05 How does margin change hour by hour through the night?
SELECT hr, count(*) orders, round(avg(cm),1) margin_per_order FROM fact
WHERE hr<4 AND status='DELIVERED' GROUP BY 1 ORDER BY 1;
-- name: S06 Is the night basket smaller than the day basket?
SELECT CASE WHEN hr<4 THEN 'night' ELSE 'day' END period, round(avg(gmv),1) aov
FROM fact WHERE post_launch AND status='DELIVERED' GROUP BY 1 ORDER BY 1;
-- name: S07 How often are orders on time against their own promise?
SELECT CASE WHEN hr<4 THEN 'night' ELSE 'day' END period, max(promised_minutes) promise_min,
  round(avg(delivered_minutes),1) avg_minutes, round(100*avg((delivered_minutes<=promised_minutes)::INT),1) on_time_pct
FROM fact WHERE post_launch AND status='DELIVERED' GROUP BY 1 ORDER BY 1;
-- name: S08 Are night orders cancelled more often?
SELECT CASE WHEN hr<4 THEN 'night' ELSE 'day' END period, round(100*avg((status='CANCELLED')::INT),2) cancelled_pct
FROM fact WHERE post_launch GROUP BY 1 ORDER BY 1;
-- name: S09 Are night orders refunded more often?
SELECT CASE WHEN hr<4 THEN 'night' ELSE 'day' END period, round(100*avg((refund>0)::INT),2) orders_refunded_pct,
  round(100*sum(refund)/sum(gmv),2) refund_pct_of_gmv
FROM fact WHERE post_launch AND status='DELIVERED' GROUP BY 1 ORDER BY 1;
-- name: S10 How much discount do night orders carry, by promo code?
SELECT coalesce(promo_code,'none') promo, count(*) orders, round(avg(discount),1) avg_discount, round(avg(cm),1) margin_per_order
FROM fact WHERE hr<4 AND status='DELIVERED' GROUP BY 1 ORDER BY 1;
-- name: S11 How many night customers come back for a second night order?
SELECT count(*) night_customers, round(100*avg((n>=2)::INT),1) repeat_pct
FROM (SELECT customer_id, count(*) n FROM fact WHERE hr<4 AND status='DELIVERED' GROUP BY 1);
-- name: S12 How much fee revenue did the night waiver give up?
SELECT count(*) free_night_orders, count(*)*25 fee_not_charged_inr
FROM fact WHERE hr<4 AND status='DELIVERED' AND grp='free_delivery';
