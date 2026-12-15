import json
from datetime import datetime, timezone
from zeep import Client
from zeep.transports import Transport
from zeep.helpers import serialize_object
from requests import Session
session=Session()
session.headers.update({'User-Agent':'Mozilla'})
client=Client('https://www.saltogrande.org/ws.php?wsdl',transport=Transport(session=session,timeout=30,operation_timeout=60))
raw=serialize_object(client.service.ListaEstacionesTelemetricas(Activas=False))
def walk(x):
    if isinstance(x,dict):
        if all(k in x for k in ('Id','Nombre','Latitud','Longitud')): yield x
        else:
            for v in x.values(): yield from walk(v)
    elif isinstance(x,(list,tuple)):
        for v in x: yield from walk(v)
def strings(x):
    if isinstance(x,dict):
        for v in x.values(): yield from strings(v)
    elif isinstance(x,(list,tuple)):
        for v in x: yield from strings(v)
    elif x is not None: yield str(x).strip()
stations=[]
for s in walk(raw):
    variables=list(strings(s.get('Variables')))
    if 'P' not in variables: continue
    try:
        lat=float(str(s['Latitud']).replace(',','.')); lon=float(str(s['Longitud']).replace(',','.'))
        if not (-90<=lat<=90 and -180<=lon<=180): continue
    except (ValueError,TypeError): continue
    stations.append(dict(id=str(s['Id']),name=str(s['Nombre']),lat=lat,lon=lon,last=str(s.get('Fecha','')),variables=variables))
if not stations: raise RuntimeError('CTM no devolvió estaciones de precipitación interpretables')
with open('ctm-stations.json','w',encoding='utf-8') as f: json.dump(dict(updated=datetime.now(timezone.utc).isoformat(),stations=stations),f,ensure_ascii=False)
print(len(stations),'estaciones')
