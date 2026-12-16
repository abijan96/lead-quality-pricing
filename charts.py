"""Charts for the memo. Palette + mark specs per dataviz method (print/static)."""
import json, numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

R = json.load(open('results.json'))
df = pd.read_pickle('clean.pkl')

SURF='#fcfcfb'; INK='#0b0b0b'; INK2='#52514e'; MUTE='#b9b8b3'
BLUE='#2a78d6'; ORANGE='#eb6834'; AQUA='#1baf7a'; YELLOW='#eda100'; GRAYF='#dddcd8'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.edgecolor':INK2,
 'axes.labelcolor':INK2,'text.color':INK,'xtick.color':INK2,'ytick.color':INK2,
 'axes.facecolor':SURF,'figure.facecolor':SURF,'axes.spines.top':False,'axes.spines.right':False,
 'axes.grid':True,'grid.color':'#e8e7e3','grid.linewidth':0.6,'axes.axisbelow':True,
 'xtick.direction':'out','ytick.direction':'out'})

def style(ax, xgrid=False):
    ax.grid(axis='y' if not xgrid else 'x')
    ax.grid(axis='x' if not xgrid else 'y', visible=False)
    ax.set_facecolor(SURF)

def save(fig, name):
    fig.savefig(name, dpi=170, bbox_inches='tight', facecolor=SURF)
    plt.close(fig)
    print('wrote', name)

T = pd.DataFrame(R['trend']); T['m'] = ['Apr','May','Jun','Jul','Aug','Sep']

# C1 monthly closed rate + Wilson CI
fig, ax = plt.subplots(figsize=(6.6,3.0))
x = np.arange(len(T))
ax.fill_between(x, T.ci_lo, T.ci_hi, color=BLUE, alpha=0.14, linewidth=0)
ax.plot(x, T.closed_rate, color=BLUE, lw=2, marker='o', ms=5, mfc=BLUE, mec=SURF, mew=1.5)
ax.axhline(R['closed_rate'], color=INK2, lw=1, ls=(0,(4,3)))
ax.text(len(T)-0.45, R['closed_rate']+0.25, f"overall {R['closed_rate']}%", color=INK2, fontsize=8, ha='right')
for i,r in T.iterrows():
    ax.annotate(f"{r.closed_rate:.1f}", (i, r.closed_rate), textcoords='offset points',
                xytext=(0,7 if r.closed_rate<10 else 8), ha='center', fontsize=8, color=INK)
ax.set_xticks(x, T.m); ax.set_ylim(0,15)
ax.set_ylabel('Closed rate, %'); style(ax)
ax.set_title('Monthly close rate with 95% Wilson intervals', loc='left', fontsize=10, color=INK, pad=8)
save(fig,'c1_trend.png')

# C2 composition stacked 100%
fig, ax = plt.subplots(figsize=(6.6,3.1))
comp = pd.DataFrame({'Closed':T.closed_k,'EP (in pipeline)':T.ep_k,'Bad':T.bad_k,'Unknown':T.unknown_k})
share = comp.div(T.n.values, axis=0)*100
bottoms = np.zeros(len(T))
for col, colr in [('Closed',BLUE),('EP (in pipeline)',AQUA),('Bad',ORANGE),('Unknown',GRAYF)]:
    ax.bar(x, share[col], bottom=bottoms, color=colr, width=0.62, edgecolor=SURF, linewidth=2, label=col)
    bottoms += share[col].values
for i in range(len(T)):
    ax.text(i, share.iloc[i,0]/2, f"{share.iloc[i,0]:.0f}", ha='center', va='center', fontsize=7.5, color='white')
    ep_y = share.iloc[i,0] + share.iloc[i,1]/2
    if share.iloc[i,1] > 3.5:
        ax.text(i, ep_y, f"{share.iloc[i,1]:.0f}", ha='center', va='center', fontsize=7.5, color='white')
ax.annotate('Sep: pipeline (EP) swells to 12.5%\nof leads - too young to close',
            xy=(5, 18), xytext=(3.15, 32), fontsize=8, color=INK,
            arrowprops=dict(arrowstyle='-', color=INK2, lw=0.8))
ax.set_xticks(x, T.m); ax.set_ylim(0,100); ax.set_ylabel('Share of leads, %')
ax.legend(ncol=4, frameon=False, fontsize=8, loc='upper center', bbox_to_anchor=(0.5,1.16))
style(ax)
ax.set_title('Outcome mix by month - recent cohorts are right-censored', loc='left', fontsize=10, color=INK, pad=26)
save(fig,'c2_composition.png')

# C3 midnight fingerprint
fig, ax = plt.subplots(figsize=(6.6,2.6))
g = df.assign(mid=(df.LeadCreated.dt.hour==0)).groupby('grp').mid.mean()*100
order=['Closed','EP','Bad','Unknown']; vals=[g[o] for o in order]
cols=[BLUE,AQUA,ORANGE,GRAYF]
bars=ax.barh(range(len(order))[::-1], vals, color=cols, height=0.55, edgecolor=SURF)
for i,(o,v) in enumerate(zip(order,vals)):
    ax.text(min(v+1.5,97), len(order)-1-i, f"{v:.0f}%", va='center', fontsize=9,
            color=INK, ha='left' if v<85 else 'right')
ax.set_yticks(range(len(order))[::-1], order); ax.set_xlim(0,104)
ax.set_xlabel('Leads timestamped exactly 12:00 AM, %')
style(ax, xgrid=True)
ax.set_title('The midnight fingerprint - dispositioned rows carry date-only timestamps', loc='left', fontsize=10, color=INK, pad=8)
save(fig,'c3_midnight.png')

# C4 debt U-curve
dl = [l for t in R['drivers'] if t['factor']=='Debt level band' for l in t['levels']]
order=['7500-10000','7500-15000','10001-15000','15001-20000','20001-30000','30001-50000','50001-70000','70001-90000','90000-100000','More_than_100000']
labels=['7.5-10k','7.5-15k*','10-15k','15-20k','20-30k','30-50k','50-70k','70-90k','90-100k','100k+']
dmap={l['level']:l for l in dl}
vals=[dmap[o]['closed'] for o in order]; ns=[dmap[o]['n'] for o in order]
cols=[ORANGE if o in ('7500-10000','More_than_100000') else BLUE for o in order]
fig, ax = plt.subplots(figsize=(6.6,3.0))
b=ax.bar(range(len(order)), vals, color=cols, width=0.62, edgecolor=SURF)
for i,(v,n) in enumerate(zip(vals,ns)):
    ax.text(i, v+0.25, f"{v:.1f}", ha='center', fontsize=8, color=INK)
ax.axhline(R['closed_rate'], color=INK2, lw=1, ls=(0,(4,3)))
ax.text(9.45, R['closed_rate']+0.2, 'overall', color=INK2, fontsize=7.5, ha='right')
ax.set_xticks(range(len(order)), [f"{l}\nn={n}" for l,n in zip(labels,ns)], fontsize=7)
ax.set_ylim(0,16); ax.set_ylabel('Closed rate, %')
ax.set_title('Close rate by self-reported debt - poor at both extremes', loc='left', fontsize=10, color=INK, pad=8)
ax.text(0.0,-0.23,'*legacy band overlapping three others - kept as reported', transform=ax.transAxes, fontsize=7, color=INK2)
style(ax)
save(fig,'c4_debt.png')

# C5 creative within generic: closed vs bad grouped horizontal, sorted by closed
cl=[l for t in R['drivers'] if 'Creative' in t['factor'] for l in t['levels']]
cl=sorted(cl,key=lambda l:l['closed'])
names=[l['level'].replace('1DC-','').replace('1DC','base 1DC').replace('2DC-','2-page ') for l in cl]
y=np.arange(len(cl)); h=0.36
fig, ax = plt.subplots(figsize=(6.6,3.6))
ax.barh(y+h/2, [l['closed'] for l in cl], height=h, color=BLUE, label='Closed %', edgecolor=SURF)
ax.barh(y-h/2, [l['bad'] for l in cl], height=h, color=ORANGE, label='Bad %', edgecolor=SURF)
for i,l in enumerate(cl):
    ax.text(l['closed']+0.3, i+h/2, f"{l['closed']:.1f}", va='center', fontsize=7.5, color=INK)
    ax.text(l['bad']+0.3, i-h/2, f"{l['bad']:.1f}", va='center', fontsize=7.5, color=INK2)
    ax.text(-0.4, i, f"n={l['n']}", va='center', ha='right', fontsize=6.6, color=INK2, transform=ax.get_yaxis_transform(), clip_on=False)
ax.set_yticks(y, names, fontsize=8)
ax.legend(frameon=False, fontsize=8, loc='lower right')
ax.set_xlabel('Rate, %'); ax.set_xlim(0,25)
style(ax, xgrid=True)
ax.set_title('Creative variants (generic campaign only) - suggestive, small n', loc='left', fontsize=10, color=INK, pad=8)
save(fig,'c5_creative.png')

# C6 phone score
pl=[l for t in R['drivers'] if 'PhoneScore' in t['factor'] for l in t['levels']]
pm={l['level']:l for l in pl}; bands=['1-2','3-4','5']
x=np.arange(3); w=0.34
fig, ax = plt.subplots(figsize=(4.6,2.8))
ax.bar(x-w/2,[pm[b]['closed'] for b in bands],width=w,color=BLUE,label='Closed %',edgecolor=SURF)
ax.bar(x+w/2,[pm[b]['bad'] for b in bands],width=w,color=ORANGE,label='Bad %',edgecolor=SURF)
for i,b in enumerate(bands):
    ax.text(i-w/2, pm[b]['closed']+0.4, f"{pm[b]['closed']:.1f}", ha='center', fontsize=8, color=INK)
    ax.text(i+w/2, pm[b]['bad']+0.4, f"{pm[b]['bad']:.1f}", ha='center', fontsize=8, color=INK2)
ax.set_xticks(x, [f"Score {b}\nn={pm[b]['n']}" for b in bands], fontsize=8)
ax.set_ylim(0,24); ax.set_ylabel('Rate, %')
ax.legend(frameon=False, fontsize=8)
style(ax)
ax.set_title('Phone verification score (Jul-Sep)', loc='left', fontsize=10, color=INK, pad=8)
save(fig,'c6_phone.png')

# C8 lever staircase
steps=R['lever_stack']
lbl=['Baseline','+ De-dupe\nresubmits','+ Drop\n$7.5-10k','+ Drop\n$100k+','+ Retire\nweak creative']
rates=[s['rate'] for s in steps]
fig, ax = plt.subplots(figsize=(6.6,3.1))
cols=[MUTE]+[BLUE]*4
b=ax.bar(range(len(steps)), rates, color=cols, width=0.58, edgecolor=SURF)
ax.axhline(9.6, color=ORANGE, lw=1.4, ls=(0,(5,3)))
ax.text(-0.42, 9.85, 'deal target 9.6%', color=ORANGE, fontsize=8.5, ha='left')
for i,s in enumerate(steps):
    if s['rate'] > 8.9:
        ax.text(i, s['rate']-0.32, f"{s['rate']:.2f}%", ha='center', va='top', fontsize=8.5, color='white', fontweight='bold')
    else:
        ax.text(i, s['rate']+0.28, f"{s['rate']:.2f}%", ha='center', fontsize=8.5, color=INK)
    ax.text(i, 0.4, f"n={s['n']:,}", ha='center', fontsize=7, color='white')
ax.annotate(f"+ PhoneScore gate\n(scored era): 9.84%", xy=(4, 9.12), xytext=(1.95, 11.9),
            fontsize=8, color=INK, arrowprops=dict(arrowstyle='->', color=INK2, lw=0.9))
ax.set_xticks(range(len(steps)), lbl, fontsize=8)
ax.set_ylim(0,13); ax.set_ylabel('Close rate, %')
style(ax)
ax.set_title('Stacking the levers: 8.11% -> 9.12% on sold leads, 9.8%+ with score gating', loc='left', fontsize=10, color=INK, pad=8)
save(fig,'c8_levers.png')

# C9 deal economics, two panels
dm=R['deal_math']
fig, axes = plt.subplots(1,2, figsize=(6.6,2.6))
ax=axes[0]
ax.bar([0,1],[dm['current']['publisher_rev']/1000, dm['filtered']['publisher_rev']/1000], color=[MUTE,BLUE], width=0.5, edgecolor=SURF)
for i,v in enumerate([dm['current']['publisher_rev']/1000, dm['filtered']['publisher_rev']/1000]):
    ax.text(i, v+1.5, f"${v:.1f}k", ha='center', fontsize=9, color=INK)
ax.set_xticks([0,1],[f"Today\n{dm['current']['n']:,} @ $30",f"Filtered\n{dm['filtered']['n']:,} @ $33"], fontsize=8)
ax.set_ylim(0,105); ax.set_ylabel('Publisher revenue, $k'); style(ax)
ax.set_title('Publisher: filters alone cost revenue', loc='left', fontsize=9.5, color=INK)
ax=axes[1]
ax.bar([0,1],[dm['current']['adv_cost_per_close'], dm['filtered']['adv_cost_per_close']], color=[MUTE,AQUA], width=0.5, edgecolor=SURF)
for i,v in enumerate([dm['current']['adv_cost_per_close'], dm['filtered']['adv_cost_per_close']]):
    ax.text(i, v+8, f"${v:.0f}", ha='center', fontsize=9, color=INK)
ax.set_xticks([0,1],['Today','Filtered @ $33'], fontsize=8)
ax.set_ylim(0,430); ax.set_ylabel('Advertiser cost per close, $'); style(ax)
ax.set_title('Advertiser: cheaper customers', loc='left', fontsize=9.5, color=INK)
fig.tight_layout(w_pad=2.2)
save(fig,'c9_deal.png')
print('charts done')
