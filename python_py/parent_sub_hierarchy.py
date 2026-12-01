import csv

import pandas as pd

from pathlib import Path

parentFile = Path(r'C:\inetpub\wwwroot\assistance_listings\t_parent_meta.csv')
subagencyFile = Path(r'C:\inetpub\wwwroot\assistance_listings\t_subagency_meta.csv')
programFile = Path(r'C:\inetpub\wwwroot\assistance_listings\t_program_agencies_meta.csv')
destFile = Path(r'C:\inetpub\wwwroot\assistance_listings\t_parent_subagency_merge.csv')
cfdaFile = Path(r'C:\inetpub\wwwroot\assistance_listings\t_parent_subagency_cfda.csv')
spendFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\cfda_by_state_spend.csv')
statesFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\FIPS_State_Codes.csv')
codeFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\cfda_by_state_spend_merge.csv')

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

df7 = pd.read_csv(spendFile)

df8 = pd.merge(df6, df7, on = 'Code')

df9 = df8[df8['Amount'] >= 0] 

df9.rename(columns = {'State':'state', 'Amount': 'value', 'Parent Shortname': 'Shortname'}, inplace = True) 

df10 = pd.read_csv(statesFile, dtype={'FIPS Code': object})
df10.rename(columns = {'State':'state', 'FIPS Code': 'FIPS_Code', 'State Name': 'state_name'}, inplace = True) 

df11 = pd.merge(df9, df10, on = 'state')
df11.set_index('Code', inplace = True)

df11.to_csv(codeFile)
