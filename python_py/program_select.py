import csv

import pandas as pd

from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ASSISTANCE_DIR = SCRIPT_DIR.parent / 'assistance_listings'
DATA_DIR = SCRIPT_DIR / 'data_results'

programFile = ASSISTANCE_DIR / 't_Program_Meta.csv'
subagencyFile = ASSISTANCE_DIR / 't_Program_Agencies_Meta.csv'
bridgeFile = ASSISTANCE_DIR / 't_Parent_Subagency_CFDA.csv'
spendFile = DATA_DIR / 'cfda_spend.csv'
selectFile = DATA_DIR / 'cfda_select.js'

f = open(selectFile, "w")
f.write("var cfda_select = \n")
f.close()

df_p = pd.read_csv(programFile)
df_s = pd.read_csv(spendFile)
df_x = pd.read_csv(subagencyFile)
df_y = pd.read_csv(bridgeFile)

df_s = df_s[df_s['Amount'] >= 0] 

df_p = df_p.astype(str) 
df_s = df_s.astype(str) 
df_x = df_x.astype(str) 
df_y = df_y.astype(str) 

df_join = pd.merge(df_p, df_s, on='Code', how='inner')

df_join.rename(columns = {'Program Title':'Title'}, inplace = True) 

df_x_join = pd.merge(df_join, df_x, on='Code', how='inner')

df_y_join = pd.merge(df_x_join, df_y, on='Code', how='inner')

x = df_y_join.to_json(orient='records')

f = open(selectFile, "a")
f.write(x)
f.close()

f = open(selectFile, "a")
f.write(";")
f.close()
