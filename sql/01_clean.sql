-- 1. load, convert UTC (…Z) to IST, standardise city
CREATE OR REPLACE TABLE raw AS
SELECT *, CASE WHEN created_at LIKE '%Z'
   THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
   ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS ts,
 CASE WHEN lower(trim(city)) IN ('mumbai','bombay') THEN 'Mumbai'
      WHEN lower(trim(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
      WHEN lower(trim(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
      WHEN lower(trim(city)) IN ('hyderabad','hyd') THEN 'Hyderabad' END AS city_clean
FROM read_csv('data/orders.csv', header=true, types={'created_at':'VARCHAR','is_test':'BOOLEAN'});
-- 2. duplicates: same order_id + status (copies differ only in city spelling / clock)
CREATE OR REPLACE TABLE dedup AS SELECT * FROM raw
QUALIFY row_number() OVER (PARTITION BY order_id,status ORDER BY source_system, city)=1;
-- 3. test orders
CREATE OR REPLACE TABLE real AS SELECT * FROM dedup WHERE NOT is_test AND customer_id<>'C_TEST_QA';
-- 4. one row per delivered order; refunds (id suffix -R, stamped 6h later) inherit the order's time
CREATE OR REPLACE TABLE orders AS
WITH r AS (SELECT replace(order_id,'-R','') order_id, -sum(gmv) refund FROM real WHERE status='REFUNDED' GROUP BY 1),
h AS (SELECT * FROM read_csv('data/cost_rider_by_hour.csv', header=true))
SELECT o.order_id,o.customer_id,o.store_id,o.city_clean city,o.ts,
 CAST(o.ts AS DATE) order_date, CAST(date_trunc('week',o.ts) AS DATE) AS week_start, hour(o.ts) hr,
 hour(o.ts)<4 is_night, o.ts>=TIMESTAMP '2026-09-28' since_launch,
 CASE WHEN hour(o.ts)<4 THEN '1 Night 00-04' WHEN hour(o.ts)<6 THEN '2 Early 04-06'
      WHEN hour(o.ts)<17 THEN '3 Day 06-17' WHEN hour(o.ts)<22 THEN '4 Evening 17-22' ELSE '5 Late 22-24' END hour_band,
 coalesce(e.experiment_group,'unassigned') grp,
 o.gmv,o.discount,o.delivery_fee,coalesce(r.refund,0) refund, o.promo_code,
 (o.delivered_minutes<=o.promised_minutes)::INT on_time,
 0.22*(o.gmv-o.discount)+o.delivery_fee net_rev, h.rider_cost_per_order rider, 7.0 packaging
FROM real o JOIN h ON h.hour=hour(o.ts) LEFT JOIN r USING(order_id)
LEFT JOIN read_csv('data/experiment_assignment.csv',header=true) e USING(customer_id)
WHERE o.status='DELIVERED';
-- 5. every night-enabled store x every night since launch (includes empty store-nights)
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id,s.city,CAST(d.d AS DATE) order_date, 2300.0 cost
FROM read_csv('data/stores.csv',header=true) s,
 range(TIMESTAMP '2026-09-28', (SELECT max(order_date) FROM orders)+INTERVAL 1 DAY, INTERVAL 1 DAY) d(d)
WHERE s.night_enabled;
