import json,csv,pathlib,calendar,concurrent.futures
from datetime import datetime
from zeep import Client
from zeep.transports import Transport
from zeep.helpers import serialize_object
from requests import Session
stations=json.load(open('ctm-stations.json'))['stations']
root=pathlib.Path('observations/ctm');root.mkdir(parents=True,exist_ok=True)
def walk(x):
    if isinstance(x,dict):
        if 'Fecha' in x and 'P' in x: yield x
        else:
            for v in x.values(): yield from walk(v)
    elif isinstance(x,(list,tuple)):
        for v in x: yield from walk(v)
def run(s):
    session=Session();session.headers['User-Agent']='Mozilla'
    client=Client('https://www.saltogrande.org/ws.php?wsdl',transport=Transport(session=session,timeout=30,operation_timeout=90))
    rows={};errors=[]
    for y in range(1996,2026):
        try:
            raw=serialize_object(client.service.DatosHidrometeorologicos(idEstacion=int(s['id']),fechaDesde=f'{y}-01-01 00:00:00',fechaHasta=f'{y}-12-31 23:59:59'))
            for r in walk(raw):
                d=str(r['Fecha']);p=r['P']
                try: p=float(str(p).replace(',','.')); assert p>=0
                except: p=None
                rows[d]=p
        except Exception as e: errors.append([y,str(e)])
    path=root/(s['id']+'.csv')
    with path.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['timestamp','P']);w.writerows(sorted(rows.items()))
    return dict(id=s['id'],name=s['name'],path=str(path),records=len(rows),errors=errors)
chosen=[s for s in stations if any(n.casefold() in s['name'].casefold() for n in ['Arerungu','Quintana','Alto Arapey','Paso Potrero','Cerro Chato','Sarandí de Arapey','Arapey Grande Ruta 4'])]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex: result=list(ex.map(run,chosen))
(root/'manifest.json').write_text(json.dumps(result,ensure_ascii=False))
print([(s['name'],s['records']) for s in result])
