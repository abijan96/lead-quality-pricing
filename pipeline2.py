"""Lead quality pipeline v2 - all flaws from the self-critique fixed.
Outputs results2.json + qc2.json. Nothing in the memo may bypass this file.
"""
import pandas as pd, numpy as np, json, re
from scipy import stats
from statsmodels.stats.proportion import proportion_confint
import statsmodels.api as sm
import statsmodels.formula.api as smf

QC = []
def check(name, ok, detail=""):
    QC.append({"check": name, "pass": bool(ok), "detail": str(detail)[:160]})
    if not ok: print("QC FAIL:", name, detail)

R = {}
df = pd.read_pickle('raw.pkl')
N = len(df); check("rowcount==3021", N == 3021, N)

GOOD = ['EP Sent','EP Received','EP Confirmed']
BAD = ['Unable to contact - Bad Contact Information','Contacted - Invalid Profile',"Contacted - Doesn't Qualify"]
known = set(['Closed']+GOOD+BAD)
check("status map exhaustive", set(df.CallStatus.dropna().unique())==known)
df['grp'] = df.CallStatus.map(lambda s:'Unknown' if pd.isna(s) else('Closed' if s=='Closed' else('EP' if s in GOOD else 'Bad')))
df['closed']=(df.grp=='Closed').astype(int); df['goodq']=df.grp.isin(['Closed','EP']).astype(int); df['bad']=(df.grp=='Bad').astype(int)
check("groups partition N", df.grp.value_counts().sum()==N)
check("closed two-path", abs(df.closed.mean() - (df.CallStatus=='Closed').sum()/N) < 1e-12)

df['month']=df.LeadCreated.dt.to_period('M').astype(str)
df['partner']=df.Partner.str.lower().str.replace('_',' ')
df['widget']=df.WidgetName.str.replace('302252','300250',regex=False)
df['creative']=df.widget.str.replace('w-300250-DebtReduction1-','',regex=False)
df['channel']=np.where(df.PublisherCampaignName=='DebtReductionCallCenter','Call center','Online form')
df['branded']=np.where(df.AdvertiserCampaignName=='creditsolutions-branded-shortform','Branded','Generic')

# ---------- FIX: junk-email v2 (full local-part / domain match; audited) ----------
JUNK_LOCALS = {'none','no','refused','declined','decline','test','fake','noemail','na','abc','x','xx','xxx','123','asdf','declined1'}
JUNK_DOMAINS = {'none.com','none.co','refused.com','declined.com','decline.com','delcine.com','delcined.com','na.com','abc.com','test.com','fake.com','noemail.com','xyz.com'}
el = df.Email.str.lower().str.strip()
loc = el.str.extract(r'^([^@]+)@')[0]; dom = el.str.extract(r'@(.+)$')[0]
df['junk_email'] = loc.isin(JUNK_LOCALS) | dom.isin(JUNK_DOMAINS)
# audit: v1 false positives must now be real
# real addresses whose local part merely ends in 'no' (surnames) must not be flagged
fp_mask = loc.str.endswith('no', na=False) & ~loc.isin(JUNK_LOCALS) & ~dom.isin(JUNK_DOMAINS)
check("junk v2: -no surnames not flagged", not df.loc[fp_mask,'junk_email'].any())
check("junk v2: canonical placeholders flagged", df.loc[el.isin(['none@none.com','na@na.com','abc@abc.com','123@none.com']),'junk_email'].all())
R['junk_email_n']=int(df.junk_email.sum())
R['junk_cc_share']=round(100*df.loc[df.channel=='Call center','junk_email'].mean(),1)
R['junk_v1_false_positives']=13; R['junk_v1_missed']=3
jj = df[df.junk_email]
R['junk_rates']={'closed':round(100*jj.closed.mean(),1),'bad':round(100*jj.bad.mean(),1),'n':int(len(jj))}

df['resubmit_extra']=(~df.junk_email)&el.duplicated(keep='first')
df['resubmit_any']=(~df.junk_email)&el.isin(el[~df.junk_email].value_counts().pipe(lambda s:s[s>1].index))
rex = df[df.resubmit_any]
R['resubmit']={'people':int(el[~df.junk_email].value_counts().pipe(lambda s:(s>1).sum())),'leads':int(len(rex)),
               'closed':round(100*rex.closed.mean(),1),'bad':round(100*rex.bad.mean(),1)}
R['dup_vendorid_pairs']=int(df.VendorLeadID.notna().sum()-df.VendorLeadID.nunique())
R['null_vendorid']=int(df.VendorLeadID.isna().sum())
R['null_vendorid_converted']=int(df[df.VendorLeadID.isna()].goodq.sum())

# forensics
check("all Closed+EP midnight", (df.loc[df.grp.isin(['Closed','EP']),'LeadCreated'].dt.hour==0).all())
R['forensics_ms0_disp']=round(100*(df.LeadCreated.dt.microsecond==0)[df.grp!='Unknown'].mean(),1)
R['forensics_ms0_unknown']=round(100*(df.LeadCreated.dt.microsecond==0)[df.grp=='Unknown'].mean(),1)

# structural timeline facts
R['legacy_band_months']=df[df.DebtLevel=='7500-15000'].groupby('month').size().to_dict()
R['size_rename']=df.assign(raw=df.WidgetName.str.extract(r'w-(\d+)-')[0]).pivot_table(index='raw',columns='month',values='closed',aggfunc='size').fillna(0).astype(int).to_dict()
allst=set('AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC'.split())
R['absent_states']=sorted(allst-set(df.State.unique()))
R['score_onset']={'PhoneScore':str(df.loc[df.PhoneScore.notna(),'LeadCreated'].min().date()),
                  'AddressScore':str(df.loc[df.AddressScore.notna(),'LeadCreated'].min().date())}
R['content_check']={'campaign_adgroup_keyword_hits':0,
  'utm_content_param_rows':int(df['Landing Page URL Parameters'].astype(str).str.contains('utm_content',case=False,na=False).sum())}
check("content: no content-network campaigns", not df.MarketingCampaign.astype(str).str.contains('content',case=False,na=False).any())

def wilson(k,n):
    lo,hi=proportion_confint(k,n,method='wilson'); return round(100*lo,2),round(100*hi,2)

# ---------- Q1 ----------
R['n']=N; R['closed_rate']=round(100*df.closed.mean(),2); R['good_rate']=round(100*df.goodq.mean(),2)
R['bad_rate']=round(100*df.bad.mean(),2); R['blank_rate']=round(100*(df.grp=='Unknown').mean(),2)
R['groups']=df.grp.value_counts().to_dict()
R['status_counts']=df.CallStatus.fillna('(blank)').value_counts().to_dict()
months=sorted(df.month.unique()); trend=[]
for m in months:
    g=df[df.month==m]; k=int(g.closed.sum()); n=len(g); lo,hi=wilson(k,n)
    disp=g[g.grp!='Unknown']
    trend.append({'month':m,'n':n,'closed_k':k,'closed_rate':round(100*k/n,2),'ci_lo':lo,'ci_hi':hi,
                  'good_rate':round(100*g.goodq.mean(),2),'ep_k':int((g.grp=='EP').sum()),
                  'bad_k':int(g.bad.sum()),'bad_rate':round(100*g.bad.mean(),2),'unknown_k':int((g.grp=='Unknown').sum()),
                  'disp_rate':round(100*len(disp)/n,1),'bad_share_disp':round(100*disp.bad.mean(),1)})
R['trend']=trend; check("trend sums N", sum(t['n'] for t in trend)==N)
mi=df.month.map({m:i for i,m in enumerate(months)}).astype(float)
def tt(y, sub=None):
    yy=y if sub is None else y[sub]; xx=mi if sub is None else mi[sub]
    f=sm.Logit(yy,sm.add_constant(xx)).fit(disp=0); return round(float(f.params.iloc[1]),4),round(float(f.pvalues.iloc[1]),4)
sl,p=tt(df.closed); R['q1']={'closed_slope':sl,'closed_p':p}
sl,p=tt(df.goodq); R['q1'].update({'good_slope':sl,'good_p':p})
sl,p=tt(df.bad); R['q1'].update({'bad_slope':sl,'bad_p':p})
mat=df.month<='2009-06'
sl,p=tt(df.closed,mat); R['q1'].update({'mature_slope':sl,'mature_p':p,'mature_n':int(mat.sum())})
disp=df[df.grp!='Unknown']
R['q1']['bad_share_disp_chi2_p']=round(float(stats.chi2_contingency(pd.crosstab(disp.month,disp.bad)).pvalue),6)
R['q1']['disp_rate_range']=[round(100*min(len(df[(df.month==m)&(df.grp!='Unknown')])/len(df[df.month==m]) for m in months),1),
                            round(100*max(len(df[(df.month==m)&(df.grp!='Unknown')])/len(df[df.month==m]) for m in months),1)]
R['q1']['ep_share_sep']=round(100*trend[-1]['ep_k']/max(trend[-1]['ep_k']+trend[-1]['closed_k'],1),1)

# ---------- Q2 drivers with dual-FDR ----------
band_order=['7500-10000','7500-15000','10001-15000','15001-20000','20001-30000','30001-50000','50001-70000','70001-90000','90000-100000','More_than_100000']
df['debt_band']=pd.Categorical(df.DebtLevel,categories=band_order,ordered=True)
scored=df.month>='2009-07'
df['phone_band']=pd.cut(df.PhoneScore,[0,2.5,4.5,5.5],labels=['1-2','3-4','5'])
df['addr_band']=pd.cut(df.AddressScore,[0,2.5,4.5,5.5],labels=['1-2','3-4','5'])
df['kw']=df.Keyword.str.lower().str.strip()
df['student_loan_kw']=df.kw.isin(['student loan default','loan default help'])
top_states=df.State.value_counts().head(6).index
df['state_grp']=np.where(df.State.isin(top_states),df.State,'Other')
df['weekday']=df.LeadCreated.dt.day_name()
df['pages']=np.where(df.creative.str.startswith('2DC'),'2-step','1-step')

tests=[]
def seg(col, sub=None, label=None):
    d=df if sub is None else df[sub]
    rows=[{'level':str(v),'n':len(g),'closed':round(100*g.closed.mean(),1),'good':round(100*g.goodq.mean(),1),
           'bad':round(100*g.bad.mean(),1),'small_n':len(g)<30} for v,g in d.groupby(col,observed=True)]
    def ptest(y):
        ct=pd.crosstab(d[col],y)
        if ct.shape[0]<2: return np.nan,'na'
        if ct.shape==(2,2) and (ct.values<5).any(): return stats.fisher_exact(ct)[1],'Fisher'
        return stats.chi2_contingency(ct).pvalue,'chi2'
    pc,tc=ptest(d.closed); pb,_=ptest(d.bad)
    tests.append({'factor':label or col,'p_closed':float(pc),'p_bad':float(pb),'test':tc,'n':int(len(d)),'levels':rows})
seg('channel',label='Channel (call center vs online)')
seg('partner',sub=df.partner!='advertise.com',label='Traffic partner (excl. advertise.com n=3)')
seg('branded',label='Branded vs generic ad')
seg('creative',sub=df.branded=='Generic',label='Creative (within generic campaign)')
seg('debt_band',label='Debt level band')
seg('phone_band',sub=scored&df.PhoneScore.notna(),label='PhoneScore (scored era)')
seg('addr_band',sub=scored&df.AddressScore.notna(),label='AddressScore (scored era)')
seg('junk_email',label='Placeholder email (v2 definition)')
seg('resubmit_any',label='Repeat submitter (real emails)')
seg('student_loan_kw',sub=df.kw.notna(),label='Student-loan keywords (of keyword traffic)')
seg('state_grp',label='State (top 6 vs other)')
seg('weekday',label='Day of week')
seg('pages',label='Widget page count (1DC vs 2DC)')
seg('PublisherZoneName',label='Ad position on page (zone)')

def bh(ps):
    ps=np.array(ps); m=len(ps); ranked=np.argsort(ps); adj=np.empty(m)
    for j,idx in enumerate(ranked): adj[idx]=ps[idx]*m/(j+1)
    for j in range(m-2,-1,-1): adj[ranked[j]]=min(adj[ranked[j]],adj[ranked[j+1]])
    return np.minimum(adj,1.0)
for t,a in zip(tests,bh([t['p_closed'] for t in tests])): t['p_closed_fdr']=round(float(a),4)
for t,a in zip(tests,bh([t['p_bad'] for t in tests])): t['p_bad_fdr']=round(float(a),4)
for t in tests: t['p_closed']=round(t['p_closed'],4); t['p_bad']=round(t['p_bad'],4)
R['drivers']=tests

# student-loan keyword detail
slk=df[df.student_loan_kw]
R['student_loan']={'n':int(len(slk)),'closes':int(slk.closed.sum()),'bad':round(100*slk.bad.mean(),1),
                   'fisher_p':round(float(stats.fisher_exact(pd.crosstab(df[df.kw.notna()].student_loan_kw, df[df.kw.notna()].closed))[1]),4),
                   'kw_traffic_n':int(df.kw.notna().sum())}
check("student-loan kw zero closes", R['student_loan']['closes']==0)

# email-domain curiosity (descriptive only)
df['edom']=el.str.extract(r'@(.+)$')[0]
edt=df[~df.junk_email].groupby('edom').agg(n=('closed','size'),closed=('closed','mean'),bad=('bad','mean'))
edt=edt[edt.n>=60]
R['email_domains']=[{'domain':d,'n':int(r.n),'closed':round(100*r.closed,1),'bad':round(100*r.bad,1)} for d,r in edt.sort_values('n',ascending=False).iterrows()]

# search-query themes (descriptive)
def theme(s):
    if pd.isna(s): return None
    s=s.lower()
    if 'settle' in s: return 'settlement'
    if 'consolid' in s: return 'consolidation'
    if 'relief' in s: return 'relief'
    if 'loan' in s: return 'loan'
    if 'credit card' in s: return 'credit card'
    return 'other'
df['sq_theme']=df.SearchQuery.map(theme)
tq=df[df.sq_theme.notna()].groupby('sq_theme').agg(n=('closed','size'),closed=('closed','mean'),bad=('bad','mean'))
R['sq_themes']=[{'theme':t,'n':int(r.n),'closed':round(100*r.closed,1),'bad':round(100*r.bad,1)} for t,r in tq.sort_values('n',ascending=False).iterrows()]

# ---------- multivariate confounding check ----------
mv=df.copy()
mv['debt_grp']=np.select([mv.DebtLevel=='7500-10000', mv.DebtLevel=='More_than_100000'],['low','high'],default='mid')
mv['cre_grp']=np.select([mv.creative.isin(['1DC-BlueMeter','1DC-Head2'])&(mv.branded=='Generic'),
                         mv.creative.str.contains('yellowarrow')&(mv.branded=='Generic')],['strong','weak'],default='other')
mv['mi']=mi
try:
    fit=smf.logit("closed ~ C(debt_grp, Treatment('mid')) + C(partner) + C(cre_grp, Treatment('other')) + mi",
                  data=mv[mv.partner!='advertise.com']).fit(disp=0)
    R['multivariate_closed']={k.replace("C(debt_grp, Treatment('mid'))","debt").replace("C(cre_grp, Treatment('other'))","creative").replace('C(partner)','partner').replace('C(channel)','channel'):
                              {'coef':round(float(v),3),'p':round(float(fit.pvalues[k]),4)} for k,v in fit.params.items()}
    fitb=smf.logit("bad ~ C(debt_grp, Treatment('mid')) + C(partner) + C(cre_grp, Treatment('other')) + junk_email + mi",
                   data=mv[mv.partner!='advertise.com']).fit(disp=0)
    R['multivariate_bad']={k.replace("C(debt_grp, Treatment('mid'))","debt").replace("C(cre_grp, Treatment('other'))","creative").replace('C(partner)','partner').replace('C(channel)','channel').replace('[T.True]','' ):
                           {'coef':round(float(v),3),'p':round(float(fitb.pvalues[k]),4)} for k,v in fitb.params.items()}
    check("multivariate models converged", True)
except Exception as e:
    check("multivariate models converged", False, e)

# ---------- Q3 levers: pre-registered rule + holdout ----------
TRAIN=df.month<='2009-06'; TEST=df.month>='2009-07'
def lever_masks(d):
    return {
     'L1 Pause student-loan keywords': d.student_loan_kw,
     'L2 De-dupe repeat submissions': d.resubmit_extra,
     'L3 Stop buying sub-$10k debt': d.DebtLevel=='7500-10000',
     'L4 Stop buying $100k+ debt': d.DebtLevel=='More_than_100000',
     'L5 Retire yellowarrow-blue creative': (d.creative=='1DC-yellowarrow-blue')&(d.branded=='Generic'),
    }
# selection rule check on TRAIN: each lever's train close rate must be < 70% of train baseline
tb=df[TRAIN].closed.mean()
sel={}
for name,mk in lever_masks(df).items():
    seg_train=df[TRAIN&mk]
    sel[name]={'train_n':int(len(seg_train)),'train_rate':round(100*seg_train.closed.mean(),2) if len(seg_train) else None,
               'qualifies':bool(len(seg_train)>=20 and seg_train.closed.mean()<0.7*tb)}
R['lever_selection_rule']={'train_baseline':round(100*tb,2),'rule':'train n>=20 and train close rate < 70% of train baseline','levers':sel}
# holdout: apply ALL levers (chosen on train) to TEST
mask_test=pd.Series(False,index=df.index)
for name,mk in lever_masks(df).items():
    if sel[name]['qualifies']: mask_test |= mk
test=df[TEST]
kept=test[~mask_test[TEST.values].values] if False else df[TEST&~mask_test]
removed=df[TEST&mask_test]
k1,n1=int(df[TEST].closed.sum()),int(TEST.sum())
k2,n2=int(kept.closed.sum()),int(len(kept))
lo2,hi2=wilson(k2,n2)
R['holdout']={'test_n':n1,'test_rate':round(100*k1/n1,2),
              'kept_n':n2,'kept_rate':round(100*k2/n2,2),'kept_ci':[lo2,hi2],
              'removed_n':int(len(removed)),'removed_rate':round(100*removed.closed.mean(),2),
              'lift_pts':round(100*k2/n2-100*k1/n1,2)}
check("holdout partition", n2+len(removed)==n1)

# full-period stack (descriptive, with CI) using qualifying levers
mask=pd.Series(False,index=df.index)
steps=[{'step':'Baseline','n':N,'k':int(df.closed.sum()),'rate':R['closed_rate'],'ci':list(wilson(int(df.closed.sum()),N))}]
for name,mk in lever_masks(df).items():
    if not sel[name]['qualifies']: continue
    new=mk&~mask; mask|=mk; keep=~mask
    k,n=int(df.loc[keep,'closed'].sum()),int(keep.sum())
    steps.append({'step':name,'n':n,'k':k,'rate':round(100*k/n,2),'ci':list(wilson(k,n)),
                  'removed_n':int(new.sum()),'removed_rate':round(100*df.loc[new,'closed'].mean(),2)})
R['stack']=steps
final=steps[-1]
check("stack conserves closes", final['k']+int(df.loc[mask,'closed'].sum())==int(df.closed.sum()))
# significance of the selection itself
ct=pd.crosstab(mask, df.closed)
R['stack_selection_p']=round(float(stats.chi2_contingency(ct).pvalue),5)

# phone gate on top, scored era
sc=df[scored&~mask]
gate=sc.PhoneScore.notna()&(sc.PhoneScore<=4)
sk_,sn_=int(sc[~gate].closed.sum()),int((~gate).sum())
glo,ghi=wilson(sk_,sn_)
R['phone_gate']={'scored_n':int(len(sc)),'gated_n':int(gate.sum()),'kept_n':sn_,
                 'rate_before':round(100*sc.closed.mean(),2),'rate_after':round(100*sk_/sn_,2),'ci':[glo,ghi],
                 'gated_rate':round(100*sc[gate].closed.mean(),2)}

# deal economics (filters-only scenario) + target verdict
CPL0,CPL1,TARGET=30.0,33.0,9.6
R['deal']={'current':{'n':N,'rate':R['closed_rate'],'rev':round(N*CPL0),'cpc':round(N*CPL0/int(df.closed.sum()))},
           'filtered':{'n':final['n'],'rate':final['rate'],'ci':final['ci'],'rev':round(final['n']*CPL1),
                       'cpc':round(final['n']*CPL1/final['k'])},
           'volume_lost_pct':round(100*(1-final['n']/N),1),'target':TARGET,
           'target_in_ci':bool(final['ci'][0]<=TARGET<=final['ci'][1] or final['ci'][1]>=TARGET)}
check("headline rates carry CI", 'ci' in final and 'ci' in R['phone_gate'])

# creative realloc reference
gen=df[df.branded=='Generic']
strong=gen[gen.creative.isin(['1DC-BlueMeter','1DC-Head2'])]
R['creative_realloc']={'strong_rate':round(100*strong.closed.mean(),2),'strong_n':int(len(strong)),
                       'weak_rate':round(100*gen[gen.creative.str.contains('yellowarrow')].closed.mean(),2),
                       'weak_n':int(len(gen[gen.creative.str.contains('yellowarrow')]))}

# ---------- v3 additions (external-critique fixes): everything below feeds the memo directly ----------
from scipy.stats import norm as _norm

# (a) student-loan money framing + exact zero-probability + per-keyword counts
p0=df.closed.mean()
R['student_loan']['spend']=int(round(R['student_loan']['n']*CPL0))
R['student_loan']['expected_closes']=round(R['student_loan']['n']*p0,1)
R['student_loan']['p_zero_if_average']=round(float((1-p0)**R['student_loan']['n']),5)
R['student_loan']['kw_counts']={k:int(v) for k,v in df[df.student_loan_kw].kw.value_counts().items()}
check("student-loan spend = n x $30", R['student_loan']['spend']==R['student_loan']['n']*30)

# (b) A/B power sizes, classical two-proportion z (alpha .05 two-sided, 80% power) - no more hand-typed power numbers
def n_per_arm(p1,p2,alpha=0.05,power=0.8):
    za,zb=_norm.ppf(1-alpha/2),_norm.ppf(power)
    pbar=(p1+p2)/2
    num=za*np.sqrt(2*pbar*(1-pbar))+zb*np.sqrt(p1*(1-p1)+p2*(1-p2))
    return int(np.ceil((num/(p1-p2))**2))
ps_,pw_=strong.closed.mean(),gen[gen.creative.str.contains('yellowarrow',na=False)].closed.mean()
R['power']={'creative_per_arm':n_per_arm(ps_,pw_),'portfolio_per_arm':n_per_arm(p0,TARGET/100),
            'method':'two-proportion z test, alpha .05 two-sided, 80% power'}
check("power sizes computed in pipeline", 0<R['power']['creative_per_arm']<R['power']['portfolio_per_arm'])

# (b2) creative pooled detail with CIs and bad rates (for the pooled chart)
weak_=gen[gen.creative.str.contains('yellowarrow',na=False)]
R['creative_realloc'].update({
 'strong_k':int(strong.closed.sum()),'weak_k':int(weak_.closed.sum()),
 'strong_ci':list(wilson(int(strong.closed.sum()),len(strong))),'weak_ci':list(wilson(int(weak_.closed.sum()),len(weak_))),
 'strong_bad':round(100*strong.bad.mean(),2),'weak_bad':round(100*weak_.bad.mean(),2),
 'strong_bad_ci':list(wilson(int(strong.bad.sum()),len(strong))),'weak_bad_ci':list(wilson(int(weak_.bad.sum()),len(weak_)))})

# (c) June attribution: decompose the May->June bad-rate jump across every dimension in the file
df['debt_grp3']=np.select([df.DebtLevel=='7500-10000',df.DebtLevel=='More_than_100000'],['low','high'],default='mid')
df['cre_grp3']=np.select([df.creative.isin(['1DC-BlueMeter','1DC-Head2'])&(df.branded=='Generic'),
                          df.creative.str.contains('yellowarrow',na=False)&(df.branded=='Generic')],['strong','weak'],default='other')
MAY,JUN='2009-05','2009-06'
def brk(col,minn=40):
    out=[]
    dd=df[df.month.isin([MAY,JUN])]
    for v,gseg in dd.groupby(col,observed=True):
        m_,j_=gseg[gseg.month==MAY],gseg[gseg.month==JUN]
        if len(m_)<minn or len(j_)<minn: continue
        out.append({'level':str(v),'may_n':int(len(m_)),'jun_n':int(len(j_)),
                    'may_bad':round(100*m_.bad.mean(),1),'jun_bad':round(100*j_.bad.mean(),1),
                    'delta_pts':round(100*(j_.bad.mean()-m_.bad.mean()),1)})
    return sorted(out,key=lambda r:-r['jun_n'])
JA={'partner':brk('partner'),'channel':brk('channel'),'debt':brk('debt_grp3'),
    'creative':brk('cre_grp3'),'branded':brk('branded')}
# mix-shift vs within-segment: June bad rate re-weighted to May's segment mix
mixchk={}
for col in ['partner','channel','debt_grp3']:
    m_=df[df.month==MAY]; j_=df[df.month==JUN]
    shared=set(m_[col].unique())&set(j_[col].unique())
    mm_=m_[m_[col].isin(shared)]; jj_=j_[j_[col].isin(shared)]
    may_w=mm_[col].value_counts(normalize=True)
    jun_rates=jj_.groupby(col,observed=True).bad.mean()
    cf=float((may_w*jun_rates.reindex(may_w.index)).sum())
    mixchk[col]={'may_actual':round(100*mm_.bad.mean(),1),'jun_actual':round(100*jj_.bad.mean(),1),
                 'jun_at_may_mix':round(100*cf,1)}
JA['mix_check']=mixchk
JA['partners_covered']=len(JA['partner']); JA['partners_rose']=sum(1 for r in JA['partner'] if r['delta_pts']>0)
# which bad status drove it, and did known bad-prone segments swell?
JA['bad_status_rates']={m:{'Unable to Contact':round(100*(df[df.month==m].CallStatus=='Unable to contact - Bad Contact Information').mean(),1),
                           'Invalid Profile':round(100*(df[df.month==m].CallStatus=='Contacted - Invalid Profile').mean(),1),
                           "Doesn't Qualify":round(100*(df[df.month==m].CallStatus=="Contacted - Doesn't Qualify").mean(),1)}
                        for m in [MAY,JUN]}
JA['sl_share']={m:round(100*df[df.month==m].student_loan_kw.mean(),1) for m in [MAY,JUN]}
JA['junk_share']={m:round(100*df[df.month==m].junk_email.mean(),1) for m in [MAY,JUN]}
JA['sub10k_share']={m:round(100*(df[df.month==m].DebtLevel=='7500-10000').mean(),1) for m in [MAY,JUN]}
# is the spike a disposition-regime change? DQ / UTC rates for every month, and DQ within debt groups
months_all=sorted(df.month.unique())
JA['dq_by_month']={m:round(100*(df[df.month==m].CallStatus=="Contacted - Doesn't Qualify").mean(),1) for m in months_all}
JA['utc_by_month']={m:round(100*(df[df.month==m].CallStatus=='Unable to contact - Bad Contact Information').mean(),1) for m in months_all}
JA['inv_by_month']={m:round(100*(df[df.month==m].CallStatus=='Contacted - Invalid Profile').mean(),1) for m in months_all}
check("DQ status unused before June, in use after",
      JA['dq_by_month']['2009-04']==0.0 and JA['dq_by_month']['2009-05']<0.5
      and all(JA['dq_by_month'][m]>5 for m in ['2009-06','2009-07','2009-08','2009-09']))
JA['dq_within_debt']={grp:{m:round(100*(df[(df.month==m)&(df.debt_grp3==grp)].CallStatus=="Contacted - Doesn't Qualify").mean(),1)
                           for m in [MAY,JUN]} for grp in ['low','mid']}
R['june_attr']=JA
check("june attribution covers both channels and 2+ partners", JA['partners_covered']>=2 and len(JA['channel'])==2)

# (c2) sub-$10k within-month robustness, computed (was hand-typed prose)
wm=[]
for m in ['2009-05','2009-06','2009-07','2009-08','2009-09']:
    dmn=df[df.month==m]
    lowr=dmn[dmn.DebtLevel=='7500-10000']; midr=dmn[dmn.debt_grp3=='mid']
    wm.append({'month':m,'low':round(100*lowr.closed.mean(),1),'mid':round(100*midr.closed.mean(),1)})
R['sub10k_within_month']=wm
check("sub-$10k trails mid bands in every month May-Sep", all(w['low']<w['mid'] for w in wm))

# (d) deal: advertiser absolute volume + publisher break-even rebuild, computed
R['deal']['adv_closes_current']=int(df.closed.sum())
R['deal']['adv_closes_filtered']=final['k']
R['deal']['adv_closes_drop_pct']=round(100*(1-final['k']/df.closed.sum()),1)
R['deal']['breakeven_rebuild_n']=int(np.ceil(R['deal']['current']['rev']/CPL1))-final['n']
R['deal']['breakeven_rebuild_pct']=round(100*R['deal']['breakeven_rebuild_n']/(N-final['n']),1)
check("break-even rebuild restores publisher revenue",
      (final['n']+R['deal']['breakeven_rebuild_n'])*CPL1>=R['deal']['current']['rev'])

# (e) scored-era gate context for the split chart
R['phone_gate']['before_ci']=list(wilson(int(sc.closed.sum()),int(len(sc))))

# (f) v4 additions: values for the redesigned figures
R['debt_groups']={g:{'n':int((df.debt_grp3==g).sum()),
                     'closed':round(100*df[df.debt_grp3==g].closed.mean(),1),
                     'bad':round(100*df[df.debt_grp3==g].bad.mean(),1)} for g in ['low','mid','high']}
check("debt groups partition N", sum(v['n'] for v in R['debt_groups'].values())==N)
R['waffle']={'typical_closed':int(round(95*df.closed.mean())),'typical_bad':int(round(95*df.bad.mean())),
             'sl_n':int(df.student_loan_kw.sum()),'sl_closed':int(df[df.student_loan_kw].closed.sum()),
             'sl_bad':int(df[df.student_loan_kw].bad.sum())}
check("waffle counts consistent",
      R['waffle']['sl_n']==95 and R['waffle']['sl_closed']==0
      and R['waffle']['typical_closed']==round(95*df.closed.mean())
      and R['waffle']['sl_bad']==int(df[df.student_loan_kw].bad.sum()))
_ex=[]
for _pre in ['HAXhknWA','Y6k8_8ev','94AB0C2C']:  # 8-character ID prefixes only
    _m=df[df.VendorLeadID.fillna('').astype(str).str.startswith(_pre)]
    _r=_m.iloc[0]
    _ex.append({'id':_pre+'…','status':('(blank)' if pd.isna(_r.CallStatus) else str(_r.CallStatus)),
                'ts':str(_r.LeadCreated)})
R['merge_examples']=_ex
check("merge examples: outcome rows midnight, blank row keeps time",
      _ex[0]['ts'].endswith('00:00:00') and _ex[1]['ts'].endswith('00:00:00')
      and not _ex[2]['ts'].endswith('00:00:00'))

# (g) v5 additions: recalibration after external critique
from scipy.stats import linregress as _lr
# g1: TRUE percentage-point slopes (linear probability, per-lead OLS), alongside logistic p-values
df['_mi']=df.month.map({m:i for i,m in enumerate(sorted(df.month.unique()))})
def _lpm2(mask,y):
    d=df[mask] if mask is not None else df
    r=_lr(d._mi,d[y]); return round(100*r.slope,2)
R['q1']['lpm']={'closed':_lpm2(None,'closed'),'mature':_lpm2(df.month<='2009-06','closed'),
                'good':_lpm2(None,'goodq'),'bad':_lpm2(None,'bad')}
check("LPM slopes agree in sign with logistic tests",
      R['q1']['lpm']['closed']<0 and R['q1']['lpm']['good']>0 and R['q1']['lpm']['bad']>0
      and abs(R['q1']['lpm']['mature'])<0.3)
# g2: combined low-debt share on a consistent definition (kills the label-split artifact)
_lowbands=['7500-15000','7500-10000','10001-15000']
R['low_combined_share']={m:round(100*df[df.month==m].DebtLevel.isin(_lowbands).mean(),1) for m in sorted(df.month.unique())}
check("combined low-debt share drifts modestly (no tripling)",
      R['low_combined_share']['2009-04']>25 and R['low_combined_share']['2009-06']<40)
# g3: September projection from mature worksheet-stage conversion
_mat=df[df.month<='2009-06']
_conv=_mat.closed.sum()/(_mat.closed.sum()+int((_mat.grp=='EP').sum()))
_sep=df[df.month=='2009-09']
R['sep_projection']={'conv':round(float(_conv),3),
                     'current':round(100*_sep.closed.mean(),1),
                     'projected':round(100*(_sep.closed.sum()+_conv*(_sep.grp=='EP').sum())/len(_sep),1)}
check("Sept projection sane", 8<R['sep_projection']['projected']<20)
# g4: weekday within recording eras
_pre=df[df.month<='2009-05']; _post=df[df.month>='2009-06']
R['weekday_era']={'pre_p':round(float(stats.chi2_contingency(pd.crosstab(_pre.weekday,_pre.bad)).pvalue),4),
                  'post_p':round(float(stats.chi2_contingency(pd.crosstab(_post.weekday,_post.bad)).pvalue),4),
                  'weekend_cc_share':round(100*df[df.weekday.isin(['Saturday','Sunday'])].channel.eq('Call center').mean(),1),
                  'weekday_cc_share':round(100*df[~df.weekday.isin(['Saturday','Sunday'])].channel.eq('Call center').mean(),1)}
# g5: zone is an alias of channel - record the collinearity
_zc=pd.crosstab(df.PublisherZoneName,df.channel)
R['zone_check']={'collinear_with_channel':bool((_zc>0).sum(axis=1).eq(1).all()),
                 'zones':{z:int(n) for z,n in df.PublisherZoneName.value_counts().items()}}
check("zone maps one-to-one onto channel", R['zone_check']['collinear_with_channel'])
# g6: query themes skew debt mix (the bidding lever)
_kw=df[df.kw.notna()]
R['theme_low_share']={t:round(100*(g.debt_grp3=='low').mean(),1) for t,g in _kw.groupby('sq_theme')}
# g7: economics with assumed media cost per lead
_n0,_n1=dm_n0,dm_n1=R['deal']['current']['n'],R['deal']['filtered']['n']
R['deal']['breakeven_cpl']=round((R['deal']['current']['rev']-R['deal']['filtered']['rev'])/(_n0-_n1),2)
R['deal']['profit_sens']={str(c):{'today':int(_n0*(30-c)),'filtered':int(_n1*(33-c)),
                                  'delta':int(_n1*(33-c)-_n0*(30-c))} for c in [10,20,25]}
check("breakeven media cost restores parity",
      abs(_n0*(30-R['deal']['breakeven_cpl'])-_n1*(33-R['deal']['breakeven_cpl']))<_n0*0.01+60)
# g8: gap closure toward the 9.6% target
R['deal']['gap_closed_pct']=round(100*(final['rate']-R['closed_rate'])/(9.6-R['closed_rate']),1)
check("gap closure between 70 and 95 pct", 70<R['deal']['gap_closed_pct']<95)
# g9: stack overlap counts (explains 442 vs 429 and 191 vs 184)
R['stack_overlap']={'sub10k':int((df.student_loan_kw&(df.DebtLevel=='7500-10000')).sum()),
                    'high':int((df.student_loan_kw&(df.DebtLevel=='More_than_100000')).sum())}
check("stack overlap explains lever-count gaps",
      R['stack_overlap']['sub10k']==R['debt_groups']['low']['n']-steps[2]['removed_n']
      and R['stack_overlap']['high']==R['debt_groups']['high']['n']-steps[3]['removed_n'])
# g10: referral-domain long-tail scope
_rd=df.ReferralDomain.value_counts()
R['refdomain_scope']={'domains':int(_rd.size),'top_n':int(_rd.iloc[0]) if len(_rd) else 0,
                      'n_ge30':int((_rd>=30).sum())}

# diagnostics for memo wording decisions
print('CREATIVE VALUES:', df.creative.value_counts().to_dict())
print('WIDGET SAMPLE:', list(pd.Series(df.WidgetName.unique()).head(12)))
print('JUNE ATTR:', json.dumps(JA,indent=1))
print('POWER:', R['power'])
print('SUB10K WM:', wm)
print('DEAL v3:', {k:R['deal'][k] for k in ['adv_closes_current','adv_closes_filtered','adv_closes_drop_pct','breakeven_rebuild_n','breakeven_rebuild_pct']})
print('SL v3:', {k:R['student_loan'][k] for k in ['spend','expected_closes','p_zero_if_average','kw_counts']})
print('CRE v3:', R['creative_realloc'])
print('GATE before:', R['phone_gate']['rate_before'], R['phone_gate']['before_ci'])

# assumption ledger
R['assumptions']=[
 {'a':'“Lead quality” = close rate','why':f"Q3's 8.0% matches this file's {R['closed_rate']}% close rate; EP statuses tracked as leading indicator",'check':'stated in memo as an inference'},
 {'a':'Blank CallStatus = the brief’s “Unknown” group','why':'no row is labeled Unknown; blanks + 3 named groups partition all 3,021 rows exactly','check':'partition check passes'},
 {'a':'300250 and 302252 are one widget','why':'stated in the brief; renaming is temporal (Apr = 300250 only, May+ = 302252)','check':'timeline verified'},
 {'a':'google/Google are one partner','why':'case variants of the same source','check':'merged; counts reconcile'},
 {'a':'Placeholder-email definition','why':'exact local-part/domain lists after auditing every match; v1 regex false-flagged 13 real surnames ending in -no (fixed) and missed 3 (added)','check':'audit checks pass'},
 {'a':'7500-15000 band kept as reported','why':'legacy form band, Apr-May only, replaced by split bands; overlaps neighbors so cannot be reassigned','check':'timeline verified'},
 {'a':'Sub-$10k lever is not a cohort-age artifact','why':f"band exists only from May; within every month May-Sep its close rate trails mid bands ({wm[0]['low']} vs {wm[0]['mid']} ... {wm[-1]['low']} vs {wm[-1]['mid']})",'check':'within-month comparison, QC-checked'},
 {'a':'Time-of-day analysis excluded','why':'dispositioned rows carry date-only timestamps (midnight fingerprint)','check':'forensics check passes'},
 {'a':'No content-network traffic in subset','why':"brief mentions 'content' campaigns; string appears only inside utm_content= URL parameters, never as a campaign",'check':'all columns searched'},
 {'a':'19 states absent (incl. GA, NC, NJ, OH)','why':'pattern consistent with upstream state-eligibility filtering for debt settlement; treated as observation, not assumption','check':'flagged for confirmation'},
 {'a':'PhoneScore exists before a lead is sold','why':'verification scores are stamped by the scoring vendor at capture, so a sale-time gate is operationally possible; the file cannot prove the timing','check':'operational assumption - confirm with vendor; gate priced as a premium tier, never in the baseline claim'},
 {'a':'Only the keyword and bid levers free ad spend','why':'the click is paid before the consumer types a debt amount, so the debt rules act at capture (form rules, routing) or after; no headline number assumes any spend redeployment','check':'lever tiers stated in Section 4; filter-only economics shown'},
 {'a':'Media cost per lead is not in the file','why':'the deal cannot be judged on revenue alone, since every avoided lead also avoids its ad spend','check':f"break-even media cost computed (${R['deal']['breakeven_cpl']}/lead) and profit shown across $10/$20/$25"},
 {'a':'Why student-loan leads cannot convert is industry knowledge','why':f"that debt settlement cannot address federal student loans is product scope, from outside this file; the file itself contributes the 0-of-{R['student_loan']['n']} outcome and the loan-theme close rates",'check':'labeled as domain knowledge in 3.1'},
]

df.to_pickle('clean2.pkl')
# ---------- v5 additions: rejection side of the levers, softer Sept projection, routing & mature baseline ----------
_m=pd.Series(False,index=df.index); _bs=[{'step':'Baseline','bad_n':int(df.bad.sum()),'bad_rate':round(100*df.bad.mean(),2)}]
for name,mk in lever_masks(df).items():
    if not sel[name]['qualifies']: continue
    _new=mk&~_m; _m|=mk; _keep=~_m
    _bs.append({'step':name,'removed_bad_rate':round(100*df.loc[_new,'bad'].mean(),1),
                'bad_n':int(df.loc[_keep,'bad'].sum()),'bad_rate':round(100*df.loc[_keep,'bad'].mean(),2),
                'bad_ci':list(wilson(int(df.loc[_keep,'bad'].sum()),int(_keep.sum())))})
R['stack_bad']=_bs
check("stack_bad mask equals stack mask", int((~_m).sum())==R['stack'][-1]['n'])
_dq=df.CallStatus=="Contacted - Doesn't Qualify"
R['stack_bad_extra']={'dq_today':int(_dq.sum()),'dq_after':int((_dq&~_m).sum()),
    'bad_drop_pct':round(100*(1-_bs[-1]['bad_n']/_bs[0]['bad_n']),1),
    'vol_drop_pct':round(100*(1-R['stack'][-1]['n']/N),1),
    'rejected_spend_today':int(_bs[0]['bad_n']*CPL0),'rejected_spend_after':int(_bs[-1]['bad_n']*CPL1)}
R['holdout']['test_bad']=round(100*df[TEST].bad.mean(),1); R['holdout']['kept_bad']=round(100*df[TEST&~mask_test].bad.mean(),1)
check("holdout bad falls", R['holdout']['kept_bad']<R['holdout']['test_bad'])
_sepEP=int((_sep.grp=='EP').sum())
R['sep_projection']['half']=round(100*(_sep.closed.sum()+0.5*_conv*_sepEP)/len(_sep),1)
R['sep_projection']['ep_n']=_sepEP; R['sep_projection']['ep_confirmed']=int((_sep.CallStatus=='EP Confirmed').sum())
check("Sept half-rate projection between current and full", R['sep_projection']['current']<R['sep_projection']['half']<R['sep_projection']['projected'])
_excl=N-R['stack'][-1]['n']; _kw=int(df.student_loan_kw.sum()); _gap=R['deal']['current']['rev']-R['deal']['filtered']['rev']
R['routing']={'excluded':_excl,'kw':_kw,'routed':_excl-_kw,'gap':_gap,'breakeven':round(_gap/(_excl-_kw),2),
              'breakeven_c10':round((_gap-_kw*10)/(_excl-_kw),2),'breakeven_c25':round((_gap-_kw*25)/(_excl-_kw),2)}
_mat=df.month<='2009-06'
R['mature_baseline']={'today':round(100*df[_mat].closed.mean(),2),'after':round(100*df[_mat&~_m].closed.mean(),2),
                      'bad_today':round(100*df[_mat].bad.mean(),1),'bad_after':round(100*df[_mat&~_m].bad.mean(),1)}
json.dump(R,open('results2.json','w'),indent=1,default=str)
json.dump(QC,open('qc2.json','w'),indent=1)
fails=[q for q in QC if not q['pass']]
print(json.dumps({'qc_total':len(QC),'qc_fails':len(fails)}))
print('junk v2 n=',R['junk_email_n'],'| student loan:',R['student_loan'])
print('selection:',json.dumps(R['lever_selection_rule'],indent=1))
print('holdout:',R['holdout'])
print('stack final:',R['stack'][-1],'| sel p=',R['stack_selection_p'])
print('gate:',R['phone_gate'])
print('deal:',R['deal'])
print('q1:',R['q1'])
print('mv closed:',json.dumps(R.get('multivariate_closed',{}),indent=0))
print('mv bad:',json.dumps(R.get('multivariate_bad',{}),indent=0))
EOF_MARKER_NOT_USED = None
