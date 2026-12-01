import requests
import pandas as pd
import json
import csv

from pathlib import Path

resultsFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\census_test.csv')

response = requests.get("https://api.census.gov/data/2016/acs/acs5?get=B01001_001E&for=state:*&key=609e209bbaf775fd3f5a75b0fe2389f85c00b204")

data =(response.json())

data.pop(0) 
  
df = pd.DataFrame(data)

df.columns=['Population','State']

df.to_csv(resultsFile, index=False)