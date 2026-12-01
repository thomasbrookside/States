import csv

import pandas as pd

from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / 'data_results'
ASSISTANCE_DIR = SCRIPT_DIR.parent / 'assistance_listings'

parentFile = ASSISTANCE_DIR / 't_Parent_Meta.csv'
subagencyFile = ASSISTANCE_DIR / 't_Subagency_Meta.csv'
programFile = ASSISTANCE_DIR / 't_Program_Agencies_Meta.csv'
destFile = ASSISTANCE_DIR / 't_Parent_Subagency_Merge.csv'
cfdaFile = ASSISTANCE_DIR / 't_Parent_Subagency_CFDA.csv'
spendFile = DATA_DIR / 'cfda_by_state_spend.csv'
statesFile = DATA_DIR / 'FIPS_State_Codes.csv'
codeFile = DATA_DIR / 'cfda_by_state_spend_merge.csv'

df1 = pd.read_csv(parentFile)
df2 = pd.read_csv(subagencyFile)

df3 = pd.merge(df1, df2, on = 'Parent Shortname')
df3.set_index('Parent Shortname', inplace = True)

df3.to_csv(destFile)

df4 = pd.read_csv(destFile)
df5 = pd.read_csv(programFile, dtype={'Code': object})

df6 = pd.merge(df4, df5, on = 'Federal Agency')
df6.set_index('Federal Agency', inplace = True)

df6.to_csv(cfdaFile)

df7 = pd.read_csv(spendFile, dtype={'Code': str})

# CFDA codes are identifiers; keep them as text on both sides of the merge.
df6['Code'] = df6['Code'].astype(str).str.strip()
df7['Code'] = df7['Code'].astype(str).str.strip()

df8 = pd.merge(df6, df7, on = 'Code')

df9 = df8[df8['Amount'] >= 0].copy()

df9.rename(columns = {'State':'state', 'Amount': 'value', 'Parent Shortname': 'Shortname'}, inplace = True)

df10 = pd.read_csv(statesFile, dtype={'FIPS Code': object})
df10.rename(columns = {'State':'state', 'FIPS Code': 'FIPS_Code', 'State Name': 'state_name'}, inplace = True) 

df11 = pd.merge(df9, df10, on = 'state')
df11.set_index('Code', inplace = True)

df11.to_csv(codeFile)
