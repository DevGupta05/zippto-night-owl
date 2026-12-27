-- Q1
SELECT count(*) delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*avg(is_night::INT),2) night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT is_night, round(avg(gmv),2) aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT is_night, round(100*avg(on_time),2) on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q6
WITH v AS (SELECT is_night, count(*) n, sum(net_rev-rider-packaging) cm FROM orders WHERE since_launch GROUP BY 1)
SELECT is_night, round((cm - CASE WHEN is_night THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2) cm_per_order FROM v ORDER BY 1 DESC;
-- Q7
WITH v AS (SELECT city, count(*) n, sum(net_rev-rider-packaging) cm FROM orders WHERE since_launch AND is_night GROUP BY 1),
s AS (SELECT city, sum(cost) c FROM store_nights GROUP BY 1)
SELECT city, round((cm-c)/n,2) cm_per_night_order FROM v JOIN s USING(city) ORDER BY 2;
-- Q8
WITH c AS (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1)
SELECT round(100.0*avg((n>=2)::INT),2) repeat_pct, count(*) night_customers FROM c;
-- Q9
SELECT is_night, round(100*sum(refund)/sum(gmv),3) refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q10
SELECT (SELECT count(*) FROM raw)-(SELECT count(*) FROM dedup) duplicates_removed;
-- Q11
SELECT count(*) utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH a AS (SELECT experiment_group grp, count(*) users FROM read_csv('data/experiment_assignment.csv',header=true) GROUP BY 1),
n AS (SELECT grp, count(*) orders FROM orders WHERE since_launch AND is_night GROUP BY 1),
x AS (SELECT grp, orders*1.0/users per_user FROM a JOIN n USING(grp))
SELECT grp, round(per_user,4) night_orders_per_user,
 round(100*(per_user/(SELECT per_user FROM x WHERE grp='control')-1),2) lift_pct FROM x ORDER BY 1;
