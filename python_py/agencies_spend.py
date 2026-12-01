import requests
import json

from pathlib import Path

dataFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\agencies_spend.json')

g = open(dataFile, "w")
g.write("")
g.close()

f = open( "params.json" , "rb" )
jsonObject = json.load(f)
f.close()

param_startdate = (jsonObject["startdate"])

from datetime import date
param_today = str(date.today())

page = 1

cont = True

while cont:
    url = 'https://api.usaspending.gov/api/v2/search/spending_by_category/awarding_agency/'
    myobj =   {
          "filters": {
              "time_period": [
                  {
                      "start_date": param_startdate,
                      "end_date": param_today
                  }
              ]
          },
          "category": "awarding_agency",
          "limit": 100,
          "page": page
      }

    x = requests.post(url, json = myobj)

    y = json.loads(x.text)

    z = (y["results"])

    with open(dataFile, 'a', encoding='utf-8') as f:
        json.dump(z, f, ensure_ascii=False, indent=4)
        
    meta = (y["page_metadata"])
    paginator = (meta["hasNext"])
    if paginator:
        page += 1
    else:
        cont = False