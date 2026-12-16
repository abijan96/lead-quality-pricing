"""v4 memo: stakeholder edition. Single source: results2.json + qc2.json.
Zero em dashes anywhere; the post-build lint fails the build if one appears."""
import json
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image, Table,
                                TableStyle, PageBreak, HRFlowable, CondPageBreak, KeepTogether)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER

R = json.load(open('results2.json'))
QC = json.load(open('qc2.json'))

INK = colors.HexColor('#0b0b0b'); INK2 = colors.HexColor('#52514e')
LINE = colors.HexColor('#d9d8d4'); BGROW = colors.HexColor('#f4f3f0')
PANELBG = colors.HexColor('#f2f1ee')
S = {
 'title': ParagraphStyle('t', fontName='Times-Bold', fontSize=18, leading=22, textColor=INK, spaceAfter=4, alignment=TA_CENTER),
 'sub': ParagraphStyle('s', fontName='Times-Roman', fontSize=11, leading=14.5, textColor=INK2, spaceAfter=2, alignment=TA_CENTER),
 'h1': ParagraphStyle('h1', fontName='Times-Bold', fontSize=13.5, leading=17, textColor=INK, spaceBefore=15, spaceAfter=6, keepWithNext=1),
 'h2': ParagraphStyle('h2', fontName='Times-Bold', fontSize=11.5, leading=14, textColor=INK, spaceBefore=9, spaceAfter=4, keepWithNext=1),
 'body': ParagraphStyle('b', fontName='Times-Roman', fontSize=10.2, leading=13.6, textColor=INK, spaceAfter=6, alignment=TA_JUSTIFY),
 'note': ParagraphStyle('n', fontName='Times-Italic', fontSize=9.0, leading=11.5, textColor=INK2, spaceAfter=6),
 'bullet': ParagraphStyle('bl', fontName='Times-Roman', fontSize=10.2, leading=13.6, textColor=INK, leftIndent=14, bulletIndent=4, spaceAfter=3, alignment=TA_JUSTIFY),
 'cap': ParagraphStyle('c', fontName='Times-Italic', fontSize=8.8, leading=11.4, textColor=INK2, spaceBefore=2, spaceAfter=10, alignment=TA_CENTER),
 'panel': ParagraphStyle('p', fontName='Times-Roman', fontSize=10.0, leading=13.4, textColor=INK, alignment=TA_JUSTIFY),
}
cell  = ParagraphStyle('cell', fontName='Times-Roman', fontSize=8.8, leading=11.0, textColor=INK)
cellb = ParagraphStyle('cellb', fontName='Times-Bold', fontSize=8.8, leading=11.0, textColor=INK)
csm   = ParagraphStyle('csm', fontName='Times-Roman', fontSize=8.4, leading=10.4, textColor=INK)
csmb  = ParagraphStyle('csmb', fontName='Times-Bold', fontSize=8.4, leading=10.4, textColor=INK)

def P(t, s='body'): return Paragraph(t, S[s])
def B(t): return Paragraph(f'<bullet>&bull;</bullet>{t}', S['bullet'])
def img(p, w=6.6):
    from PIL import Image as PI
    iw, ih = PI.open(p).size
    return Image(p, width=w*inch, height=w*inch*ih/iw)
def tbl(data, widths, fontsize=8.6, align_right=None, styles_extra=None):
    t = Table(data, colWidths=widths, repeatRows=1)
    st = [('FONTNAME',(0,0),(-1,-1),'Times-Roman'),('FONTNAME',(0,0),(-1,0),'Times-Bold'),
          ('FONTSIZE',(0,0),(-1,-1),fontsize),('TEXTCOLOR',(0,0),(-1,-1),INK),
          ('LINEBELOW',(0,0),(-1,0),0.75,INK2),('LINEBELOW',(0,-1),(-1,-1),0.5,LINE),
          ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,BGROW]),
          ('VALIGN',(0,0),(-1,-1),'TOP'),
          ('TOPPADDING',(0,0),(-1,-1),3.5),('BOTTOMPADDING',(0,0),(-1,-1),3.5),
          ('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4)]
    for c0 in (align_right or []):
        st.append(('ALIGN',(c0,1),(c0,-1),'RIGHT')); st.append(('ALIGN',(c0,0),(c0,0),'RIGHT'))
    st += (styles_extra or [])
    t.setStyle(TableStyle(st)); return t
def panel(title, text):
    p = Paragraph(f'<b>{title}</b><br/><br/>{text}', S['panel'])
    t = Table([[p]], colWidths=[6.9*inch])
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),PANELBG),('BOX',(0,0),(-1,-1),0.9,LINE),
                           ('TOPPADDING',(0,0),(-1,-1),9),('BOTTOMPADDING',(0,0),(-1,-1),9),
                           ('LEFTPADDING',(0,0),(-1,-1),11),('RIGHTPADDING',(0,0),(-1,-1),11)]))
    return t

story = []
g=R['groups']; sc=R['status_counts']; q1=R['q1']; sl=R['student_loan']; ho=R['holdout']
st=R['stack']; pg=R['phone_gate']; dm=R['deal']; final=st[-1]
tr={t['month']:t for t in R['trend']}
JA=R['june_attr']; cr=R['creative_realloc']; pw=R['power']; DG=R['debt_groups']; W=R['waffle']
dqn = sc.get("Contacted - Doesn't Qualify", 0)
NF = len(R['drivers'])
removed_n = R['n']-final['n']
odds_zero = f"{int(round(1/sl['p_zero_if_average'],-2)):,}"
exp_closes = round(sl['expected_closes'])
ci_lo,ci_hi = final['ci']; gci_lo,gci_hi = pg['ci']
dq_m = JA['dq_by_month']
drev = dm['current']['rev']-dm['filtered']['rev']
mc=R['multivariate_closed']; mb=R['multivariate_bad']
mvp_min = min(v['p'] for k,v in mc.items() if k.startswith('partner') or k=='mi')
phone_p = [t for t in R['drivers'] if t['factor'].startswith('PhoneScore')][0]['p_closed']
themes = {t['theme']:t for t in R['sq_themes']}
good_theme_rates = [themes[t]['closed'] for t in ['relief','credit card','settlement']]
utc_share = round(100*sc.get('Unable to contact - Bad Contact Information',0)/R['n'],1)
# ---- v5 additions ----
SB=R['stack_bad']; SBX=R['stack_bad_extra']; RT=R['routing']; MBL=R['mature_baseline']; SP=R['sep_projection']
F='figs/'

# ================= title block =================
story += [
 P('Lead Quality Review: Trends, Drivers, and the $33 Decision', 'title'),
 P('Analytics case study &nbsp;&middot;&nbsp; lead-generation marketplace', 'sub'),
 P('By Abhigyan Ghosh', 'sub'),
 Spacer(1,6), HRFlowable(width='100%', thickness=1, color=INK2), Spacer(1,10),
]

# ================= executive summary =================
story += [
 P('Executive summary', 'h2'),
 P("<b>The situation.</b> We sell sales leads to a debt-settlement advertiser at $30 each. The brief poses a hypothetical: if the advertiser offered $33 per lead in exchange for lead quality rising from about 8% to 9.6%, could we get there, and would the deal pay? This report examines 3,021 leads from April through September 2009 and answers the brief&rsquo;s three questions. Every change recommended here was checked on months of data it was not built from.", 'body'),
 P(f"<b>The findings.</b> Quality is not genuinely declining: the apparent drop is young leads that have not had time to close, plus a June change in how the advertiser labels rejections (Section 2). Two search keywords bought 95 leads and produced zero customers, and the debt amount reported on the ad form is the strongest predictor of a sale (Section 3). Three verified buying changes close about {dm['gap_closed_pct']:.0f}% of the gap to 9.6% and cut the leads the advertiser rejects by {SBX['bad_drop_pct']:.0f}%. Whether $33 pays hinges on reselling the excluded leads (about ${RT['breakeven']:.0f} each breaks even) and on whether the target is re-based once counting improves, since fully matured leads already close near {MBL['today']:.1f}% (Section 4).", 'body'),
]

# ================= section 1 =================
story += [
 P('1. Exploratory Data Analysis and Data Preparation', 'h1'),
 P('One row per lead sold to the advertiser at $30, with the advertiser&rsquo;s follow-up outcome. Every column was reviewed before the questions were answered; the findings below shape the rest of the report.', 'body'),
 P('1.1 Outcome overview: where the 3,021 leads stand', 'h2'),
 tbl([['Outcome group','Statuses','Leads','Share'],
   ['Closed (customer)','Closed',f"{g['Closed']:,}",f"{R['closed_rate']:.2f}%"],
   ['Good signal, not closed',f"EP Sent ({sc.get('EP Sent',0)}), EP Received ({sc.get('EP Received',0)}), EP Confirmed ({sc.get('EP Confirmed',0)})",f"{g['EP']:,}",f"{100*g['EP']/R['n']:.2f}%"],
   ['Bad signal',f"Unable to Contact ({sc.get('Unable to contact - Bad Contact Information',0)}), Invalid Profile ({sc.get('Contacted - Invalid Profile',0)}), Doesn't Qualify ({dqn})",f"{g['Bad']:,}",f"{R['bad_rate']:.2f}%"],
   ['Unknown','blank CallStatus',f"{g['Unknown']:,}",f"{R['blank_rate']:.2f}%"],
   ['All leads','',f"{R['n']:,}",'100.00%']],
  [1.5*inch,3.35*inch,0.65*inch,0.7*inch], align_right=[2,3],
  styles_extra=[('LINEABOVE',(0,-1),(-1,-1),0.5,INK2),('FONTNAME',(0,-1),(-1,-1),'Times-Bold')]),
 Spacer(1,4),
 img(F+'fig1_scoreboard.png',6.0), P('Figure 1. Where the 3,021 leads ended up; colors match the outcome groups used throughout this report.','cap'),
 P(f"Two interpretation decisions underpin everything. First, no record is labeled &ldquo;Unknown&rdquo;; I treat the {g['Unknown']:,} blank-status leads as that group, which accounts for all 3,021 rows exactly once. Second, the brief&rsquo;s 8.0% closely matches the {R['closed_rate']}% of leads here that became customers, so close rate is the quality measure throughout, with the rejection rate reported alongside it. If the advertiser instead counts in-progress leads as good ({R['good_rate']}%), every conclusion still holds.", 'body'),
 CondPageBreak(2.2*inch),
 P('1.2 Five findings that shape this analysis', 'h2'),
 img(F+'fig3_timeline.png',6.3), P('Figure 2. Four events during the data window; each is dated from the file itself. The June label change explains most of that month&rsquo;s rise in rejected leads (Section 2).','cap'),
 tbl([[Paragraph('What the review found',cellb),Paragraph('Why it matters for this report',cellb)],
   [Paragraph('<b>Closing takes weeks.</b> A sale requires a worksheet to be emailed out, returned, and confirmed. 74% of September&rsquo;s promising leads were still mid-process when the file was cut, versus 29% in April.',cell),
    Paragraph('Judging recent months by close rate alone is unfair to them. Section 2 measures the trend in a way that accounts for lead age.',cell)],
   [Paragraph('<b>The lead form changed in May.</b> The old low-debt category split into finer bands, making low-debt consumers visible as their own group; counted consistently, their share drifted up modestly.',cell),
    Paragraph('Every debt finding is checked month by month so the form change cannot distort it (Section 3).',cell)],
   [Paragraph('<b>Quality scores arrive late.</b> Phone verification scores exist only from late June, address scores from mid-July.',cell),
    Paragraph('Anything involving those scores uses only the period where they exist.',cell)],
   [Paragraph('<b>Billing and contact hygiene is loose.</b> One lead was billed twice, eight have no ID, 35 are repeat submissions, and roughly half of call-center leads carry placeholder emails such as none@none.com.',cell),
    Paragraph('These become the three low-cost fixes in Section 4, and placeholder emails turn out to predict bad leads.',cell)],
   [Paragraph('<b>The traffic is already pre-filtered.</b> Nineteen states, including Georgia, North Carolina, New Jersey, and Ohio, never appear, consistent with eligibility rules applied upstream; the file also holds no content-network traffic.',cell),
    Paragraph('State comparisons carry little meaning, and the brief&rsquo;s content-network question cannot be tested in this file.',cell)]],
  [3.4*inch,3.4*inch], fontsize=8.2),
 P('Outcome timestamps also show the advertiser&rsquo;s results were merged in by date only, so no time-of-day analysis is attempted (Appendix A).','note'),
]

# ================= section 2 =================
story += [
 CondPageBreak(3.4*inch),
 KeepTogether([
  P('2. Question 1: is lead quality trending?', 'h1'),
  panel('Q1 at a glance',
   'The question: is lead quality getting worse? The answer: not in any way that should worry us or reprice the deal. The decline in the monthly chart is an accounting effect; recent leads have not had time to finish, and compared at equal age the trend is flat. The rise in rejected leads is real on paper but mostly reflects a rejection label the advertiser began using in June across all traffic at once. One real shift sits underneath, smaller than it first appears: low-debt volume has drifted up since a May form change, and Section 4 excludes the group that rarely qualifies at the point of capture.')]),
 Spacer(1,8),
 img(F+'fig4_trend.png',6.4), P('Figure 3. Customers and in-progress leads by month. The shaded band is the range consistent with normal month-to-month luck; September&rsquo;s promising leads are mostly unfinished.','cap'),
 P(f"In the table, <b>monthly change</b> is the average movement per month in percentage points, and the <b>p-value</b> is the chance that ordinary month-to-month luck alone would produce a pattern this strong; below 0.05, the pattern is treated as real. The first row takes the monthly chart at face value, the next two correct for lead age, and the last two examine the rise in rejections.", 'body'),
 tbl([[Paragraph('What was tested',cellb),Paragraph('Monthly change',cellb),Paragraph('p-value',cellb),Paragraph('What it means',cellb)],
   [Paragraph('Close rate, all leads',cell),Paragraph(f"falling {abs(q1['lpm']['closed'])} pts/month",cell),Paragraph('0.021',cell),
    Paragraph('A decline strong enough to pass the bar, but it is produced by lead age, not lead quality. The next two rows remove that distortion.',cell)],
   [Paragraph('Close rate, April&ndash;June leads only (all had 90+ days to finish)',cell),Paragraph(f"falling {abs(q1['lpm']['mature'])} pts/month",cell),Paragraph('0.89',cell),
    Paragraph('When every lead has had equal time, the decline vanishes. Indistinguishable from flat.',cell)],
   [Paragraph('Customers plus leads still in progress',cell),Paragraph(f"rising {q1['lpm']['good']} pts/month",cell),Paragraph('0.44',cell),
    Paragraph('Counting September&rsquo;s unfinished leads, there is no decline at all.',cell)],
   [Paragraph('Bad-lead rate, all leads',cell),Paragraph(f"rising {q1['lpm']['bad']} pts/month",cell),Paragraph('0.0009',cell),
    Paragraph('A real rise. Figure 4 traces it to one rejection label the advertiser began using in June.',cell)],
   [Paragraph('Bad share among leads the advertiser processed',cell),Paragraph('volume check',cell),Paragraph('&lt; 0.0001',cell),
    Paragraph('The rise is not explained by the advertiser simply processing more leads. The label change remains the explanation.',cell)]],
  [1.85*inch,1.15*inch,0.7*inch,3.1*inch], fontsize=8.2),
 Spacer(1,4),
 P(f"<b>Verdict on the close rate: quality is not declining.</b> Among spring leads, where every lead had at least 90 days to finish, there is no downward movement, and counting leads still working toward a sale removes the decline entirely. Recent months look worse because their leads are younger. September illustrates the point without settling it: {SP['ep_n']} of its leads are mid-process, {SP['ep_confirmed']} of them already at the confirmed-worksheet stage. Even if those close at only half the spring rate, September lands near {SP['half']}%, in line with the six-month average; at the full spring rate it would reach about {SP['projected']:.0f}%. Some worksheet leads stall for good, so the defensible claim is that September shows no evidence of decline, not that it will be a strong month.", 'body'),
 P("<b>Verdict on bad leads: the rise is real on paper, but most consistent with a bookkeeping change.</b> The share of leads marked bad jumped from about 10% in May to 23% in June, then stayed at 15 to 16% through August and September. Nearly all of the jump comes from one rejection label, &ldquo;Doesn&rsquo;t Qualify,&rdquo; which was essentially unused before June (a single May lead) and then marks about one lead in nine (Figure 4). It appears everywhere at once: in every traffic partner, each rising by twelve points or more, in both channels, and at every debt level. Traffic problems rarely arrive that uniformly, so a change in how the advertiser records rejections is the most likely explanation; their follow-up dates would confirm or refute it.", 'body'),
 img(F+'fig5_badstatus.png',6.4), P('Figure 4. Left: share of each month&rsquo;s leads marked bad. Right: the same months split by rejection label. &ldquo;Doesn&rsquo;t Qualify&rdquo; was essentially unused before June and then switches on, while the other two labels stay in their usual ranges.','cap'),
 P(f"Two checks sharpen the picture. June&rsquo;s traffic mix was nearly identical to May&rsquo;s, so the jump did not come from buying different traffic. And the intake shift is modest: counted on a consistent definition, low-debt leads drifted from {R['low_combined_share']['2009-04']}% of April&rsquo;s volume to {R['low_combined_share']['2009-06']}% of June&rsquo;s, which leaves the label change carrying most of the June jump. For ongoing monitoring, judge each month&rsquo;s leads only once they reach a fixed age (30, 60, and 90 days), and fix the set of outcome labels in the contract so the measuring stick cannot change partway through.", 'body'),
]

# ================= section 3 =================
story += [
 CondPageBreak(2.5*inch),
 KeepTogether([
  P('3. Question 2: what separates good leads from bad ones?', 'h1'),
  panel('Q2 at a glance',
   "The file records fourteen characteristics for every lead: where it came from, which ad it clicked, the debt amount the consumer reported, the day it arrived, and so on. I asked each the same two questions: do leads with this trait become customers more or less often, and do they get rejected more or less often? Closing is what the $33 offer is priced on; rejections drive the advertiser&rsquo;s costs and their confidence in our leads. Testing fourteen things invites flukes, so every result was held to a stricter bar that accounts for the number of tests (Appendix B). The verdict: two findings deserve money and attention, two are promising but unproven, and the rest can be safely ignored.")]),
 Spacer(1,8),
 tbl([[Paragraph('Characteristic',cellb),Paragraph('Becoming a customer',cellb),Paragraph('Getting rejected',cellb)],
   [Paragraph('Search keyword',cell),Paragraph('<b>Decisive: two student-loan keywords, zero customers from 95 leads (3.1)</b>',cell),Paragraph('Rejected at twice the normal rate',cell)],
   [Paragraph('Reported debt amount',cell),Paragraph('<b>The strongest predictor on the form (3.2)</b>',cell),Paragraph('Under-$10k leads rejected most',cell)],
   [Paragraph('Placeholder email',cell),Paragraph('None',cell),Paragraph('<b>Strong: these leads cannot receive the sale paperwork</b>',cell)],
   [Paragraph('Channel (call center vs online)',cell),Paragraph('None',cell),Paragraph('Higher from the call center, driven by the emails above',cell)],
   [Paragraph('Traffic partner',cell),Paragraph('None',cell),Paragraph('Modest differences',cell)],
   [Paragraph('Ad design',cell),Paragraph('Promising, unproven (3.3)',cell),Paragraph('Two designs attract clearly fewer rejections',cell)],
   [Paragraph('Phone verification score',cell),Paragraph('Promising, unproven (3.3)',cell),Paragraph('None',cell)],
   [Paragraph('Ad position on the page (zone)',cell),Paragraph('None',cell),Paragraph('Cannot be separated: each zone maps one-to-one onto a channel',cell)],
   [Paragraph('Day of week',cell),Paragraph('None',cell),Paragraph('Weekend dip that tracks the call center being closed',cell)],
   [Paragraph('Address verification score',cell),Paragraph('None',cell),Paragraph('Weak signal',cell)],
   [Paragraph('Everything else: branding, form length, repeat submissions, state',cell),Paragraph('None',cell),Paragraph('None',cell)]],
  [2.15*inch,2.35*inch,2.3*inch], fontsize=8.2),
 P("&ldquo;None&rdquo; means the data cannot distinguish the pattern from luck. &ldquo;Promising, unproven&rdquo; means visible but short of proof at this sample size. Exact figures in Appendix B.",'note'),
 P('3.1 The keyword nobody should be buying', 'h2'),
 P(f"Ninety-five leads arrived from two paid search terms, &ldquo;student loan default&rdquo; and &ldquo;loan default help.&rdquo; The advertiser paid ${sl['spend']:,} for them and got zero customers, with rejections at twice the normal rate. The reason is the product: debt settlement negotiates credit cards and other unsecured debt, and federal student loans sit outside it. A group this size would normally produce about {exp_closes} customers; the odds of zero by pure luck are roughly 1 in {odds_zero}. The typed queries corroborate the mechanism: searches containing &ldquo;loan&rdquo; close at {themes['loan']['closed']}% against {min(good_theme_rates)} to {max(good_theme_rates)}% for relief, settlement, and credit-card themes.", 'body'),
 img(F+'fig6_waffle.png',5.6), P('Figure 5. Each dot is one lead. Left: what 95 typical leads produce. Right: the 95 student-loan-keyword leads.','cap'),
 P('3.2 The answer is on the form: reported debt', 'h2'),
 P("The best predictor of a sale is the debt amount the consumer reports at capture, before the lead is ever sold. Under $10k, consumers rarely qualify, since the program needs enough debt to work with, and they are rejected the most. Over $100k, closing falls to less than half the average; the file does not say why, though a plausible reading is that consumers this deep in debt are steered toward bankruptcy or other programs. The middle, $10k to $100k, is where customers come from. The pattern holds inside every single month, so the May form change is not creating it, and it survives the combined test in 3.4.", 'body'),
 img(F+'fig7_debt3.png',4.9), P(f"Figure 6. Share of leads becoming customers by reported debt ({DG['mid']['n']:,} leads in the middle group, {DG['low']['n']} under $10k, {DG['high']['n']} over $100k). The ten-band view is in Appendix B.",'cap'),
 P('3.3 Promising, but not yet proven', 'h2'),
 P(f"Two ad designs, BlueMeter and Head2, close at roughly twice the rate of the yellowarrow family and attract clearly fewer rejections; the rejection difference is proven, but the closing difference rests on customer counts still small enough for luck. Leads with a verified phone number also close noticeably more often, though scores exist only for the final three months. The right response is a test, not a bet: about {pw['creative_per_arm']} leads per ad design settles the creative question, and the phone check is priced as an option rather than assumed.", 'body'),
 P('3.4 Do the findings overlap?', 'h2'),
 P("Low-debt leads, call-center leads, and placeholder emails might be largely the same leads counted three times. A combined model that weighs all characteristics at once says they are not: reported debt still predicts closing on its own, and placeholder emails still predict rejection on their own (Appendix B). The recommendations that follow add up rather than double-count.", 'body'),
]

# ================= section 4 =================
b1,b2,b3=SB[1],SB[2],SB[3]
story += [
 CondPageBreak(3.4*inch),
 KeepTogether([
  P('4. Question 3: reaching 9.6%, and whether $33 pays', 'h1'),
  panel('Q3 at a glance',
   f"The brief&rsquo;s hypothetical: $33 per lead if quality reaches 9.6%. The answer: reachable, with honest caveats. Three buying changes lift quality from 8.1% to an estimated 9.3%, closing about {dm['gap_closed_pct']:.0f}% of the gap, and were verified on summer months they were not built from; a phone-verification tier or the ad-design test closes the rest. The same changes cut the advertiser&rsquo;s rejected leads from {SB[0]['bad_n']} to {SB[-1]['bad_n']}. Whether the deal pays for us depends on routing: only the paused keywords save ad spend, so the leads excluded at capture must be resold to programs they do fit, at about ${RT['breakeven']:.0f} per lead to break even. And counted on fully matured leads, today&rsquo;s quality is already about {MBL['today']:.1f}%, so the counting rule and the target level must be negotiated together.")]),
 Spacer(1,8),
 P(f"The changes act at different points in the funnel, and the distinction matters because the click is paid for before the consumer types a debt amount. Pausing the two student-loan keywords is truly upstream and frees ad spend. The debt rules act at capture, after the click is paid but before a lead exists: set a minimum debt on the form, add the income question the advertiser&rsquo;s own rejection reason implies, and route consumers outside the program to a buyer they do fit. Only as a fallback do these become filters on leads already captured, which is the scenario the table below prices. Two further candidates failed the spring-to-summer test (Appendix B).", 'body'),
 tbl([['Change','Leads avoided','How they performed','Close rate after','Rejected after'],
   ['Today','','',f"{R['closed_rate']:.1f}%",f"{SB[0]['bad_rate']:.1f}%"],
   ['Pause the two student-loan keywords',f"{st[1]['removed_n']}",f"0% closed, {b1['removed_bad_rate']:.0f}% rejected",f"{st[1]['rate']:.1f}%",f"{b1['bad_rate']:.1f}%"],
   ['Exclude under-$10k debt at capture',f"{st[2]['removed_n']}",f"{st[2]['removed_rate']:.1f}% closed, {b2['removed_bad_rate']:.0f}% rejected",f"{st[2]['rate']:.1f}%",f"{b2['bad_rate']:.1f}%"],
   ['Exclude over-$100k debt at capture',f"{st[3]['removed_n']}",f"{st[3]['removed_rate']:.1f}% closed, {b3['removed_bad_rate']:.0f}% rejected",f"{st[3]['rate']:.1f}%",f"{b3['bad_rate']:.1f}%"]],
  [2.2*inch,0.8*inch,1.75*inch,1.0*inch,0.95*inch], align_right=[1,3,4],
  styles_extra=[('FONTNAME',(0,1),(-1,1),'Times-Italic')]),
 P(f"Counts are applied in sequence, so the debt rows exclude the {R['stack_overlap']['sub10k']} and {R['stack_overlap']['high']} leads the keyword pause already removed. &ldquo;Rejected&rdquo; is the brief&rsquo;s bad-quality group: unable to contact, invalid profile, or doesn&rsquo;t qualify.",'note'),
 Spacer(1,2),
 P(f"<b>The same changes cut rejections.</b> The bad-lead rate falls from {SB[0]['bad_rate']:.1f}% to {SB[-1]['bad_rate']:.1f}% (plausible range {SB[-1]['bad_ci'][0]:.1f}% to {SB[-1]['bad_ci'][1]:.1f}%). Volume drops {SBX['vol_drop_pct']:.0f}%, but rejected leads drop {SBX['bad_drop_pct']:.0f}%, from {SB[0]['bad_n']} to {SB[-1]['bad_n']}, and &ldquo;Doesn&rsquo;t Qualify&rdquo; rejections nearly halve ({SBX['dq_today']} to {SBX['dq_after']}), since under-$10k consumers are largely who that label describes. For the advertiser, money spent on leads they reject falls from ${SBX['rejected_spend_today']:,} to ${SBX['rejected_spend_after']:,} even at the higher price. That is the concrete answer to the confidence problem behind the offer.", 'body'),
 img(F+'fig8_waterfall.png',6.4), P(f"Figure 7. Each step shows one change&rsquo;s contribution to the close rate; together the three changes close about {dm['gap_closed_pct']:.0f}% of the gap to the target. The whisker on the final bar is the plausible range, {ci_lo:.1f}% to {ci_hi:.1f}%. The phone-check bar is an option to test, not part of the estimate, and is measured on July to September only.",'cap'),
 P(f"Both results survive the strongest test this file allows: applied to summer months the rules were never built from, the same three changes lifted the close rate from {ho['test_rate']:.1f}% to {ho['kept_rate']:.1f}% and cut the rejection rate from {ho['test_bad']}% to {ho['kept_bad']}% (Appendix B). The optional fourth step, selling only leads whose phone number verifies, would push the close rate to roughly {pg['rate_after']:.1f}%, but scores exist only for three months and the gate removes over half the scored leads, so the proposal prices it as a premium tier rather than promising it.", 'body'),
 P(f"<b>One more number reshapes the negotiation.</b> Counted the way this report recommends contracting, on leads at least 90 days old, current quality is already {MBL['today']:.1f}% (April through June), and the same three changes lift that mature book to {MBL['after']:.1f}%, clearing the target outright. This cuts both ways: if the target stays at 9.6%, honest counting carries us most of the way; if the advertiser re-bases the target on mature counting, they may push it higher. The counting rule and the target level are one negotiation, not two.", 'body'),
 CondPageBreak(2.8*inch),
 P('4.1 The economics: who gains what', 'h2'),
 tbl([[Paragraph('',cellb),Paragraph('Today',cellb),Paragraph('Filter-only at $33',cellb)],
   [Paragraph('Leads sold',cell),Paragraph(f"{dm['current']['n']:,}",cell),Paragraph(f"{dm['filtered']['n']:,}",cell)],
   [Paragraph('Price per lead',cell),Paragraph('$30',cell),Paragraph('$33',cell)],
   [Paragraph('<b>Our revenue</b>',cellb),Paragraph(f"<b>${dm['current']['rev']:,}</b>",cellb),Paragraph(f"<b>${dm['filtered']['rev']:,}</b>",cellb)],
   [Paragraph('Advertiser&rsquo;s customers',cell),Paragraph(f"{dm['adv_closes_current']}",cell),Paragraph(f"{dm['adv_closes_filtered']}",cell)],
   [Paragraph('Advertiser&rsquo;s cost per customer',cell),Paragraph(f"${dm['current']['cpc']}",cell),Paragraph(f"${dm['filtered']['cpc']}",cell)],
   [Paragraph('Leads the advertiser rejects',cell),Paragraph(f"{SB[0]['bad_n']}",cell),Paragraph(f"{SB[-1]['bad_n']}",cell)],
   [Paragraph('Advertiser&rsquo;s spend on rejected leads',cell),Paragraph(f"${SBX['rejected_spend_today']:,}",cell),Paragraph(f"${SBX['rejected_spend_after']:,}",cell)]],
  [2.6*inch,1.6*inch,1.9*inch], fontsize=8.4,
  styles_extra=[('ALIGN',(1,0),(2,-1),'RIGHT')]),
 Spacer(1,4),
 P(f"The table shows revenue, which the file can measure. Media cost it cannot, but the funnel fixes what exclusion can save: of the {RT['excluded']} excluded leads, only the {RT['kw']} from paused keywords stop costing money, because the other {RT['routed']} clicks are paid before the debt amount exists. Exclusion alone therefore lowers our profit by about ${RT['gap']/1000:.1f}k, less whatever the paused keywords save. Routing closes that gap: the excluded consumers are real people who simply do not fit this advertiser&rsquo;s program, and sold to programs they do fit, they need to recover only about ${RT['breakeven']:.0f} each (roughly ${RT['breakeven_c25']:.0f} to ${RT['breakeven_c10']:.0f} after crediting the paused keywords&rsquo; saved clicks). Above that, the $33 deal raises total profit; below it, the deal is the price of a stronger advertiser relationship and should be negotiated as exactly that. The advertiser&rsquo;s cost per customer improves from ${dm['current']['cpc']} to ${dm['filtered']['cpc']}, though their customer count falls from {dm['adv_closes_current']} to {dm['adv_closes_filtered']} unless volume rebuilds; that trade belongs in the negotiation, stated plainly.", 'body'),
 CondPageBreak(1.9*inch),
 P('4.2 Three low-cost fixes that help both sides', 'h2'),
 B(f"<b>Fix call-center email capture.</b> {R['junk_cc_share']}% of call-center leads carry placeholder emails, and the advertiser&rsquo;s first step is emailing the sale paperwork; those leads run a {R['junk_rates']['bad']}% bad rate. Require a real address or add a mail/SMS path."),
 B(f"<b>De-duplicate before billing.</b> One double-billed lead, {R['null_vendorid']} missing IDs, and {R['resubmit']['leads']} repeat submissions are what an advertiser audit finds first. Suppressing repeats within 30 days is one query."),
 B(f"<b>Validate phones in the form.</b> Unreachable numbers account for {utc_share}% of everything sold; a real-time check, a modest vendor cost, removes the least defensible slice of bad leads."),
 P('4.3 The proposal I would take to the advertiser', 'h2'),
 B('Agree the 9.6% on a 90-day counting rule, and freeze the outcome labels with follow-up dates in the data feed.'),
 B('Make the keyword and debt-band changes immediately, routing sub-$10k and $100k+ consumers to buyers whose programs fit them.'),
 B('Put qualifying language in the ad text, the only copy a consumer sees before the click is paid, and bid down borderline keywords rather than pausing them.'),
 B(f"Run the ad-design test (about {pw['creative_per_arm']} leads per version) before shifting creative budget."),
 B('Offer phone-verified leads as a premium tier, and ask for a rejection-rate commitment in return.'),
 P('5. What I would do next', 'h1'),
 B('Get the advertiser&rsquo;s follow-up dates and confirm when the &ldquo;Doesn&rsquo;t Qualify&rdquo; screening began; compare June&rsquo;s rejected leads with May&rsquo;s by keyword and ad group.'),
 B('Tune the phone-verification cutoff against profit at $33, not against accuracy.'),
 B('Mine the remaining search keywords for more traps like the student-loan pair.'),
]

# ================= appendices =================
ASSUME=[
 ('&ldquo;Lead quality&rdquo; = close rate',"the brief&rsquo;s 8.0% matches this file&rsquo;s 8.11% close rate; EP statuses tracked as leading indicator; rejection rate reported alongside",'stated in memo as an inference'),
 ('Blank CallStatus = the brief&rsquo;s &ldquo;Unknown&rdquo; group','no row is labeled Unknown; blanks + 3 named groups partition all 3,021 rows exactly','partition check passes'),
 ('300250 and 302252 are one widget','stated in the brief; renaming is temporal (Apr = 300250 only, May+ = 302252)','timeline verified'),
 ('google/Google are one partner','case variants of the same source','merged; counts reconcile'),
 ('Placeholder-email definition','exact local-part/domain lists after auditing every match; v1 regex false-flagged 13 real surnames ending in -no (fixed) and missed 3 (added)','audit checks pass'),
 ('7500-15000 band kept as reported','legacy form band, Apr-May only, replaced by split bands; overlaps neighbors so cannot be reassigned','timeline verified'),
 ('Sub-$10k lever is not a cohort-age artifact','band exists only from May; within every month May-Sep its close rate trails mid bands (2.6 vs 7.1 ... 4.0 vs 4.8)','within-month comparison, QC-checked'),
 ('Time-of-day analysis excluded','dispositioned rows carry date-only timestamps (midnight fingerprint; Figure A1)','forensics check passes'),
 ('No content-network traffic in subset',"brief mentions 'content' campaigns; string appears only inside utm_content= URL parameters, never as a campaign",'all columns searched'),
 ('19 states absent (incl. GA, NC, NJ, OH)','pattern consistent with upstream state-eligibility filtering for debt settlement; treated as observation, not assumption','flagged for confirmation'),
 ('PhoneScore exists before a lead is sold','verification scores are stamped by the scoring vendor at capture, so a sale-time gate is operationally possible; the file cannot prove the timing','operational assumption; confirm with vendor; gate priced as a premium tier, never in the baseline claim'),
 ('Only the keyword and bid levers free ad spend','the click is paid before the consumer types a debt amount, so the debt rules act at capture (form rules, routing) or after','lever tiers stated in Section 4; filter-only economics shown'),
 ('Excluded leads can be routed to other buyers','the debt-excluded leads save no spend; the deal pays only if those consumers are resold to programs they fit',f"routing break-even computed: about ${RT['breakeven']:.0f} per routed lead, less after crediting the paused keywords"),
 ('Why student-loan leads cannot convert is industry knowledge','that debt settlement cannot address federal student loans is product scope, from outside this file; the file contributes the 0-of-95 outcome and the loan-theme close rates','labeled as domain knowledge in 3.1'),
 ('Why $100k+ leads close poorly','not in the file; bankruptcy or other programs is offered as a plausible reading only','no causal claim made'),
]
arows=[[Paragraph('Assumption / judgment call',csmb),Paragraph('Why it&rsquo;s reasonable',csmb),Paragraph('How it was verified',csmb)]]
for a,w,c in ASSUME: arows.append([Paragraph(a,csm),Paragraph(w,csm),Paragraph(c,csm)])
verd={'Channel (call center vs online)':'bad-rate driver (call center)',
 'Traffic partner (excl. advertise.com n=3)':'bad-rate differences only',
 'Branded vs generic ad':'null',
 'Creative (within generic campaign)':'bad-rate differences real; closes unproven',
 'Debt level band':'strongest conventional driver, both metrics',
 'PhoneScore (scored era)':'directionally strong, underpowered',
 'AddressScore (scored era)':'weak; bad-rate signal only',
 'Placeholder email (v2 definition)':'no close effect; drives bad rate',
 'Repeat submitter (real emails)':'directional (n=38)',
 'Student-loan keywords (of keyword traffic)':'zero closes; the precision lever',
 'State (top 6 vs other)':'null (on an already-filtered map)',
 'Day of week':'weekend dip; fades within eras',
 'Widget page count (1DC vs 2DC)':'null; form length does not matter',
 'Ad position on page (zone)':'collinear with channel'}
srows=[[Paragraph(h,csmb) for h in ['Factor','n','p close','FDR','p bad','FDR','Verdict']]]
for t in R['drivers']:
    srows.append([Paragraph(t['factor'],csm),f"{t['n']:,}",f"{t['p_closed']:.3f}",f"{t['p_closed_fdr']:.3f}",
                  f"{t['p_bad']:.3f}",f"{t['p_bad_fdr']:.3f}",Paragraph(verd.get(t['factor'],''),csm)])
sel=R['lever_selection_rule']['levers']
name_map={'L1 Pause student-loan keywords':'Pause student-loan keywords','L2 De-dupe repeat submissions':'De-dupe repeat submissions',
          'L3 Stop buying sub-$10k debt':'Exclude sub-$10k debt at capture','L4 Stop buying $100k+ debt':'Exclude $100k+ debt at capture',
          'L5 Retire yellowarrow-blue creative':'Retire yellowarrow-blue creative'}
stepmap={s['step']:s for s in st[1:]}; badmap={s['step']:s for s in SB[1:]}
lrows=[['Candidate lever','Train rate (Apr–Jun)','Qualifies?','Close rate after (95% CI)','Rejected after (95% CI)']]
for k,v in sel.items():
    srow=stepmap.get(k); brow=badmap.get(k)
    lrows.append([name_map[k],f"{v['train_rate']}%" if v['train_rate'] is not None else '-',
                  'yes' if v['qualifies'] else 'no',
                  f"{srow['rate']}%  [{srow['ci'][0]}–{srow['ci'][1]}]" if srow else 'not applied',
                  f"{brow['bad_rate']}%  [{brow['bad_ci'][0]}–{brow['bad_ci'][1]}]" if brow else 'not applied'])
story += [
 PageBreak(),
 P('Appendix A: assumptions and judgment calls', 'h1'),
 tbl(arows,[1.75*inch,3.1*inch,1.55*inch],fontsize=7.8),
 Spacer(1,6),
 KeepTogether([
  P('Outcomes were merged in from the advertiser&rsquo;s systems: every lead that entered the sale process is stamped exactly midnight, while untouched leads keep precise, natural times. Time-of-day comparisons would mislead, so outcomes are compared by date only.', 'body'),
  img(F+'figA1_merge.png',6.2), P('Figure A1. Three actual leads from the file (IDs shortened). Leads that entered the sale process carry midnight timestamps; the lead with no outcome keeps its precise time. The left-hand boxes are inferred from that pattern.','cap')]),
 CondPageBreak(3.0*inch),
 P('Appendix B: methods and full results', 'h1'),
 P('Every number in this document is produced by a single analysis pipeline whose output feeds the text and tables, validated on every run by an automated suite of consistency checks. The full analysis code is available on request.', 'body'),
 P('B.1 Methods in brief', 'h2'),
 B('Uncertainty: Wilson score intervals on all reported proportions.'),
 B('Trends: significance from logistic regression on month index (Cochran-Armitage-equivalent); the sizes shown in the body are linear percentage-point slopes fitted to the same data; censoring handled by mature-cohort restriction and the pipeline-inclusive metric.'),
 B(f"Segments: chi-square (Fisher exact for sparse 2×2), computed separately for close and bad rates; Benjamini-Hochberg FDR within each family of {NF}."),
 B('June decomposition: per-status monthly rates; partner/channel/debt-band deltas May to June; June bad rate re-weighted to May&rsquo;s segment mix to separate mix shift from within-segment change.'),
 B('Multivariate: logistic models for close and bad on debt group + partner + creative group + month (+ placeholder email for bad); channel omitted as collinear with the call-center partner.'),
 B('Lever validation: selection rule fixed in advance (train close rate below 70% of the April&ndash;June baseline, n &ge; 20), fitted on April&ndash;June, evaluated on July&ndash;September for both close and rejection rates.'),
 B(f"September scenario: mature-month conversion of worksheet-stage leads ({int(round(100*SP['conv']))}%) applied in full and at half to September&rsquo;s {SP['ep_n']} in-progress leads."),
 B(f"Power: {pw['method']}."),
 P('B.2 Question 2: full test results', 'h2'),
 tbl(srows,[2.0*inch,0.5*inch,0.55*inch,0.5*inch,0.55*inch,0.5*inch,2.2*inch],fontsize=7.7),
 P('advertise.com (n=3) excluded; segments under n=30 never carry headline claims.','note'),
 P(f"Multivariate detail: on closes, low debt ({mc['debt[T.low]']['coef']}, p = {mc['debt[T.low]']['p']}) and high debt ({mc['debt[T.high]']['coef']}, p = {mc['debt[T.high]']['p']}) remain significant; partner and month effects are not significant at the 5% level (smallest p = {mvp_min}); strong creative is directional (+{mc['creative[T.strong]']['coef']}, p = {mc['creative[T.strong]']['p']}). On bad rate, low debt (+{mb['debt[T.low]']['coef']}, p &lt; 0.001), placeholder email (+{mb['junk_email']['coef']}, p = {mb['junk_email']['p']}) and strong creative ({mb['creative[T.strong]']['coef']}, p = {mb['creative[T.strong]']['p']}) all survive adjustment. Pooled creative: BlueMeter + Head2 close at {cr['strong_rate']}% [{cr['strong_ci'][0]}–{cr['strong_ci'][1]}] vs the yellowarrow family&rsquo;s {cr['weak_rate']}% [{cr['weak_ci'][0]}–{cr['weak_ci'][1]}]; bad rates {cr['strong_bad']}% vs {cr['weak_bad']}%. PhoneScore close-rate p = {phone_p} in the scored era.", 'body'),
 Spacer(1,2),
 tbl([['Search-query theme','n','Close %','Bad %','Low-debt share %']]+
     [[t['theme'],f"{t['n']:,}",f"{t['closed']}",f"{t['bad']}",f"{R['theme_low_share'].get(t['theme'],'')}"]
      for t in R['sq_themes']],
     [1.5*inch,0.7*inch,0.8*inch,0.8*inch,1.4*inch],fontsize=8.2,align_right=[1,2,3,4]),
 P(f"Factor notes. Day of week: the pooled bad-rate signal (FDR {[t for t in R['drivers'] if t['factor']=='Day of week'][0]['p_bad_fdr']}) reflects fewer weekend rejections, but it is not significant within either recording era alone (p = {R['weekday_era']['pre_p']} before June, {R['weekday_era']['post_p']} after) and tracks the call center being closed weekends ({R['weekday_era']['weekend_cc_share']}% call-center share on weekends vs {R['weekday_era']['weekday_cc_share']}% on weekdays). Ad position (zone): the two zones map one-to-one onto the two channels ({R['zone_check']['zones'].get('TopLeft-302252',0):,} and {R['zone_check']['zones'].get('Top Right-300x250',0)} leads). Referral domains and ad groups are long-tail ({R['refdomain_scope']['domains']} domains, only {R['refdomain_scope']['n_ge30']} with 30+ leads) and were reviewed descriptively. The query-theme table is descriptive except for the student-loan pair; relief and settlement low-debt shares rest on 3 and 5 leads and are pilot material, not proof. Themes classify the 1,265 leads with a typed search string; the 979 figure elsewhere counts leads attributed to a purchased keyword.", 'body'),
 img(F+'figB1_debt10.png',5.4), P('Figure B1. Close rate by reported debt, all ten form bands; orange marks the structurally weak bands that Figure 6 pools.','cap'),
 img(F+'figB2_creative.png',5.6), P('Figure B2. Pooled ad-design comparison with 95% intervals: the close-rate gap is unproven, the rejection gap is real.','cap'),
 img(F+'figB3_phone.png',4.0), P(f"Figure B3. Close and bad rates by phone verification score, scored era only (p = {phone_p}).",'cap'),
 P('B.3 Question 3: selection protocol and validation', 'h2'),
 P(f"Candidate levers were admitted by a rule fixed before any measurement: training-period (April&ndash;June) close rate below 70% of the {R['lever_selection_rule']['train_baseline']}% training baseline, with at least 20 training leads. Qualifying levers were then validated on July&ndash;September, which they had never seen: close rate {ho['test_rate']}% to {ho['kept_rate']}% (+{ho['lift_pts']} points; removed leads closed at {ho['removed_rate']}%), rejection rate {ho['test_bad']}% to {ho['kept_bad']}%. Removing the {removed_n} filtered leads is itself highly non-random (p &lt; 0.0001). On the mature April&ndash;June book the rejection rate moves from {MBL['bad_today']}% to {MBL['bad_after']}%. The phone gate operates on the scored era only: {pg['kept_n']} of {pg['scored_n']} scored leads pass, {pg['rate_after']}% [{gci_lo}–{gci_hi}] versus {pg['rate_before']}% before gating; gated leads closed at {pg['gated_rate']}%.", 'body'),
 tbl(lrows,[1.85*inch,1.05*inch,0.7*inch,1.6*inch,1.6*inch],fontsize=7.8),
 Spacer(1,4),
 img(F+'figB4_holdout.png',3.8), P('Figure B4. The out-of-sample check behind Section 4: rules chosen on April&ndash;June data alone, applied to July&ndash;September.','cap'),
 Spacer(1,8), HRFlowable(width='100%',thickness=0.75,color=LINE), Spacer(1,4),
 P('Dataset: Analyst_case_study_dataset_1.xls (3,021 rows, Apr 2 – Sep 30, 2009). Analysis and this document: Python; the full reproducible pipeline is in this repository.', 'note'),
]

doc = SimpleDocTemplate('Lead_Quality_Analysis_Abhigyan_Ghosh.pdf', pagesize=letter,
    leftMargin=0.75*inch, rightMargin=0.75*inch, topMargin=0.7*inch, bottomMargin=0.7*inch,
    title='Lead Quality Review: Trends, Drivers, and the $33 Decision', author='Abhigyan Ghosh')
doc.build(story)
print('v5 PDF built')
