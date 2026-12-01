import requests
import json

from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
dataFile = SCRIPT_DIR / 'data_results' / 'cfda_spend.csv'

f = open(dataFile, "w")
f.write("Code,Amount\n")
f.close()

f = open(SCRIPT_DIR / "params.json", "rb")
jsonObject = json.load(f)
f.close()
param_startdate = (jsonObject["startdate"])

from datetime import date
param_today = str(date.today())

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
                      "start_date": param_startdate,
                      "end_date": param_today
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
      am = str(x["amount"])
      br = ","
      nl = "\n"
      ln = cf + br + am + nl
      f = open(dataFile, "a")
      f.write(ln)
      f.close()
      
    meta = (y["page_metadata"])
    paginator = (meta["hasNext"])
    if paginator:
        page += 1
    else:
        cont = False
