# Lead quality and a pricing decision

An analytics case study for a lead-generation marketplace. The business sells sales leads to a debt-settlement advertiser at $30 each. The brief asked: if the advertiser offered $33 per lead in exchange for lead quality rising from about 8% to 9.6%, could we get there, and would the deal pay?

## The questions

1. Is lead quality getting worse?
2. What drives a lead to close, or to be rejected?
3. Can quality reach 9.6%, and does $33 pay?

## What I found

- **Quality is not declining.** The monthly drop is young leads that have not had time to close. Compared at equal age, the trend is flat. The rise in rejected leads mostly comes from one rejection label the advertiser started using in June, across all traffic at once.
- **The answer is on the form.** The debt amount a consumer reports is the strongest predictor of a sale. Two search keywords bought 95 leads and produced zero customers.
- **9.6% is reachable, with caveats.** Three buying changes lift quality from 8.1% to an estimated 9.3%. They were checked on months they were not built from. Whether $33 pays depends on reselling the excluded leads, and on whether the target is re-based once counting improves.

The pipeline renders a full PDF report from results2.json.

## How it was built

Every number in the report comes from one file, `results2.json`, and every run logs its checks to `qc2.json`.

| Step | File | What it does |
|---|---|---|
| 0 | `make_raw.py` | Loads the case workbook into `raw.pkl` |
| 1 | `pipeline2.py` | All analysis: trend at equal lead age, driver tests with false-discovery control, logistic models, holdout checks. Writes `results2.json` and 33 QC checks |
| 2 | `figs/` | Final charts (`charts*.py` are earlier generators kept for reference) |
| 3 | `build_pdf3.py` | Renders the report from `results2.json` only |
| 4 | `lint_pdf.py` | Fails the build on formatting leaks, missing figures or wrong headline numbers |
| 5 | `verify_claims.py` | Independent audit: re-derives key numbers by different methods and compares them with the JSON and the PDF |

```
pip install pandas scipy statsmodels xlrd matplotlib reportlab pillow
python make_raw.py path/to/dataset.xls
python pipeline2.py
python build_pdf3.py
python lint_pdf.py
python verify_claims.py
```

## Data

The case dataset (3,021 leads, April to September 2009) belongs to the company that provided it and is not included. The code runs against it unchanged.

Tools: Python (pandas, SciPy, statsmodels, matplotlib, ReportLab).

## Licence

The code is under the MIT licence (see LICENSE). The licence covers the code only, not the data.
