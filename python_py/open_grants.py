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
spendFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\cfda_spend.csv')
destFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\current_grants.csv')
jsonFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\current_grants.js')

f = open(destFile, "w")
f.write("OpportunityType,OpportunityID,OpportunityNumber,Code,OpportunityTitle,PostDate,CloseDate\n")
f.close()

g = open(jsonFile, "w")
g.write("var current_grants = ")
g.close()

df = pd.read_csv(spendFile)

program_list = (df['Code'].to_list())

from datetime import date    
param_today = str(date.today())

param_year = int(param_today[:4])
param_month = int(param_today[5:7])
param_day = int(param_today[-2:])

with open('C:\inetpub\wwwroot\grants_xml\grants.xml') as fd:
    doc = xmltodict.parse(fd.read())
    for OpportunitySynopsisDetail_1_0 in doc['Grants']['OpportunitySynopsisDetail_1_0']:
        try:
            for i in program_list:
                p = str(OpportunitySynopsisDetail_1_0['CFDANumbers'])
                if i in p:
                    a = str(OpportunitySynopsisDetail_1_0['OpportunityID'])
                    b = str(OpportunitySynopsisDetail_1_0['OpportunityNumber'])
                    c = str(OpportunitySynopsisDetail_1_0['OpportunityTitle'])
                    ca = c.replace(",", "")
                    e = str(OpportunitySynopsisDetail_1_0['PostDate'])
                    x = str(OpportunitySynopsisDetail_1_0['CloseDate'])
                    y = int((x[-4:]))
                    m = int((x[:2]))
                    d = int((x[2:4]))
                    h = 'Current'
                    br = ','
                    nl = '\n'
                    if (y > param_year) or (y == param_year and m > param_month) or (y == param_year and m == param_month and d > (param_day)):
                        ln = (h + br + a + br + b + br + i + br + ca + br + e + br + x + nl)
                        f = open(destFile, "a")
                        f.write(ln)
                        f.close()
        except KeyError:
            continue
         
with open('C:\inetpub\wwwroot\grants_xml\grants.xml') as fd2:
    doc2 = xmltodict.parse(fd2.read())
    for OpportunityForecastDetail_1_0 in doc2['Grants']['OpportunityForecastDetail_1_0']:
        try:
            for i in program_list:
                p = str(OpportunityForecastDetail_1_0['CFDANumbers'])
                if i in p:
                    a = str(OpportunityForecastDetail_1_0['OpportunityID'])
                    b = str(OpportunityForecastDetail_1_0['OpportunityNumber'])
                    c = str(OpportunityForecastDetail_1_0['OpportunityTitle'])
                    ca = c.replace(",", "")
                    e = str(OpportunityForecastDetail_1_0['PostDate'])
                    x = str(OpportunityForecastDetail_1_0['EstimatedSynopsisCloseDate'])
                    h = 'Forecast'
                    br = ','
                    nl = '\n'
                    if (y > param_year) or (y == param_year and m > param_month) or (y == param_year and m == param_month and d > (param_day)):
                        ln = (h + br + a + br + b + br + i + br + ca + br + e + br + x + nl)
                        f = open(destFile, "a")
                        f.write(ln)
                        f.close()
        except KeyError:
            continue
            
csv_to_json(destFile, jsonFile)

g = open(jsonFile, "a")
g.write(";")
g.close()