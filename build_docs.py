import duckdb, pandas as pd, re
from reportlab.lib.pagesizes import A4
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
for n,f in [('D','DejaVuSans'),('DB','DejaVuSans-Bold')]: pdfmetrics.registerFont(TTFont(n,f'/usr/share/fonts/truetype/dejavu/{f}.ttf'))
pdfmetrics.registerFontFamily('D',normal='D',bold='DB')
S=getSampleStyleSheet()
for s in S.byName.values(): s.fontName='DB' if s.name.startswith(('Head','Title')) else 'D'
B=S['BodyText']; B.fontSize=9; B.leading=12.5
P=lambda t,s=B:Paragraph(t,s); H=lambda t:Paragraph(t,S['Heading2'])
def T(rows,w=None):
    c=S['BodyText'].clone('c',fontSize=7.5,leading=9.5)
    return Table([[Paragraph(str(x),c) for x in r] for r in rows],colWidths=w,repeatRows=1,style=[('GRID',(0,0),(-1,-1),.4,'#999999'),('BACKGROUND',(0,0),(-1,0),'#e6e6e6'),('VALIGN',(0,0),(-1,-1),'TOP')])
def pdf(name,story): SimpleDocTemplate(name,pagesize=A4,leftMargin=40,rightMargin=40,topMargin=34,bottomMargin=34).build(story)
memo=[P('CFO memo: midnight delivery',S['Title']),P('Data: 3 Aug to 22 Nov 2026; night launched 28 Sep (8 weeks).'),
H('Decision'),P('<b>Do not run nights as they are.</b> (1) Restore the ₹25 night delivery fee for everyone now. (2) Keep nights in Bengaluru and Mumbai. (3) Close night delivery in Gurugram and Hyderabad. On the last 8 weeks’ volumes at the control group’s behaviour, this turns a ₹6.32 lakh loss into about ₹0.64 lakh contribution. That is a thin profit and an estimate, so review after 4 weeks.'),
H('Evidence'),
P('<b>1. Nights lose money after store cost.</b> A night order earns ₹48.71 after rider and packaging but carries ₹70.23 of store cost: <b>−₹21.52 per order</b>, against +₹97.17 by day. Break-even at the current margin is 47 orders per store-night; the actual average is 33.'),
P('<b>2. Free delivery buys orders that lose us margin.</b> It raised night orders per user 14.9% (95% CI about 10% to 19%) but cut night margin per user by ₹12.48 (₹10.80 to ₹14.16) and total margin per user by ₹7.47 (₹1.16 to ₹13.77), over 8 weeks.'),
P('<b>3. The habit case is weak.</b> The lift fell from 36.6% in week 1 to about 0% in week 8. Free-delivery users did not order measurably more by day (+0.9%, p = 0.28), and weekly night orders drifted down from 3,946 to 3,538.'),
H('City view (8 weeks, everyone paying the fee, estimated)'),
T([['City','Contribution ₹','Per night order ₹'],['Bengaluru','+72,585','+7.64'],['Mumbai','−9,080','−1.11 (near break-even)'],['Gurugram','−2,22,490','−46.43'],['Hyderabad','−2,09,280','−43.29']],[120,120,160]),
H('Risks and what would change the decision'),
P('• Closing nights may lose some daytime loyalty. The experiment varied the fee, not night availability, so it cannot measure this. Watch day orders of past night users in closed cities against their earlier trend.'),
P('• Mumbai is slightly negative. Keep it only if it reaches break-even within 4 weeks; fewer night stores is the first lever.'),
P('• An alternative for Gurugram and Hyderabad is 2 night stores each instead of 4. It breaks even only if about 86% of orders are retained, and longer trips could raise rider cost. Treat it as a test.'),
P('• Margin follows the cost sheet and does not deduct refunds. Deducting them in full moves night to about −₹34 per order and day to about +₹87.'),
P('• 8 weeks of data includes launch effects and no full seasonal cycle.')]
import copy; pdf('CFO_memo.pdf',copy.deepcopy(memo))
c=duckdb.connect(); c.execute(open('sql/01_clean.sql').read())
ans=['316,981 delivered orders','Bengaluru ₹3,21,23,771.74 &gt; Mumbai ₹2,91,64,027.49 &gt; Gurugram ₹1,70,17,372.66 &gt; Hyderabad ₹1,68,15,852.52','16.89%','Night ₹475.08; day ₹575.30','Night 80.31%; day 66.58%','Night −₹21.52; day ₹97.17','Hyderabad (−₹52.14)','85.72% (of 8,968 night customers)','Night 2.719%; day 1.810%','3,702','102,224','Free 0.7467; control 0.6501; lift +14.85%']
qs=[b for b in re.split(r'(?=^-- Q\d+)',open('sql/02_questions.sql').read(),flags=re.M) if b.strip()]
rows=[['Q','Answer','Query (runs after sql/01_clean.sql)']]+[[i+1,a,q.split('\n',1)[1].strip().replace('<','&lt;').replace('>','&gt;').replace('\n','<br/>')] for i,(a,q) in enumerate(zip(ans,qs))]
eco=c.sql("""with v as (select hour_band b,city,count(*) n,avg(net_rev) r,avg(rider) rd,sum(net_rev-rider-packaging) m from orders where since_launch group by 1,2),s as (select city,sum(cost) c from store_nights group by 1)
select b,city,n,round(r,2),rd,round(case when b like '1%' then c/n else 0 end,2),round((m-case when b like '1%' then c else 0 end)/n,2) from v join s using(city) order by 1,2""").fetchall()
ex=pd.read_csv('data/experiment_results.csv'); fc=pd.read_csv('data/forecast.csv')
pdf('report.pdf',memo+[PageBreak(),P('Zippto Night Owl: analysis report',S['Title']),
P('<b>Answer:</b> night orders are margin-positive before store cost (+₹48.71) and negative after it (−₹21.52). Free delivery adds night orders, loses margin, and its lift fades. The one-page CFO memo is page 1.'),
H('1. Data quality'),T([['Issue','Rows affected','Fix','Rows before → after'],
['Duplicate rows (same order_id and status; copies differ only in city spelling or clock)','3,702 (3,477 delivered, 123 refunded, 102 cancelled)','Keep one','340,249 → 336,547'],
['Test orders (customer C_TEST_QA, ₹1)','917 raw; 900 left after dedup','Remove','336,547 → 335,647'],
['City spellings (13 variants)','102,359 raw rows renamed','Map to 4 cities','13 → 4 values'],
['UTC (legacy_pos, …Z) mixed with IST','102,224; night/day label changes on 17,710, date on 10,423','Add 5 h 30 m','Rows unchanged'],
['Refunds as negative rows (id ends -R, stamped 6 h after the order)','10,005 after cleaning; 4,303 would fall in the other night/day band','Net against parent order, using the parent’s time','Not counted as orders'],
['Cancelled orders','8,661','Exclude','335,647 − 10,005 refunds − 8,661 → 316,981']],[165,120,100,130]),
H('2. Unit economics since launch'),P('Margin = 22% × (GMV − discount) + delivery fee − rider − ₹7 packaging − night store cost. Store cost is ₹2,300 × 16 stores × 56 nights = ₹20.61 lakh. All 896 store-nights had at least one order. Refunds are not deducted (cost sheet definition).'),
T([['Hour band','City','Orders','Net rev ₹','Rider ₹','Store ₹','Margin/order ₹']]+[list(r) for r in eco]),
H('3. The 12 questions'),T(rows,[20,120,375]),
P('On-time rates are not like for like: night orders are mostly promised 15 minutes (average delivery about 12.5) and day orders 10 (about 9.1).'),
H('4. Experiment readout (per assigned user, 8 weeks, intention to treat)'),
P('Randomisation: 21,098 free and 20,902 control (50/50 test p = 0.34), city mix p = 0.49, pre-launch orders, GMV and margin balanced (p ≥ 0.48). Method: difference in means with normal 95% CI; ratios per night order by the delta method. Metrics are not adjusted for multiple testing. Margins here exclude fixed store cost.'),
T([['Metric','Control','Free','Difference','95% CI','p']]+[[r.metric,f'{r.control:.3f}',f'{r.free:.3f}',f'{r["diff"]:.3f}',f'{r.ci_low:.3f} to {r.ci_high:.3f}',f'{r.p:.2g}'] for _,r in ex.iterrows()]),
P('Conversion (any night order) barely moved: +0.35 points (p = 0.38). The extra volume is frequency. Night AOV did not change.'),
P('<b>Novelty:</b> weekly lift was 36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5, 0.0% (linear slope −4.3 points a week, p = 0.002). The 8-week average overstates the lasting effect.'),
P('<b>Could it be wrong?</b> Both groups share stores and riders, so one group may affect the other. The last week’s interval (about −7% to +7%) does not rule out a small lasting lift. Holidays or other events could change the response.'),
H('5. Bonus'),P('<b>Do night users order more by day?</b> No visible difference: 3.44 day orders per user since launch for both night users and others (3.45 and 3.40 before launch). This is descriptive; night users are self-selected.'),
P('<b>4-week night demand forecast</b> from the data’s end, using the mean of the last 4 weeks. On a holdout of weeks 5–8 its error (MAPE) was 5.5%, against 7.2% for a linear trend. The range reflects recent weekly variation only and is too narrow for holidays or policy changes; restoring the fee or closing cities would change it.'),
T([list(fc.columns)]+fc.astype(str).values.tolist()),
H('6. AI judgment'),P('AI (Claude) profiled the data, wrote the SQL, Python, dashboard and these documents. Checks: Q1, Q3, night and day margin, and Q12 were recomputed separately in pandas from the raw file and matched; cleaning row counts reconcile; randomisation was tested before reading effects.'),
P('<b>Where it was wrong:</b> its first profiling pass linked refunds to orders on raw order_id and matched none of 10,128 refund rows, because refund ids end in -R. The same pass showed “night orders” before launch and at day-only stores; these were refund rows stamped 6 hours after day orders. Fix: strip the suffix and give each refund its parent’s time. It also wrote two SQL statements that failed to run (a reserved word, and mixed aggregates).'),
P('<b>Judgment calls to confirm:</b> the Q6 refund treatment; refunds on Q2 follow the parent order’s date; the city recommendation assumes control-group behaviour would carry over to all users.')])
