import requests
import json
import csv

f = open( "params.json" , "rb" )
jsonObject = json.load(f)
f.close()
param_startdate = (jsonObject["startdate"])

from datetime import date
param_today = str(date.today())

page = 1

cont = True

from pathlib import Path

spendFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\cfda_by_state_spend.csv')
destFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\cfda_by_county_spend.csv')
errorFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\cfda_by_county_spend_errors.csv')

f = open(destFile, "w")
f.write("Code, State, County, Amount\n")
f.close()

f = open(errorFile, "a")
f.write("00.000, OO, 9999-21-31\n")
f.close()

from csv import reader

with open(spendFile, 'r') as read_obj:
    program_state = reader(read_obj)
    for row in program_state:
        page = 1

        cont = True

        while cont:
            try:
                s = (row[1])
                p = (row[0])
                url = 'https://api.usaspending.gov/api/v2/search/spending_by_category/county/'
                myobj =   {
                      "filters": {
                          "program_numbers":
                                                 [
                                  p
                          ],
                          "award_type_codes": ["02", "03", "04", "05", "06", "10", "11"],
                          "recipient_locations": [
                              {
                                  "country": "USA",
                                  "state": s
                              }
                          ],
                          "time_period": [
                              {
                                  "start_date": param_startdate,
                                  "end_date": param_today
                              }
                          ]
                      },
                      "category": "category",
                      "limit": 100,
                      "page": page
                  }

                x = requests.post(url, json = myobj)

                y = json.loads(x.text)

                z = (y["results"])

                for x in z:
                  cy = x["code"]
                  am = str(x["amount"])
                  br = ","
                  nl = "\n"
                  ln = p + br + s + br + cy + br + am + nl
                  f = open(destFile, "a")
                  f.write(ln)
                  f.close()
                  
                meta = (y["page_metadata"])
                paginator = (meta["hasNext"])
                if paginator:
                    page += 1
                else:
                    cont = False   
                  
            except ValueError:
                br = ","
                nl = "\n"
                ln = p + br + s + br + param_today + nl
                f = open(errorFile, "a")
                f.write(ln)
                f.close()
                cont = False   
            continue
            