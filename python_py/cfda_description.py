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

csvFile = Path(r'C:\inetpub\wwwroot\assistance_listings\AssistanceListings_DataGov_PUBLIC_CURRENT.csv')
destFile = Path(r'C:\inetpub\wwwroot\assistance_listings\objectives.csv')
jsonFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\cfda_description.js')

df = pd.read_csv(csvFile, usecols=['Program Number','Objectives (050)'], dtype={'Program Number': str,'Objectives (050)': str})

df.rename(columns = {'Program Number':'Code', 'Objectives (050)': 'Objectives'}, inplace = True) 
df.set_index('Code', inplace = True)

make_csv_data = df.to_csv(destFile, index = True) 

f = open(jsonFile, "w")
f.write("var cfda_descriptions = ")
f.close()

csv_to_json(destFile, jsonFile)

g = open(jsonFile, "a")
g.write(";")
g.close()

