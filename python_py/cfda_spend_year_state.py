import requests
import json

from pathlib import Path

dataFile = Path(r'C:\inetpub\wwwroot\python_py\data_results\cfda_spend_year_state.csv')

f = open(dataFile, "w")
f.write("Code,State,Amount,Year\n")
f.close()

f = open( "params.json" , "rb" )
jsonObject = json.load(f)
f.close()
param_startdate = (jsonObject["startdate"])

from datetime import date

param_today = str(date.today())

last_year = int(param_today[0:4])

first_year = int(param_startdate[0:4])

year_list=list(range(first_year, last_year))

list_states = ['AL','AK','AZ','AR','CA','CO','CT','DE','FL','GA','HI','ID','IL','IN','IA','KS','KY','LA','ME','MD','MA','MI','MN','MS','MO','MT','NE','NV','NH','NJ','NM','NY','NC','ND','OH','OK','OR','PA','RI','SC','SD','TN','TX','UT','VT','VA','WA','WV','WI','WY','DC','GU','MH','MP','PR','VI']

for j in list_states:

    for i in year_list:

        dte_start = str(i) + '-01-01'
        dte_end = str(i) + '-12-31'

        page = 1

        cont = True

        while cont:
        
            try:
                url = 'https://api.usaspending.gov/api/v2/search/spending_by_category/cfda/'
                myobj =   {
                      "filters": {
                          "recipient_locations": [
                              {
                                  "country": "USA",
                                  "state": j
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
                  am = str(x["amount"])
                  br = ","
                  nl = "\n"
                  ln = cf + br + j + br + am + br + str(i) + nl
                  f = open(dataFile, "a")
                  f.write(ln)
                  f.close()
                  
                meta = (y["page_metadata"])
                paginator = (meta["hasNext"])
                if paginator:
                    page += 1
                else:
                    cont = False

            except ValueError:
                print(i)
                print(n)
                cont = False   
            continue
