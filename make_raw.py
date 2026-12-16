"""Step 0: load the case-study workbook into raw.pkl (text columns kept as object dtype).
The dataset is not included in this repository; place it next to this file."""
import sys, pandas as pd
src = sys.argv[1] if len(sys.argv) > 1 else 'Analyst_case_study_dataset_1_(1).xls'
df = pd.read_excel(src)  # dates parse as datetime, text stays object dtype
df.to_pickle('raw.pkl')
print(len(df), 'rows ->', 'raw.pkl')
