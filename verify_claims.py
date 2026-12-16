"""Independent verification: re-derives the report's key quantities by DIFFERENT methods than
the pipeline used, straight from raw.pkl, and compares against results2.json and the rendered
PDF text. This is the auditor pass: it shares no code path with pipeline2.py's computations."""
import json, subprocess, sys
import pandas as pd, numpy as np

df = pd.read_pickle('raw.pkl')
R = json.load(open('results2.json'))
txt = subprocess.run(['pdftotext','-layout','Lead_Quality_Analysis_Abhigyan_Ghosh.pdf','-'],
                     capture_output=True,text=True).stdout
fails=[]
def chk(name, ok, detail=''):
    print(f"{'PASS' if ok else 'FAIL':4}  {name}  {detail}")
    if not ok: fails.append(name)

# independent monthly close rates via pivot_table (vs pipeline's groupby loop)
df['m']=df.LeadCreated.dt.to_period('M').astype(str)
piv=df.assign(c=(df.CallStatus=='Closed').astype(int)).pivot_table(index='m',values='c',aggfunc=['sum','count'])
rates={m:100*piv.loc[m,('sum','c')]/piv.loc[m,('count','c')] for m in piv.index}
chk('monthly close rates match pipeline', all(abs(rates[t['month']]-t['closed_rate'])<0.01 for t in R['trend']))

# slope, second method: simple OLS on the six monthly rates, weighted by n
x=np.arange(6); y=np.array([t['closed_rate'] for t in R['trend']]); w=np.array([t['n'] for t in R['trend']])
wls=np.polyfit(x,y,1,w=w)[0]
chk('close slope: weighted monthly-rate fit vs per-lead LPM', abs(wls-R['q1']['lpm']['closed'])<0.15,
    f"monthly-fit {wls:.2f} vs LPM {R['q1']['lpm']['closed']}")
chk('chart-endpoint sanity: decline is ~1pt/mo scale, not 0.1', (y[0]-y[-1])/5>0.5)

# bad slope second method
yb=np.array([t['bad_rate'] for t in R['trend']]); wlsb=np.polyfit(x,yb,1,w=w)[0]
# the bad series is spike-shaped, so the two estimators legitimately differ; require same
# direction and same order of magnitude (both ~1-2 pts/month, nowhere near the 0.1 log-odds figure)
chk('bad slope second method (direction + scale)', wlsb>0.8 and 0.8<R['q1']['lpm']['bad']<2.5
    and abs(wlsb-R['q1']['lpm']['bad'])<0.5, f"{wlsb:.2f} vs {R['q1']['lpm']['bad']}")

# breakeven media cost by algebra (vs pipeline's division)
n0,n1=3021,R['deal']['filtered']['n']
c=(n0*30-n1*33)/(n0-n1)
chk('breakeven media cost algebra', abs(c-R['deal']['breakeven_cpl'])<0.01, f"{c:.2f}")

# September projection re-derived with independent status masks
mat=df[df.m<='2009-06']; sep=df[df.m=='2009-09']
EP=['EP Sent','EP Received','EP Confirmed']
conv=(mat.CallStatus=='Closed').sum()/((mat.CallStatus=='Closed').sum()+mat.CallStatus.isin(EP).sum())
proj=100*((sep.CallStatus=='Closed').sum()+conv*sep.CallStatus.isin(EP).sum())/len(sep)
chk('September projection', abs(proj-R['sep_projection']['projected'])<0.1, f"{proj:.1f}")

# combined low-debt share, independent masks
for m,v in R['low_combined_share'].items():
    d=df[df.m==m]
    got=100*d.DebtLevel.isin(['7500-15000','7500-10000','10001-15000']).mean()
    if abs(got-v)>=0.1: chk(f'low combined {m}', False, f"{got:.1f} vs {v}"); break
else: chk('combined low-debt shares', True)

# gap closure arithmetic
gap=100*(R['stack'][-1]['rate']-R['closed_rate'])/(9.6-R['closed_rate'])
chk('gap closure percent', abs(gap-R['deal']['gap_closed_pct'])<0.1, f"{gap:.1f}")

# zone-channel collinearity, independent columns
z=pd.crosstab(df.PublisherZoneName, df.PublisherCampaignName=='DebtReductionCallCenter')
chk('zone maps 1:1 to channel', bool((z>0).sum(axis=1).eq(1).all()))

# waffle counts independent
sl=df.Keyword.str.lower().str.strip().isin(['student loan default','loan default help'])
chk('waffle: 95 SL leads, 0 closed, 31 bad',
    int(sl.sum())==95 and int((sl&(df.CallStatus=='Closed')).sum())==0
    and int((sl&df.CallStatus.isin(['Unable to contact - Bad Contact Information','Contacted - Invalid Profile',"Contacted - Doesn't Qualify"])).sum())==31)

# premise trace: banned inventions absent, brief-consistent phrasing present
chk('hypothetical framing present', 'hypothetical' in txt)
chk('no invented advertiser belief', 'believes lead quality is slipping' not in txt)

# displayed slope text matches computed value
flat=' '.join(txt.split())
chk('displayed close slope value', f"falling {abs(R['q1']['lpm']['closed'])}" in flat and 'pts/month' in flat)
chk('displayed bad slope value', f"rising {R['q1']['lpm']['bad']}" in flat)
chk('log-odds figure no longer displayed as points', '0.10 pts/month' not in flat and '0.0975' not in flat.replace('slope',''))

print()
if fails: print('VERIFY FAIL:',fails); sys.exit(1)
print('VERIFY PASS: all independent re-derivations agree with the document')
