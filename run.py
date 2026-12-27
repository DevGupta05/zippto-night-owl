import duckdb, re
c=duckdb.connect()
c.execute(open('sql/01_clean.sql').read())
for block in re.split(r'(?=^-- Q\d+)',open('sql/02_questions.sql').read(),flags=re.M):
    if block.strip(): print(block.split()[1]); print(c.sql(block).df().to_string(index=False))
q=lambda s:print(c.sql(s).df().to_string(index=False))
q("select (select count(*) from raw) raw,(select count(*) from dedup) dedup,(select count(*) from real) no_test,(select count(*) from orders) delivered")
q("select status,count(*) n from real group by 1")
q("select count(*) FILTER(where city<>city_clean) city_fixed, count(*) FILTER(where is_test) test_raw, count(city_clean) mapped from raw")
q("select status,count(*) removed from (select * from raw except all select * from dedup) group by 1")
q("select count(*) test_removed from dedup where is_test")
q("select max(ts) last_order,(select count(*) from store_nights) store_nights,(select count(*) from store_nights s where not exists(select 1 from orders o where o.is_night and o.store_id=s.store_id and o.order_date=s.order_date)) empty from orders")
q("""with v as (select hour_band,city,count(*) n,avg(net_rev) rev,avg(rider) rider,avg(net_rev-rider-packaging) cm_var,avg(refund) ref
 from orders where since_launch group by 1,2), s as (select city,sum(cost) c from store_nights group by 1)
 select v.*, cm_var-case when hour_band like '1%' then c/n else 0 end cm from v join s using(city) order by 1,2""")
q("select hour_band,count(*) n,avg(net_rev) rev,avg(rider) rider,avg(net_rev-rider-7) var from orders where since_launch group by 1 order by 1")
q("""select is_night,avg(discount) disc,avg(delivery_fee) fee,avg(gmv) gmv,avg((promo_code='NIGHT15')::int) n15,avg(net_rev-rider-7-refund) after_full_refund from orders where since_launch group by 1""")
q("select since_launch, count(*) filter(where not is_night)/56.0 day_orders_per_day, count(*) filter(where is_night)/56.0 night_per_day from orders group by 1")
c.execute("COPY orders TO 'data/orders_clean.parquet'; COPY store_nights TO 'data/store_nights.parquet'")
print('Scenario used in memo: every user behaves like this group (42,000 users, 8 weeks)')
q("""with a as (select experiment_group grp,count(*) u from read_csv('data/experiment_assignment.csv',header=true) group by 1),
x as (select grp,city,count(*) n,sum(net_rev-rider-packaging) cm from orders where since_launch and is_night group by 1,2),
s as (select city,sum(cost) c from store_nights group by 1)
select grp,city,sum(n)*42000/any_value(u) orders, sum(cm)*42000/any_value(u)-any_value(c) contribution from x join a using(grp) join s using(city) group by grp,city order by 1,2""")
