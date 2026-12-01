import csv

import pandas as pd

from pathlib import Path

agencyFile = Path(r'C:\inetpub\wwwroot\assistance_listings\t_parent_meta.csv')
selectFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\agency_select.js')

f = open(selectFile, "w")
f.write("var agency_select = \n")
f.close()

df_p = pd.read_csv(agencyFile)

df_p = df_p.astype(str) 

df_p.rename(columns = {'Parent Shortname':'Shortname'}, inplace = True) 

df_p.sort_values(by=['Parent'], inplace=True)

x = df_p.to_json(orient='records')

f = open(selectFile, "a")
f.write(x)
f.close()

f = open(selectFile, "a")
f.write(";")
f.close()