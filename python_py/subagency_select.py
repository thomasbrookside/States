import csv

import pandas as pd

from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
subagencyFile = SCRIPT_DIR.parent / 'assistance_listings' / 't_Subagency_Meta.csv'
selectFile = SCRIPT_DIR / 'data_results' / 'subagency_select.js'

f = open(selectFile, "w")
f.write("var subagency_select = \n")
f.close()

df_p = pd.read_csv(subagencyFile)

df_p = df_p.astype(str) 

df_p.rename(columns = {'Parent Shortname':'Shortname'}, inplace = True) 

df_p.sort_values(by=['SubAgency'], inplace=True)

x = df_p.to_json(orient='records')

f = open(selectFile, "a")
f.write(x)
f.close()

f = open(selectFile, "a")
f.write(";")
f.close()
