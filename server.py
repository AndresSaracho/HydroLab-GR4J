from flask import Flask, request, jsonify, send_from_directory
import requests, csv, io, re, datetime, pathlib
app=Flask(__name__,static_folder=None)
ROOT=pathlib.Path(__file__).resolve().parent
@app.get('/api/meteo')
def meteo():
    try:
        source=request.args.get('source')
        start=datetime.date.fromisoformat(request.args['start'])
        end=datetime.date.fromisoformat(request.args['end'])
        if not 0 <= (end-start).days <= 36525: raise ValueError('Período inválido')
        if source=='inia':
            station=int(request.args.get('station',5))
            form='https://gras.inia.uy/gras/es/ConsultasWebDBC/'
            with requests.Session() as s:
                s.headers.update({'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
                s.get(form,timeout=60)
                r=s.get(form+'ver_exporta_datos_consulta/',params=dict(est=station,f_ini=str(start),f_fin=str(end),vars='85-51'),headers={'Referer':form},timeout=60)
                r.raise_for_status()
            lines=[l for l in r.content.decode('latin1').splitlines() if re.match(r'^(Fecha|\d{4}-\d{2}-\d{2}),',l)]
            rows=list(csv.reader(lines))
            if len(rows)<2: raise ValueError('INIA no devolvió datos')
            vals={row[0]:row[1:3] for row in rows[1:]}
            dates=[str(start+datetime.timedelta(days=i)) for i in range((end-start).days+1)]
            def number(v):
                try:
                    n=float(v)
                    return n if 0<=n<float('inf') else None
                except (ValueError,TypeError): return None
            return jsonify(d=dates,p=[number(vals.get(d,['',''])[0]) for d in dates],e=[number(vals.get(d,['',''])[1]) for d in dates],label=f'INIA GRAS · estación {station}')
        if source=='era5_seamless':
            r=requests.get('https://archive-api.open-meteo.com/v1/archive',params=dict(latitude=float(request.args['lat']),longitude=float(request.args['lon']),start_date=str(start),end_date=str(end),models=source,daily='precipitation_sum,et0_fao_evapotranspiration',timezone='America/Montevideo'),timeout=90)
            r.raise_for_status()
            j=r.json()['daily']
            return jsonify(d=j['time'],p=j['precipitation_sum'],e=j['et0_fao_evapotranspiration'],label='ERA5-Seamless · Open-Meteo')
        raise ValueError('Fuente no habilitada')
    except Exception as e: return jsonify(error=str(e)),502
@app.get('/')
def index(): return send_from_directory(ROOT,'index.html')
@app.get('/<path:path>')
def assets(path):
    if path.startswith('.') or any(p.startswith('.') for p in pathlib.PurePosixPath(path).parts) or pathlib.Path(path).suffix not in {'.js','.json','.webmanifest','.png','.svg','.ico','.csv','.css','.txt','.zip','.geojson'}: return '',404
    return send_from_directory(ROOT,path)
if __name__=='__main__':
    app.run(port=8000)
