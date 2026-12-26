-- unit economics by hour band (post-launch 8 weeks, like-for-like)
-- name: by_band
SELECT hour_band, count(*) orders, avg(gmv) gmv, avg(refund) refund, avg(discount) discount,
  avg(net_revenue) net_revenue, avg(rider_cost) rider, avg(packaging_cost) packaging,
  avg(store_cost) store, avg(cm) cm, sum(cm) total_cm
FROM fact WHERE post_launch AND status='DELIVERED' GROUP BY 1 ORDER BY 1;
-- name: by_band_city
SELECT city, hour_band, count(*) orders, avg(net_revenue) net_revenue, avg(cm) cm, sum(cm) total_cm
FROM fact WHERE post_launch AND status='DELIVERED' GROUP BY 1,2 ORDER BY 1,2;
-- name: night_by_group
SELECT grp, count(*) orders, avg(delivery_fee) fee, avg(net_revenue) net_revenue,
  avg(cm+store_cost) cm_before_store, avg(cm) cm, sum(cm) total_cm
FROM fact WHERE hr<4 AND status='DELIVERED' GROUP BY 1 ORDER BY 1;
-- name: night_by_week
SELECT week, count(*) orders, avg(cm) cm, sum(cm) total_cm FROM fact
WHERE hr<4 AND status='DELIVERED' GROUP BY 1 ORDER BY 1;
-- name: weekly_day_night
SELECT week, count(*) FILTER (WHERE hr>=4) day_orders, count(*) FILTER (WHERE hr<4) night_orders
FROM fact WHERE status='DELIVERED' GROUP BY 1 ORDER BY 1;
