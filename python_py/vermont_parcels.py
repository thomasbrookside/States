import json

from pathlib import Path

file_prefix = 'C:\inetpub\wwwroot\python_py\data_results'

town_name = '\BENNINGTON'

file_ext = '.js'

file_concat = file_prefix + town_name + file_ext

jsonFile = Path(r'C:\inetpub\wwwroot\vt_parcels\VT_Data_-_Statewide_Standardized_Parcel_Data_-_parcel_polygons.geojson')
destFile = Path(file_concat)

fullDest = destFile + town_name + file_ext

f = open(fullDest, "w")
f.write('var vtparcels = [{"type": "FeatureCollection","name": "VT_Data_-_Statewide_Standardized_Parcel_Data_-_parcel_polygons","crs": { "type": "name", "properties": { "name": "urn:ogc:def:crs:OGC:1.3:CRS84" } },"features": [')
f.close()

file = open(jsonFile, "r") 

x = file.read() 

#with open(jsonFile) as linesfile:
#    head=linesfile.readlines()[0:5000]


    
dataLog = []
with open(jsonFile, 'rt') as h:
    data = h.readlines()
for line in data:
    if line.__contains__(town_name):
        dataLog.append(line)
    
with open((fullDest), "a") as f2:
    for item in dataLog:
        f2.write(item)

f2.close()        

g = open(fullDest, "a")
g.write("]}];")
g.close()

