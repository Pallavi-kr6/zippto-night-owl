-- Run from repo root (DuckDB). Every step is a table so row counts can be audited.
CREATE OR REPLACE TABLE s0_raw AS SELECT * FROM read_csv('data/raw/orders.csv', header=true,
  types={'created_at':'VARCHAR','promo_code':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS SELECT * FROM 'data/raw/stores.csv';
CREATE OR REPLACE TABLE customers AS SELECT * FROM 'data/raw/customers.csv';
CREATE OR REPLACE TABLE assignment AS SELECT * FROM 'data/raw/experiment_assignment.csv';
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM 'data/raw/cost_rider_by_hour.csv';

-- 1. exact duplicate rows
CREATE OR REPLACE TABLE s1_distinct AS SELECT DISTINCT * FROM s0_raw;

-- 2. timestamps to IST (legacy_pos is UTC, app is already IST) and city spellings
CREATE OR REPLACE TABLE s2_std AS
SELECT * EXCLUDE (city, created_at),
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
    + CASE WHEN source_system='legacy_pos' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS created_ist
FROM s1_distinct;

-- 3. same order_id resent (other system, or other city spelling): keep the app copy
CREATE OR REPLACE TABLE s3_dedup AS SELECT * FROM s2_std
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY (source_system='app') DESC) = 1;

-- 4. test orders
CREATE OR REPLACE TABLE s4_notest AS SELECT * FROM s3_dedup WHERE NOT is_test;

-- 5. refunds are negative '-R' rows stamped 6h later: net them into the ORIGINAL order
CREATE OR REPLACE TABLE refunds AS
SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refund FROM s4_notest
WHERE status='REFUNDED' GROUP BY 1;

CREATE OR REPLACE TABLE orders_clean AS
SELECT o.*, coalesce(r.refund,0) AS refund FROM s4_notest o
LEFT JOIN refunds r USING (order_id) WHERE o.status <> 'REFUNDED';
