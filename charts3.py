"""v3 charts: split staircase (no mixed populations), June disposition-regime chart, pooled creative."""
import json, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R = json.load(open('results2.json'))
SURF='#fcfcfb'; INK='#0b0b0b'; INK2='#52514e'; MUTE='#b9b8b3'
BLUE='#2a78d6'; ORANGE='#eb6834'; AQUA='#1baf7a'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.edgecolor':INK2,
 'axes.labelcolor':INK2,'text.color':INK,'xtick.color':INK2,'ytick.color':INK2,
 'axes.facecolor':SURF,'figure.facecolor':SURF,'axes.spines.top':False,'axes.spines.right':False,
 'axes.grid':True,'grid.color':'#e8e7e3','grid.linewidth':0.6,'axes.axisbelow':True})
def style(ax,xgrid=False):
    ax.grid(axis='y' if not xgrid else 'x'); ax.grid(axis='x' if not xgrid else 'y',visible=False)
def save(fig,name):
    fig.savefig(name,dpi=170,bbox_inches='tight',facecolor=SURF); plt.close(fig); print('wrote',name)

# ---- c8 v3: staircase split from the gate (two populations, two panels) ----
steps=R['stack']; pg=R['phone_gate']
fig,(ax,ax2)=plt.subplots(1,2,figsize=(6.9,3.3),width_ratios=[4,2.1])
labels=['Baseline','+ Pause student-\nloan keywords','+ Stop buying\nsub-$10k debt','+ Stop buying\n$100k+ debt']
rates=[s['rate'] for s in steps]; cis=[s['ci'] for s in steps]; ns=[s['n'] for s in steps]
x=np.arange(len(rates))
ax.bar(x,rates,color=[MUTE,BLUE,BLUE,BLUE],width=0.56,edgecolor=SURF)
err=np.array([[r-c[0] for r,c in zip(rates,cis)],[c[1]-r for r,c in zip(rates,cis)]])
ax.errorbar(x,rates,yerr=err,fmt='none',ecolor=INK2,elinewidth=1.1,capsize=3)
ax.axhline(9.6,color=ORANGE,lw=1.4,ls=(0,(5,3)))
ax.text(0.02,9.78,'target 9.6%',color=ORANGE,fontsize=8,ha='left',va='bottom')
for i,(r,n) in enumerate(zip(rates,ns)):
    ax.text(i,0.45,f"n={n:,}",ha='center',fontsize=7,color='white')
    ax.text(i,cis[i][1]+0.28,f"{r:.2f}%",ha='center',fontsize=8.5,color=INK)
ax.set_xticks(x,labels,fontsize=7.4)
ax.set_ylim(0,14.6); ax.set_ylabel('Close rate, % (95% CI)')
style(ax)
ax.set_title('Three filters on the full book (all 3,021 leads)',loc='left',fontsize=9.6,color=INK,pad=8)
# right panel: scored era only - separate population, own baseline
r2=[pg['rate_before'],pg['rate_after']]; c2=[pg['before_ci'],pg['ci']]; n2=[pg['scored_n'],pg['kept_n']]
x2=np.arange(2)
ax2.bar(x2,r2,color=[MUTE,AQUA],width=0.52,edgecolor=SURF)
err2=np.array([[r-c[0] for r,c in zip(r2,c2)],[c[1]-r for r,c in zip(r2,c2)]])
ax2.errorbar(x2,r2,yerr=err2,fmt='none',ecolor=INK2,elinewidth=1.1,capsize=3)
ax2.axhline(9.6,color=ORANGE,lw=1.4,ls=(0,(5,3)))
for i,(r,n) in enumerate(zip(r2,n2)):
    ax2.text(i,0.45,f"n={n:,}",ha='center',fontsize=7,color='white')
    ax2.text(i,c2[i][1]+0.28,f"{r:.2f}%",ha='center',fontsize=8.5,color=INK)
ax2.set_xticks(x2,['Filtered book,\nscored era only','+ PhoneScore\ngate'],fontsize=7.4)
ax2.set_ylim(0,14.6); ax2.set_yticklabels([])
style(ax2)
ax2.set_title('Gate: scored era only\n(Jul-Sep, smaller book)',loc='left',fontsize=9.6,color=INK,pad=8)
fig.tight_layout(w_pad=1.4)
save(fig,'c8_levers_v3.png')

# ---- c12: the June jump is one disposition switching on ----
JA=R['june_attr']; tr=R['trend']
months=[t['month'] for t in tr]; mlab=[m[5:] for m in months]
mnames={'04':'Apr','05':'May','06':'Jun','07':'Jul','08':'Aug','09':'Sep'}
mlab=[mnames[m] for m in mlab]
fig,(ax,ax2)=plt.subplots(1,2,figsize=(6.9,2.9),width_ratios=[1,1.35])
bad=[t['bad_rate'] for t in tr]
cols=[MUTE if m not in ('2009-06','2009-07') else ORANGE for m in months]
ax.bar(range(6),bad,color=cols,width=0.6,edgecolor=SURF)
for i,v in enumerate(bad): ax.text(i,v+0.5,f"{v:.0f}",ha='center',fontsize=8,color=INK)
ax.set_xticks(range(6),mlab,fontsize=8)
ax.set_ylim(0,27); ax.set_ylabel('Bad-lead rate, % of month')
style(ax)
ax.set_title('Bad rate jumps in June...',loc='left',fontsize=9.6,color=INK,pad=8)
dq=[JA['dq_by_month'][m] for m in months]; utc=[JA['utc_by_month'][m] for m in months]; inv=[JA['inv_by_month'][m] for m in months]
ax2.plot(range(6),dq,color=ORANGE,lw=2.2,marker='o',ms=4)
ax2.plot(range(6),utc,color=INK2,lw=1.4,marker='o',ms=3)
ax2.plot(range(6),inv,color=MUTE,lw=1.4,marker='o',ms=3)
ax2.text(5.12,dq[-1],'"Doesn\'t Qualify"',color=ORANGE,fontsize=8.2,va='center',fontweight='bold')
ax2.text(5.12,utc[-1],'Unable to Contact',color=INK2,fontsize=7.8,va='center')
ax2.text(5.12,inv[-1]-0.6,'Invalid Profile',color=MUTE,fontsize=7.8,va='center')
ax2.annotate('unused before June',xy=(0.88,0.45),xytext=(-0.25,11.0),fontsize=7.8,color=ORANGE,
             arrowprops=dict(arrowstyle='-',color=ORANGE,lw=0.9))
ax2.set_xticks(range(6),mlab,fontsize=8)
ax2.set_xlim(-0.4,7.6); ax2.set_ylim(0,15.5); ax2.set_ylabel('% of month\'s leads')
style(ax2)
ax2.set_title('...because one rejection label switches on',loc='left',fontsize=9.6,color=INK,pad=8)
fig.tight_layout(w_pad=2.0)
save(fig,'c12_badstatus.png')

# ---- c13: creative, pooled to match the argument ----
cr=R['creative_realloc']
fig,(ax,ax2)=plt.subplots(1,2,figsize=(6.4,2.6))
def panel(a,vals,cis,cols,title,ylim,ylab):
    xx=np.arange(2)
    a.bar(xx,vals,color=cols,width=0.5,edgecolor=SURF)
    e=np.array([[v-c[0] for v,c in zip(vals,cis)],[c[1]-v for v,c in zip(vals,cis)]])
    a.errorbar(xx,vals,yerr=e,fmt='none',ecolor=INK2,elinewidth=1.1,capsize=3)
    for i,v in enumerate(vals): a.text(i,cis[i][1]+ylim*0.025,f"{v:.1f}%",ha='center',fontsize=8.6,color=INK)
    a.set_xticks(xx,[f"BlueMeter + Head2\npooled, n={cr['strong_n']}",f"yellowarrow family\nn={cr['weak_n']}"],fontsize=7.6)
    a.set_ylim(0,ylim); a.set_ylabel(ylab); style(a)
    a.set_title(title,loc='left',fontsize=9.4,color=INK)
panel(ax,[cr['strong_rate'],cr['weak_rate']],[cr['strong_ci'],cr['weak_ci']],[BLUE,MUTE],
      'Close rate: gap unproven\n(intervals overlap)',22,'Close rate, % (95% CI)')
panel(ax2,[cr['strong_bad'],cr['weak_bad']],[cr['strong_bad_ci'],cr['weak_bad_ci']],[BLUE,MUTE],
      'Bad rate: difference is real\n(intervals separate)',28,'Bad-lead rate, % (95% CI)')
fig.tight_layout(w_pad=2.0)
save(fig,'c13_creative2.png')
print('v3 charts done')
