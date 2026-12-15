import json,csv,pathlib,calendar,concurrent.futures
from datetime import datetime
from suds.client import Client
from suds.xsd.doctor import Import, ImportDoctor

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
    client=Client('https://www.saltogrande.org/ws.php?wsdl',doctor=ImportDoctor(Import('http://schemas.xmlsoap.org/soap/encoding/','http://schemas.xmlsoap.org/soap/encoding/')),timeout=60,headers={'User-Agent':'Mozilla'})
    rows={};errors=[]
    for y,m in [(y,m) for y in range(1996,2026) for m in range(1,13)]:
        try:
            raw=client.service.DatosHidrometeorologicos(idEstacion=s['id'],fechaDesde=f'{y}-{m:02d}-01 00:00:00',fechaHasta=f'{y}-{m:02d}-{calendar.monthrange(y,m)[1]} 23:59:59')
            for r in raw or []:
                d=str(r.Fecha);p=r.P
                try: p=float(str(p).replace(',','.')); assert p>=0
                except: p=None
                rows[d]=(p,getattr(r,'H',None),getattr(r,'Q',None))
        except Exception as e: errors.append([y,m,str(e)])
    path=root/(s['id']+'.csv')
    with path.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['Fecha','P','H','Q']);w.writerows((d,*v) for d,v in sorted(rows.items()))
    return dict(id=s['id'],name=s['name'],path=str(path),records=len(rows),errors=errors)
chosen=stations
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex: result=list(ex.map(run,chosen))
(root/'manifest.json').write_text(json.dumps(result,ensure_ascii=False))
print([(s['name'],s['records']) for s in result])
