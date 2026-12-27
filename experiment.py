import duckdb, pandas as pd, numpy as np
from scipy import stats
o=duckdb.sql("from 'data/orders_clean.parquet'").df()
e=pd.read_csv('data/experiment_assignment.csv'); cu=pd.read_csv('data/customers.csv')
o['cm']=o.net_rev-o.rider-o.packaging; o['cm_ref']=o.cm-o.refund
def per_user(d,pref):
    g=d.groupby('customer_id').agg(n=('order_id','size'),gmv=('gmv','sum'),cm=('cm','sum'),cm_ref=('cm_ref','sum'))
    return g.add_prefix(pref)
u=e.set_index('customer_id')
for p,m in [('night_',o.since_launch&o.is_night),('day_',o.since_launch&~o.is_night),('post_',o.since_launch),('pre_',~o.since_launch)]:
    u=u.join(per_user(o[m],p))
u=u.fillna(0); u['conv']=(u.night_n>0)*1.0
u=u.join(cu.set_index('customer_id'))
t=u[u.experiment_group=='free_delivery']; c=u[u.experiment_group=='control']
print('SRM p',stats.binomtest(len(t),len(u),.5).pvalue,len(t),len(c))
print('city p',stats.chi2_contingency(pd.crosstab(u.city,u.experiment_group))[1])
rows=[]
def add(name,a,b,d=None,se=None,p=None):
    if d is None:
        d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b)); p=2*stats.norm.sf(abs(d/se))
    rows.append((name,b,a) if False else (name,b.mean(),a.mean(),d,d-1.96*se,d+1.96*se,100*d/b.mean() if b.mean() else np.nan,p))
for k in ['pre_n','pre_gmv','pre_cm','conv','night_n','day_n','post_n','night_gmv','night_cm','day_cm','post_cm','post_cm_ref']: add(k,t[k],c[k])
# ratio metrics, delta method (user is the unit)
def ratio(d,num,den):
    r=d[num].sum()/d[den].sum(); v=(d[num]-r*d[den]).var()/len(d)/d[den].mean()**2; return r,v
for name,num in [('night_aov','night_gmv'),('night_cm_per_order','night_cm')]:
    (rt,vt),(rc,vc)=ratio(t,num,'night_n'),ratio(c,num,'night_n'); d=rt-rc; se=np.sqrt(vt+vc)
    rows.append((name,rc,rt,d,d-1.96*se,d+1.96*se,100*d/abs(rc),2*stats.norm.sf(abs(d/se))))
res=pd.DataFrame(rows,columns=['metric','control','free','diff','ci_low','ci_high','lift_pct','p'])
print(res.to_string(index=False)); res.to_csv('data/experiment_results.csv',index=False)
# weekly novelty
w=o[o.since_launch&o.is_night].groupby(['week_start','grp','customer_id']).size().rename('n').reset_index()
out=[]
for wk,d in w.groupby('week_start'):
    a=np.zeros(len(t)); b=np.zeros(len(c)); x=d[d.grp=='free_delivery'].n.values; y=d[d.grp=='control'].n.values; a[:len(x)]=x; b[:len(y)]=y
    df=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    out.append((str(wk)[:10],b.mean(),a.mean(),100*df/b.mean(),100*(df-1.96*se)/b.mean(),100*(df+1.96*se)/b.mean()))
wk=pd.DataFrame(out,columns=['week','control','free','lift_pct','lo','hi']); print(wk.to_string(index=False)); wk.to_csv('data/experiment_weekly.csv',index=False)
s=stats.linregress(range(len(wk)),wk.lift_pct); print('lift slope pts/week',s.slope,s.pvalue)
print('promo',o[o.since_launch&o.is_night].groupby(['grp']).promo_code.apply(lambda x:(x=='NIGHT15').mean()))
# do night users order more in the day? (before vs after, by ever-night)
u['night_user']=u.night_n>0
print(u.groupby(['night_user'])[['pre_n','day_n']].mean(), u.groupby('night_user').size())
