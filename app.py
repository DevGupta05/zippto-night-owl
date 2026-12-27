import streamlit as st, duckdb, pandas as pd
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
@st.cache_data
def load():
    d=duckdb.sql("from 'data/orders_clean.parquet'").df()
    s=duckdb.sql("from 'data/store_nights.parquet'").df()
    n=d[d.is_night&d.since_launch].groupby(['store_id','order_date']).size().rename('k').reset_index()
    a=s.merge(n,how='left'); a['alloc']=a.cost/a.k   # no store-night is empty in this data
    d=d.merge(a[['store_id','order_date','alloc']],how='left')
    d['margin']=d.net_rev-d.rider-d.packaging-d.alloc.where(d.is_night,0).fillna(0)
    d['week']=d.week_start.dt.strftime('%Y-%m-%d')
    return d
d=load(); st.title("Zippto: do midnight orders pay?")
weeks=sorted(d.week.unique())
def pick(label,opts,default=None): return st.sidebar.multiselect(label,opts,default or opts)
f=d[d.city.isin(pick("City",sorted(d.city.unique())))&d.hour_band.isin(pick("Hour band",sorted(d.hour_band.unique())))
    &d.week.isin(pick("Week starting",weeks,[w for w in weeks if w>='2026-09-28']))&d.grp.isin(pick("Experiment group",sorted(d.grp.unique())))]
if f.empty: st.info("No orders match these filters."); st.stop()
def kpis(g):
    return pd.Series({'Orders':len(g),'GMV ₹':g.gmv.sum(),'AOV ₹':g.gmv.mean(),'Margin/order ₹':g.margin.mean(),
      'Repeat %':100*(g.customer_id.value_counts()>=2).mean(),'On-time %':100*g.on_time.mean()})
for col,(k,v) in zip(st.columns(6),kpis(f).items()): col.metric(k,f"{v:,.0f}" if k in('Orders','GMV ₹') else f"{v:,.2f}")
st.caption("GMV is before refunds. Margin follows the cost sheet (refunds not deducted); night orders carry their store-night cost, so filtering by group splits that cost by order. Repeat % = customers with 2+ orders within the current filter. Promised time is 15 min at night (mostly) and 10 min by day.")
m=st.selectbox("Weekly trend",list(kpis(f).index))
st.line_chart(pd.DataFrame({w:kpis(g) for w,g in f.groupby('week')}).T[m])
st.subheader("Drill down")
city=st.selectbox("City",["All cities"]+sorted(f.city.unique())); x=f; by='city'
if city!="All cities":
    x=f[f.city==city]; by='store_id'
    store=st.selectbox("Store",["All stores"]+sorted(x.store_id.unique()))
    if store!="All stores": x=x[x.store_id==store]; by='hr'
st.dataframe(pd.DataFrame({k:kpis(g) for k,g in x.groupby(by)}).T.round(2),width='stretch')
if by=='hr': st.dataframe(x[['order_id','ts','gmv','discount','delivery_fee','refund','margin','on_time','grp']].head(1000))
st.subheader("Experiment (all cities, since launch)")
st.dataframe(pd.read_csv('data/experiment_results.csv').round(4),hide_index=True)
st.line_chart(pd.read_csv('data/experiment_weekly.csv').set_index('week')[['lift_pct','lo','hi']])
