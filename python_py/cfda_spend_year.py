import requests
import json

from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / 'data_results'
dataFile = DATA_DIR / 'cfda_spend_year.csv'

f = open(dataFile, "w")
f.write("Code,amount,year\n")
f.close()

f = open(SCRIPT_DIR / "params.json", "rb")
jsonObject = json.load(f)
f.close()
param_startdate = (jsonObject["startdate"])

from datetime import date

param_today = str(date.today())

last_year = int(param_today[0:4])

first_year = int(param_startdate[0:4])

year_list=list(range(first_year, last_year))
skipped_missing_code = 0

for i in year_list:

    dte_start = str(i) + '-01-01'
    dte_end = str(i) + '-12-31'

    page = 1

    cont = True

    while cont:
        url = 'https://api.usaspending.gov/api/v2/search/spending_by_category/cfda/'
        myobj =   {
              "filters": {
                  "recipient_locations": [
                      {
                          "country": "USA"
                      }
                  ],
                  "award_type_codes": ["02", "03", "04", "05", "06", "10", "11"],
                  "time_period": [
                      {
                          "start_date": dte_start,
                          "end_date": dte_end
                      }
                  ]
              },
              "category": "cfda",
              "limit": 100,
              "subawards": False,
              "page": page
          }

        x = requests.post(url, json = myobj)

        y = json.loads(x.text)

        z = (y["results"])

        for x in z:
          cf = x["code"]
          if not cf:
            skipped_missing_code += 1
            continue
          am = str(x["amount"])
          br = ","
          nl = "\n"
          ln = cf + br + am + br + str(i) + nl
          f = open(dataFile, "a")
          f.write(ln)
          f.close()
          
        meta = (y["page_metadata"])
        paginator = (meta["hasNext"])
        if paginator:
            page += 1
        else:
            cont = False

if skipped_missing_code:
    print(f"Skipped {skipped_missing_code} USAspending results with no CFDA code.")

