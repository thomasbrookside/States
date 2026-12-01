import xmltodict
import pandas as pd
import csv
import json

def csv_to_json(csvFilePath, jsonFilePath):
    jsonArray = []
      
    #read csv file
    with open(csvFilePath, encoding='utf-8') as csvf: 
        #load csv file data using csv library's dictionary reader
        csvReader = csv.DictReader(csvf) 

        #convert each csv row into python dict
        for row in csvReader: 
            #add this python dict to json array
            jsonArray.append(row)
  
    #convert python jsonArray to JSON String and write to file
    with open(jsonFilePath, 'a', encoding='utf-8') as jsonf: 
        jsonString = json.dumps(jsonArray, indent=4)
        jsonf.write(jsonString)

from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ASSISTANCE_DIR = SCRIPT_DIR.parent / 'assistance_listings'
csvFile = ASSISTANCE_DIR / 'AssistanceListings_DataGov_PUBLIC_CURRENT.csv'
destFile = ASSISTANCE_DIR / 'eligibility.csv'
jsonFile = SCRIPT_DIR / 'data_results' / 'eligibility.js'

df = pd.read_csv(csvFile, usecols=['Program Number','Applicant Eligibility (081)', 'Beneficiary Eligibility (082)'], dtype={'Program Number': str,'Applicant Eligibility (081)': str, 'Beneficiary Eligibility (082)': str})

df.rename(columns = {'Program Number':'Code', 'Applicant Eligibility (081)': 'applicant', 'Beneficiary Eligibility (082)': 'beneficiary' }, inplace = True) 
df.set_index('Code', inplace = True)

make_csv_data = df.to_csv(destFile, index = True) 

f = open(jsonFile, "w")
f.write("var eligibility = ")
f.close()

csv_to_json(destFile, jsonFile)

g = open(jsonFile, "a")
g.write(";")
g.close()

