import duckdb, pandas as pd, numpy as np
w=duckdb.sql("select week_start,city,count(*) n from 'data/orders_clean.parquet' where is_night and since_launch group by 1,2").df().pivot(index='week_start',columns='city',values='n')
tot=w.sum(axis=1); print(tot.to_string())
# backtest: forecast last 4 weeks from the first 4; flat mean vs linear trend
tr,te=tot.iloc[:4],tot.iloc[4:]
lin=np.polyval(np.polyfit(range(4),tr,1),range(4,8))
for k,f in [('flat',np.repeat(tr.mean(),4)),('trend',lin)]: print(k,'MAPE',np.mean(abs(f-te.values)/te.values)*100)
f=w.iloc[-4:].mean(); sd=tot.iloc[-4:].std()
weeks=pd.date_range(w.index.max()+pd.Timedelta(days=7),periods=4,freq='7D')
out=pd.DataFrame([f.round().to_dict() for _ in weeks],index=weeks.date); out['total']=out.sum(axis=1); out['low']=(out.total-1.96*sd).round(); out['high']=(out.total+1.96*sd).round()
print(out.to_string()); out.to_csv('data/forecast.csv',index_label='week')
