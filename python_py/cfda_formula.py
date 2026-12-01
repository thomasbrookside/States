import xmltodict
import pandas as pd
import csv
import json

from pandas import DataFrame

from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ASSISTANCE_DIR = SCRIPT_DIR.parent / 'assistance_listings'
DATA_DIR = SCRIPT_DIR / 'data_results'
csvFile = ASSISTANCE_DIR / 'AssistanceListings_DataGov_PUBLIC_CURRENT.csv'
holdFile = DATA_DIR / 'formula.txt'
jsonFile = DATA_DIR / 'formula.js'

# Import full dataframe
df = pd.read_csv(csvFile, usecols=['Program Number','Formula and Matching Requirements (101)'], dtype={'Program Number': str,'Formula and Matching Requirements (101)': str})

# Repair odd column names
df.rename(columns = {'Program Number':'Code', 'Formula and Matching Requirements (101)': 'attributes' }, inplace = True) 

# Create empty dataframe to hold the results of data conversion
df_attributes = pd.DataFrame()

# Loop through the data to fill the dataframe
for index in df.index:
    row_json = json.loads(df.attributes[index])
    normalized_row = pd.json_normalize(row_json)
    df_attributes = df_attributes.append(normalized_row)

# Reset the index of the attributes dataframe
df_attributes = df_attributes.reset_index(drop=True)

# Rename bad column names
df_attributes.rename(columns = {'types.formula':'typesformula', 'types.moe':'typesmoe', 'types.matching':'typesmatching', 'formula.title':'formulatitle', 'formula.chapter':'formulachapter', 'formula.part':'formulapart', 'formula.subPart':'formulasubpart', 'formula.publicLaw':'formulapubliclaw', 'formula.description':'formuladescription', 'matching.description':'matchingdescription', 'moe.description':'moedescription'}, inplace = True) 

# Drop the original attributes column
df = df.drop(columns=['attributes'])

# Join the results
df_final = df.join(df_attributes)

# Transform to JSON
df_final.to_json(holdFile, orient='records') 

# Write JSON to JS file
with open(jsonFile, 'w') as new:
    new.write('var formula = ')
    with open(holdFile) as old:
        new.write(old.read())
        new.write(';')
        new.close()
