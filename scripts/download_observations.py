import requests, pathlib, json, hashlib
root=pathlib.Path('observations'); root.mkdir(exist_ok=True)
s=requests.Session(); s.headers['User-Agent']='HydroLab research data downloader'
base='https://catalogodatos.gub.uy/api/3/action/'
def api(action,**params):
    r=s.get(base+action,params=params,timeout=90);r.raise_for_status();j=r.json()
    if not j['success']: raise RuntimeError(j)
    return j['result']
manifest=[];errors=[]
for org in ['inia','inumet']:
    try:
        packages=api('package_search',fq='organization:'+org,rows=1000)['results']
        for p in packages:
            title=p['title']
            if 'precipitaci' not in title.lower(): continue
            if org=='inia' and 'estaci' not in title.lower(): continue
            for r in p['resources']:
                if r.get('format','').lower()!='csv': continue
                try:
                    path=root/(org+'-'+r['id']+'.csv')
                    response=s.get(r['url'],timeout=180,stream=True);response.raise_for_status()
                    tmp=path.with_suffix('.tmp')
                    with tmp.open('wb') as f:
                        for chunk in response.iter_content(65536): f.write(chunk)
                    if tmp.stat().st_size>95_000_000: tmp.unlink();raise ValueError('Archivo supera límite GitHub; requiere partición')
                    with tmp.open('rb') as f: head=f.read(512)
                    if not head or b'<html' in head.lower() or b'<!doctype' in head.lower(): tmp.unlink();raise ValueError('Respuesta no CSV')
                    tmp.replace(path)
                    manifest.append(dict(org=org,title=title,name=r.get('name'),path=str(path),url=r['url'],bytes=path.stat().st_size))
                except Exception as e: errors.append(dict(resource=r['id'],error=str(e)))
    except Exception as e: errors.append(dict(org=org,error=str(e)))
(root/'manifest.json').write_text(json.dumps(dict(files=manifest,errors=errors),ensure_ascii=False),encoding='utf-8')
print(len(manifest),'archivos',len(errors),'errores')
if not manifest: raise RuntimeError('No se descargaron archivos')
