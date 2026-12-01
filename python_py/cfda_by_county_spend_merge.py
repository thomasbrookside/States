import csv

import pandas as pd

from pathlib import Path

spendFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\cfda_by_county_spend.csv')
destFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\cfda_by_county_spend_merge.csv')
fipsFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\FIPS_State_Codes.csv')
countyFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\FIPS_County_Codes.csv')
namesFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\US_County_FIPS_Names.csv')

df1 = pd.read_csv(fipsFile, converters={i: str for i in range(0, 100)})
df2 = pd.read_csv(countyFile, converters={i: str for i in range(0, 100)})

df3 = pd.merge(df1, df2, on = 'State')

df3["FIPS_County"] = df3["FIPS Code"] + df3["County"]
df3["State_County"] = df3["State"] + df3["County"]

df4 = pd.read_csv(spendFile, dtype={' County': object})
df4["State_County"] = df4[" State"] + df4[" County"]

df5 = pd.merge(df3, df4, on = 'State_County')

df6 = pd.read_csv(namesFile, dtype={'FIPS': object})
df6.rename(columns = {'FIPS':'FIPS_County', 'Name':'County_Name'}, inplace = True)

df7 = pd.merge(df5, df6, on = 'FIPS_County')
df7.rename(columns = {'FIPS_County':'id', ' Amount':'Amount'}, inplace = True)

df8 = df7[['id', 'Amount', 'County_Name', 'Code']].copy()
df8.set_index('id', inplace = True)

df9 = df8[df8['Amount'] >= 0] 

df9.to_csv(destFile)