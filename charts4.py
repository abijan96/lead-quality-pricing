"""v4 charts: the ten body figures, one consistent style, all values from results2.json."""
import json, numpy as np
from datetime import datetime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.lines import Line2D

R = json.load(open('results2.json'))
SURF='#fcfcfb'; INK='#0b0b0b'; INK2='#52514e'; MUTE='#b9b8b3'; PALE='#d4d3cf'; LINE='#d9d8d4'
BLUE='#2a78d6'; ORANGE='#eb6834'; AQUA='#1baf7a'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.edgecolor':INK2,
 'axes.labelcolor':INK2,'text.color':INK,'xtick.color':INK2,'ytick.color':INK2,
 'axes.facecolor':SURF,'figure.facecolor':SURF,'axes.spines.top':False,'axes.spines.right':False,
 'axes.grid':True,'grid.color':'#e8e7e3','grid.linewidth':0.6,'axes.axisbelow':True})
def save(fig,name):
    fig.savefig(name,dpi=170,bbox_inches='tight',facecolor=SURF); plt.close(fig); print('wrote',name)
def fmt_ts(ts):
    t=datetime.fromisoformat(ts)
    h=t.strftime('%I:%M:%S').lstrip('0'); ms=f".{t.microsecond//1000:03d}"
    return f"{t.strftime('%b %d')}, {h}{ms} {t.strftime('%p').lower()}"

MONTHS=['Apr','May','Jun','Jul','Aug','Sep']
tr=R['trend']; x6=np.arange(6)

# ---------- Fig 1: scoreboard ----------
g=R['groups']
rows=[('Closed (customer)',g['Closed'],R['closed_rate'],BLUE),
      ('Good signal, not closed',g['EP'],round(100*g['EP']/R['n'],2),AQUA),
      ('Bad signal',g['Bad'],R['bad_rate'],ORANGE),
      ('Unknown (no status recorded)',g['Unknown'],R['blank_rate'],MUTE)]
fig,ax=plt.subplots(figsize=(6.6,2.15))
y=list(range(len(rows)))[::-1]
ax.barh(y,[r[2] for r in rows],color=[r[3] for r in rows],height=0.58,edgecolor=SURF)
for yy,(name,n,pct,c) in zip(y,rows):
    ax.text(pct+1.2,yy,f"{n:,} leads  ({pct}%)",va='center',fontsize=8.6,color=INK)
ax.set_yticks(y,[r[0] for r in rows],fontsize=8.8)
ax.set_xlim(0,88); ax.set_xlabel('Share of all 3,021 leads, %')
ax.grid(axis='x'); ax.grid(axis='y',visible=False)
ax.set_title('Where the 3,021 leads ended up',loc='left',fontsize=10,color=INK,pad=8)
save(fig,'c14_scoreboard.png')

# ---------- Fig 2: merge diagram (real rows) ----------
ex=R['merge_examples']
ts=[fmt_ts(e['ts']) for e in ex]
fig,ax=plt.subplots(figsize=(7.2,2.9)); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis('off')
def box(x0,y0,x1,y1,title):
    ax.add_patch(FancyBboxPatch((x0,y0),x1-x0,y1-y0,boxstyle='round,pad=0.008',fc='white',ec=LINE,lw=1.1))
    ax.text(x0+0.012,y1-0.045,title,fontsize=8.3,fontweight='bold',color=INK,va='center')
def row(x,y,cells,colors=None,bold=False,fs=7.1,styles=None):
    for i,((cx,txt),c) in enumerate(zip(cells,colors or [INK]*len(cells))):
        st=(styles or ['normal']*len(cells))[i]
        ax.text(x+cx,y,txt,fontsize=fs,color=c,va='center',fontweight='bold' if bold else 'normal',style=st)
box(0.01,0.56,0.385,0.99,'Our submission log')
row(0.01,0.85,[(0.012,'Lead'),(0.15,'Submitted')],bold=True,colors=[INK2,INK2])
ax.plot([0.022,0.373],[0.82,0.82],color=LINE,lw=0.9)
row(0.01,0.765,[(0.012,ex[0]['id']),(0.15,'(lost in the join)')],colors=[INK,MUTE],styles=['normal','italic'])
row(0.01,0.685,[(0.012,ex[1]['id']),(0.15,'(lost in the join)')],colors=[INK,MUTE],styles=['normal','italic'])
row(0.01,0.605,[(0.012,ex[2]['id']),(0.15,ts[2])])
box(0.01,0.03,0.385,0.46,'Advertiser outcome report')
row(0.01,0.32,[(0.012,'Lead'),(0.15,'Outcome')],bold=True,colors=[INK2,INK2])
ax.plot([0.022,0.373],[0.29,0.29],color=LINE,lw=0.9)
row(0.01,0.235,[(0.012,ex[0]['id']),(0.15,ex[0]['status'])])
row(0.01,0.155,[(0.012,ex[1]['id']),(0.15,ex[1]['status'])])
ax.text(0.022,0.075,'reports outcomes by date only',fontsize=6.8,color=INK2,style='italic')
box(0.565,0.10,0.995,0.99,'The file analyzed here')
row(0.565,0.845,[(0.012,'Lead'),(0.145,'Outcome'),(0.255,'Timestamp')],bold=True,colors=[INK2,INK2,INK2])
ax.plot([0.577,0.983],[0.815,0.815],color=LINE,lw=0.9)
row(0.565,0.73,[(0.012,ex[0]['id']),(0.145,'Closed'),(0.255,ts[0])],colors=[INK,INK,ORANGE],fs=6.9)
row(0.565,0.64,[(0.012,ex[1]['id']),(0.145,'EP Conf.'),(0.255,ts[1])],colors=[INK,INK,ORANGE],fs=6.9)
row(0.565,0.55,[(0.012,ex[2]['id']),(0.145,'(blank)'),(0.255,ts[2])],colors=[INK,MUTE,INK],fs=6.9)
ax.plot([0.577,0.983],[0.46,0.46],color=LINE,lw=0.7)
ax.text(0.577,0.30,'every lead that entered the sale process\ncomes back dated at 12:00 am exactly;\nthe untouched lead keeps its precise time',fontsize=7.2,color=ORANGE,va='center')
ax.annotate('',xy=(0.55,0.68),xytext=(0.40,0.76),arrowprops=dict(arrowstyle='-|>',color=INK2,lw=1.3))
ax.annotate('',xy=(0.55,0.52),xytext=(0.40,0.24),arrowprops=dict(arrowstyle='-|>',color=INK2,lw=1.3))
ax.text(0.462,0.545,'joined',fontsize=7.6,color=INK2,ha='center',style='italic')
save(fig,'c15_merge.png')

# ---------- Fig 3: timeline ----------
fig,ax=plt.subplots(figsize=(6.9,2.05)); ax.set_xlim(3.8,10.2); ax.set_ylim(-1.3,1.3); ax.grid(False)
ax.axhline(0,color=INK2,lw=1.4,zorder=1)
ax.plot([4.0,4.0],[-0.07,0.07],color=INK2,lw=1.4); ax.plot([10.0,10.0],[-0.07,0.07],color=INK2,lw=1.4)
for m in range(4,10):
    if m>4: ax.plot([m,m],[-0.05,0.05],color=INK2,lw=0.9)
    ax.text(m+0.5,-0.17,MONTHS[m-4],ha='center',va='top',fontsize=8.0,color=MUTE)
def event(xx,side,l1,l2,accent=False):
    c=ORANGE if accent else INK2
    yy=0.52 if side=='up' else -0.52
    ax.plot([xx,xx],[0,yy],color=c,lw=1.2,zorder=2); ax.scatter([xx],[0],s=26,color=c,zorder=3)
    if side=='up':
        ax.text(xx,yy+0.34,l1,ha='center',va='bottom',fontsize=7.7,color=ORANGE if accent else INK,fontweight='bold')
        ax.text(xx,yy+0.06,l2,ha='center',va='bottom',fontsize=7.2,color=c)
    else:
        ax.text(xx,yy-0.06,l1,ha='center',va='top',fontsize=7.7,color=ORANGE if accent else INK,fontweight='bold')
        ax.text(xx,yy-0.36,l2,ha='center',va='top',fontsize=7.2,color=c)
po=datetime.fromisoformat(R['score_onset']['PhoneScore']); ao=datetime.fromisoformat(R['score_onset']['AddressScore'])
event(5.0,'up','Form changes','new debt bands · May')
event(6.0,'down','"Doesn\'t Qualify"','first used · June',accent=True)
event(po.month+po.day/31,'up','Phone scores',f"begin · {po.strftime('%b %d')}")
event(ao.month+ao.day/31,'down','Address scores',f"begin · {ao.strftime('%b %d')}")
ax.axis('off')
ax.set_title('What changed during the six months of data',loc='left',fontsize=10,color=INK,pad=10)
save(fig,'c16_timeline.png')

# ---------- Fig 4: trend, plain labels ----------
closed=[t['closed_rate'] for t in tr]; lo=[t['ci_lo'] for t in tr]; hi=[t['ci_hi'] for t in tr]
fig,ax=plt.subplots(figsize=(6.6,2.9))
ax.fill_between(x6,lo,hi,color=BLUE,alpha=0.14,lw=0)
ax.plot(x6,closed,color=BLUE,lw=2.0,marker='o',ms=4.5)
for i,v in enumerate(closed): ax.text(i,v+0.75,f"{v:.1f}",ha='center',fontsize=8.2,color=INK)
ax.axhline(R['closed_rate'],color=INK2,lw=1.1,ls=(0,(5,3)))
ax.text(6.25,R['closed_rate']+0.25,f"six-month average {R['closed_rate']}%",fontsize=7.6,color=INK2,ha='right')
ax.set_xticks(x6,MONTHS); ax.set_xlim(-0.3,6.3); ax.set_ylim(0,15.5)
ax.set_ylabel("% of month's leads")
ax.grid(axis='y'); ax.grid(axis='x',visible=False)
ax.set_title("Share of each month's leads that became customers",loc='left',fontsize=10,color=INK,pad=8)
ax.text(0.0,14.4,'shaded band: the range consistent with normal month-to-month luck',fontsize=7.4,color=INK2)
save(fig,'c22_trend2.png')

# ---------- Fig 5: pipeline two-line ----------
ep=[round(100*t['ep_k']/t['n'],2) for t in tr]
fig,ax=plt.subplots(figsize=(6.6,2.9))
ax.plot(x6,closed,color=BLUE,lw=2.0,marker='o',ms=4.5)
ax.plot(x6,ep,color=AQUA,lw=2.0,marker='o',ms=4.5)
ax.text(5.18,closed[-1]-0.15,'became\ncustomers',color=BLUE,fontsize=8.0,va='center')
ax.text(5.18,ep[-1]+0.6,'still working\ntoward a sale',color=AQUA,fontsize=8.0,va='bottom')
ax.annotate('by September, more leads were still\nmid-process than had finished',
            xy=(4.72,10.2),xytext=(1.85,12.6),fontsize=7.8,color=INK2,
            arrowprops=dict(arrowstyle='-',color=INK2,lw=0.9))
for i,v in enumerate(ep[:-1]): ax.text(i,v-1.05,f"{v:.1f}",ha='center',fontsize=7.6,color=AQUA)
ax.text(4.80,ep[-1]-0.35,f"{ep[-1]:.1f}",ha='right',va='center',fontsize=7.6,color=AQUA)
ax.set_xticks(x6,MONTHS); ax.set_xlim(-0.3,6.6); ax.set_ylim(0,15.5)
ax.set_ylabel("% of month's leads")
ax.grid(axis='y'); ax.grid(axis='x',visible=False)
ax.set_title("Recent months' good leads are still in progress",loc='left',fontsize=10,color=INK,pad=8)
save(fig,'c17_pipeline.png')

# ---------- Fig 6: June disposition chart, plain ylabels ----------
JA=R['june_attr']; months_all=sorted(JA['dq_by_month'].keys())
fig,(ax,ax2)=plt.subplots(1,2,figsize=(6.9,2.9),width_ratios=[1,1.35])
bad=[t['bad_rate'] for t in tr]
cols=[MUTE if m not in ('2009-06','2009-07') else ORANGE for m in months_all]
ax.bar(range(6),bad,color=cols,width=0.6,edgecolor=SURF)
for i,v in enumerate(bad): ax.text(i,v+0.5,f"{v:.0f}",ha='center',fontsize=8,color=INK)
ax.set_xticks(range(6),MONTHS,fontsize=8)
ax.set_ylim(0,27); ax.set_ylabel("% of month's leads marked bad")
ax.grid(axis='y'); ax.grid(axis='x',visible=False)
ax.set_title('Bad rate jumps in June...',loc='left',fontsize=9.6,color=INK,pad=8)
dq=[JA['dq_by_month'][m] for m in months_all]; utc=[JA['utc_by_month'][m] for m in months_all]; inv=[JA['inv_by_month'][m] for m in months_all]
ax2.plot(range(6),dq,color=ORANGE,lw=2.2,marker='o',ms=4)
ax2.plot(range(6),utc,color=INK2,lw=1.4,marker='o',ms=3)
ax2.plot(range(6),inv,color=MUTE,lw=1.4,marker='o',ms=3)
ax2.text(5.12,dq[-1],'"Doesn\'t Qualify"',color=ORANGE,fontsize=8.2,va='center',fontweight='bold')
ax2.text(5.12,utc[-1],'Unable to Contact',color=INK2,fontsize=7.8,va='center')
ax2.text(5.12,inv[-1]-0.6,'Invalid Profile',color=MUTE,fontsize=7.8,va='center')
ax2.annotate('unused before June',xy=(0.88,0.45),xytext=(-0.25,11.0),fontsize=7.8,color=ORANGE,
             arrowprops=dict(arrowstyle='-',color=ORANGE,lw=0.9))
ax2.set_xticks(range(6),MONTHS,fontsize=8)
ax2.set_xlim(-0.4,7.6); ax2.set_ylim(0,15.5); ax2.set_ylabel("% of month's leads")
ax2.grid(axis='y'); ax2.grid(axis='x',visible=False)
ax2.set_title('...because one rejection label switches on',loc='left',fontsize=9.6,color=INK,pad=8)
fig.tight_layout(w_pad=2.0)
save(fig,'c12b_badstatus.png')

# ---------- Fig 7: waffle ----------
W=R['waffle']
fig,axes=plt.subplots(1,2,figsize=(6.6,2.75))
def waffle(ax,blue,orange,total,title,sub,subcolor):
    for i in range(total):
        rr,cc=divmod(i,10)
        col=BLUE if i<blue else (ORANGE if i<blue+orange else PALE)
        ax.scatter(cc,-rr,s=52,color=col,edgecolors='none')
    ax.set_xlim(-0.8,9.8); ax.set_ylim(-9.6,1.0); ax.axis('off'); ax.set_aspect('equal')
    ax.text(-0.6,1.75,title,fontsize=9.3,fontweight='bold',color=INK)
    ax.text(-0.6,0.95,sub,fontsize=8.0,color=subcolor)
waffle(axes[0],W['typical_closed'],W['typical_bad'],95,'Any 95 typical leads',
       f"about {W['typical_closed']} become customers",INK2)
waffle(axes[1],W['sl_closed'],W['sl_bad'],95,'The 95 student-loan-keyword leads',
       f"{W['sl_closed']} customers, {W['sl_bad']} rejected, ${R['student_loan']['spend']:,} spent",ORANGE)
fig.subplots_adjust(top=0.72,wspace=0.25)
fig.text(0.065,0.955,'What the two student-loan keywords bought',fontsize=10,color=INK)
leg=[Line2D([0],[0],marker='o',lw=0,color=BLUE,ms=6,label='became a customer'),
     Line2D([0],[0],marker='o',lw=0,color=ORANGE,ms=6,label='rejected by the advertiser'),
     Line2D([0],[0],marker='o',lw=0,color=PALE,ms=6,label='neither')]
fig.legend(handles=leg,loc='lower center',ncol=3,frameon=False,fontsize=7.6,bbox_to_anchor=(0.5,-0.02))
save(fig,'c18_waffle.png')

# ---------- Fig 8: debt three groups ----------
DG=R['debt_groups']
fig,ax=plt.subplots(figsize=(5.6,2.6))
vals=[DG['low']['closed'],DG['mid']['closed'],DG['high']['closed']]
ax.bar([0,1,2],vals,color=[ORANGE,BLUE,ORANGE],width=0.58,edgecolor=SURF)
for i,v in enumerate(vals): ax.text(i,v+0.35,f"{v}%",ha='center',fontsize=11,color=INK,fontweight='bold')
ax.text(1,4.5,'customers\nlive here',ha='center',fontsize=7.6,color='white',fontweight='bold')
ax.text(0,1.0,'too little debt',ha='center',fontsize=6.9,color='white')
ax.set_xticks([0,1,2]); ax.set_xticklabels([r'Under \$10k',r'\$10k to \$100k',r'Over \$100k'],fontsize=9)
ax.set_ylim(0,11.0); ax.set_yticks([]); ax.grid(False)
for s in ['top','right','left']: ax.spines[s].set_visible(False)
ax.spines['bottom'].set_color(INK2)
ax.set_xlabel('Debt amount the consumer reported on the ad form',fontsize=8.2,color=INK2)
ax.set_title('Share becoming customers, by reported debt',loc='left',fontsize=10,color=INK,pad=8)
save(fig,'c19_debt3.png')

# ---------- Fig 9: waterfall ----------
st=R['stack']; pg=R['phone_gate']
rates=[s['rate'] for s in st]; fci=st[-1]['ci']
fig,ax=plt.subplots(figsize=(7.0,3.0)); ax.grid(False)
xs=[0,1,2,3,4,5.15]
ax.bar(xs[0],rates[0],color=MUTE,width=0.55,edgecolor=SURF)
ax.text(xs[0],rates[0]+0.22,f"{rates[0]:.1f}%",ha='center',fontsize=10,fontweight='bold',color=INK)
prev=rates[0]
for i,(xx,r) in enumerate(zip(xs[1:4],rates[1:])):
    inc=r-prev
    ax.bar(xx,inc,bottom=prev,color=BLUE,width=0.55,edgecolor=SURF)
    if i<2: ax.text(xx,r+0.2,f"+{inc:.1f}",ha='center',fontsize=8.6,color=BLUE)
    else:   ax.text(xx,prev-0.22,f"+{inc:.1f}",ha='center',va='top',fontsize=8.6,color=BLUE)
    ax.plot([xx-0.725,xx-0.275],[prev,prev],color=INK2,lw=0.8,ls=(0,(2,2)))
    prev=r
ax.bar(xs[4],rates[-1],color=BLUE,width=0.55,edgecolor=SURF)
ax.plot([xs[3]+0.275,xs[4]-0.275],[rates[-1],rates[-1]],color=INK2,lw=0.8,ls=(0,(2,2)))
ax.errorbar([xs[4]],[rates[-1]],yerr=[[rates[-1]-fci[0]],[fci[1]-rates[-1]]],fmt='none',ecolor=INK2,elinewidth=1.1,capsize=3)
ax.text(xs[4],rates[-1]-0.65,f"{rates[-1]:.1f}%",ha='center',fontsize=10,fontweight='bold',color='white')
ax.bar(xs[5],pg['rate_after'],color=AQUA,width=0.55,edgecolor=SURF,alpha=0.35)
ax.text(xs[5],pg['rate_after']+0.22,f"{pg['rate_after']:.1f}%",ha='center',fontsize=9,color=AQUA)
ax.axhline(9.6,color=ORANGE,lw=1.5,ls=(0,(5,3)))
ax.text(-0.42,9.82,'target 9.6%',color=ORANGE,fontsize=8.4,ha='left',fontweight='bold')
ax.set_xticks(xs,['Today','Pause student-\nloan keywords','Stop buying\nunder-$10k','Stop buying\nover-$100k','Quality after\nthe changes','Optional: phone\ncheck (test first)'],fontsize=7.5)
ax.set_ylim(0,12.4); ax.set_yticks([])
ax.spines['left'].set_visible(False)
ax.set_title('Three buying changes take quality from 8.1% toward the 9.6% target',loc='left',fontsize=10,color=INK,pad=8)
save(fig,'c20_waterfall.png')

# ---------- Fig 10: holdout, plain ----------
ho=R['holdout']
fig,ax=plt.subplots(figsize=(4.3,2.5)); ax.grid(False)
vals=[ho['test_rate'],ho['kept_rate']]
ax.bar([0,1],vals,color=[MUTE,BLUE],width=0.5,edgecolor=SURF)
for i,v in enumerate(vals): ax.text(i,v+0.25,f"{v:.1f}%",ha='center',fontsize=10,fontweight='bold',color=INK)
ax.text(0.5,9.7,f"+{ho['lift_pts']:.1f} points, on months the\nchanges were never built from",ha='center',fontsize=7.8,color=INK2)
ax.set_xticks([0,1],['Summer,\nas it happened','Summer, with the\nchanges applied'],fontsize=8.2)
ax.set_ylim(0,11); ax.set_yticks([])
ax.spines['left'].set_visible(False)
ax.set_title('The honesty test: rules chosen on spring\ndata lifted summer results too',loc='left',fontsize=9.6,color=INK,pad=8)
save(fig,'c21_holdout2.png')
print('v4 charts done')

# ---------- merged trend + pipeline chart (replaces the two separate ones in the body) ----------
fig,ax=plt.subplots(figsize=(6.6,3.05))
ax.fill_between(x6,lo,hi,color=BLUE,alpha=0.13,lw=0)
ax.plot(x6,closed,color=BLUE,lw=2.0,marker='o',ms=4.5)
ax.plot(x6,ep,color=AQUA,lw=2.0,marker='o',ms=4.5)
for i,v in enumerate(closed): ax.text(i,v+0.8,f"{v:.1f}",ha='center',fontsize=8.0,color=BLUE)
for i,v in enumerate(ep[:-1]): ax.text(i,v-1.0,f"{v:.1f}",ha='center',fontsize=7.4,color=AQUA)
ax.text(4.80,ep[-1]-0.4,f"{ep[-1]:.1f}",ha='right',va='center',fontsize=7.4,color=AQUA)
ax.axhline(R['closed_rate'],color=INK2,lw=1.0,ls=(0,(5,3)))
ax.text(6.5,R['closed_rate']+0.38,f"six-month average {R['closed_rate']}%",fontsize=7.4,color=INK2,ha='right')
ax.text(5.2,closed[-1]-1.3,'became\ncustomers',color=BLUE,fontsize=8.0,va='top')
ax.text(5.2,ep[-1]+1.0,'still working\ntoward a sale',color=AQUA,fontsize=8.0,va='bottom')
ax.annotate("September's promising leads are mostly still\nunfinished, which is why its blue point sits low",
            xy=(4.93,ep[-1]-0.35),xytext=(1.15,14.2),fontsize=7.6,color=INK2,
            arrowprops=dict(arrowstyle='-',color=INK2,lw=0.9))
ax.set_xticks(x6,MONTHS); ax.set_xlim(-0.3,6.6); ax.set_ylim(0,16.2)
ax.set_ylabel("% of month's leads")
ax.grid(axis='y'); ax.grid(axis='x',visible=False)
ax.set_title("Customers, and leads still in progress, by month",loc='left',fontsize=10,color=INK,pad=8)
ax.text(-0.25,0.45,'shaded band: the range consistent with normal month-to-month luck',fontsize=7.1,color=INK2)
save(fig,'c23_trend_combined.png')
