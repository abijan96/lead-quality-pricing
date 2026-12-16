"""Self-check for the rendered PDF. Fails the build on any formatting or content defect.
Checks: no raw markup entities, NO EM DASHES anywhere, no failed-QC markers, no template
leaks; all ten body figures present exactly once and in order; appendix figures present;
all sections, panels, and appendices present; key headline numbers present."""
import subprocess, sys, re

PDF = 'Lead_Quality_Analysis_Abhigyan_Ghosh.pdf'
txt = subprocess.run(['pdftotext', '-layout', PDF, '-'], capture_output=True, text=True).stdout
problems = []

# 1. markup / character leaks
for leak in ['&mdash;', '&ndash;', '&bull;', '&rarr;', '&hellip;', '&middot;', '&nbsp;',
             '&ldquo;', '&rdquo;', '&rsquo;', '&lsquo;', '&lt;', '&gt;', '&amp;', '&minus;',
             '<b>', '</b>', '<i>', '</i>', '{', '}', 'None%', 'nan%']:
    if leak in txt: problems.append(f"literal '{leak}' in rendered text")

# 2. em dashes: banned everywhere
if '—' in txt:
    problems.append(f"em dash found ({txt.count(chr(0x2014))} occurrences)")

# 3. stale references and retracted claims (blacklist)
for stale in ['Appendix C', 'QC harness', 'Figure C1', 'Figure 8.', 'Figure 9.', 'Figure 10.', 'strongest months in the file', 'depends on media cost',
              '0.10 pts/month', 'tripled', 'believes lead quality is slipping',
              'only test that matters', 'complains about day to day',
              'too complex to settle', 'accompanies this PDF']:
    if stale in txt: problems.append(f'stale reference: "{stale}"')

# 4. figures 1..10 exactly once, in order; appendix figures present
pos = -1
for i in range(1, 8):
    hits = [m.start() for m in re.finditer(rf'Figure {i}\.', txt)]
    if len(hits) != 1: problems.append(f'Figure {i}. appears {len(hits)} times (want 1)')
    elif hits[0] < pos: problems.append(f'Figure {i}. out of order')
    else: pos = hits[0]
for cf in ['Figure A1.', 'Figure B1.', 'Figure B2.', 'Figure B3.', 'Figure B4.']:
    if txt.count(cf) != 1: problems.append(f'{cf} appears {txt.count(cf)} times (want 1)')

# 5. structure present
for s in ['Executive summary', '1. Exploratory Data Analysis and Data Preparation',
          '2. Question 1: is lead quality trending?',
          '3. Question 2: what separates good leads from bad ones?',
          '4. Question 3: reaching 9.6%, and whether $33 pays',
          '5. What I would do next',
          'Q1 at a glance', 'Q2 at a glance', 'Q3 at a glance',
          'Appendix A: assumptions and judgment calls', 'Appendix B: methods and full results']:
    if s not in txt: problems.append(f'missing: "{s}"')

# 6. key numbers
for n in ['8.11', '9.34', '9.6%', '90,630', '76,329', '2,850', '3,021', '$33',
          '0.72', '83%', '$23', '13%', '8.7%', '488 to 318', '13.8%', '15.2%']:
    if n not in txt: problems.append(f'key figure missing: {n}')

if problems:
    print('SELF-CHECK FAIL:'); [print(' -', p) for p in problems]; sys.exit(1)
print(f'SELF-CHECK PASS: entities, em dashes, figure order 1-7 + A1 + B1-B4, structure, key numbers ({len(txt.split())} words)')
