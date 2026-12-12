#!/usr/bin/env python3
"""Laboratorio de usabilidad aislado; no usa .env ni datos de producción."""
import argparse
import json
import os
from pathlib import Path
import signal
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.request
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/evaluation'))
from model import Study
from server import serve

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--simulation',action='store_true');args=parser.parse_args()
    study=Study(ROOT/'runtime/evaluation'/('simulation' if args.simulation else 'real'),args.simulation)
    processes=[]
    with tempfile.TemporaryDirectory(prefix='correo-evaluacion-') as tmp:
        d=Path(tmp);cert=d/'cert.pem';key=d/'key.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-sha256','-nodes','-days','1','-subj','/CN=Evaluacion local','-addext','subjectAltName=IP:127.0.0.1','-keyout',str(key),'-out',str(cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        env=os.environ.copy();env.update(MAIL_LISTEN='127.0.0.1:38443',MAIL_URL='https://127.0.0.1:38443',AUTH_URL='https://127.0.0.1:39443',MAIL_DATA=str(d/'mail.json'),TLS_CERT=str(cert),TLS_KEY=str(key),TLS_CA=str(cert),GUI_LISTEN='127.0.0.1:38080')
        for u in ('martin','kevin','felipe','admin'):env['DEMO_PASSWORD_'+u.upper()]='Demo-'+u+'-2026!'
        for name in ('mail-server','mail-gui'):subprocess.run(['go','build','-o',str(d/name),'./cmd/'+name],cwd=ROOT/'app-go',env=env,check=True)
        ctx=ssl.create_default_context(cafile=str(cert))
        def request(base,path,data=None,token=''):
            req=urllib.request.Request(base+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json',**({'Authorization':'Bearer '+token} if token else {})})
            with urllib.request.urlopen(req,context=ctx,timeout=5) as res:return json.load(res)
        def start(cmd,url):
            proc=subprocess.Popen(cmd,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);processes.append(proc)
            for _ in range(100):
                if proc.poll() is not None:raise RuntimeError('No inició un servicio; revise que los puertos estén libres.')
                try:
                    with urllib.request.urlopen(url,context=ctx,timeout=1):return
                except Exception:time.sleep(.1)
            raise RuntimeError('Tiempo de arranque agotado.')
        def interrupt(*_):raise KeyboardInterrupt
        signal.signal(signal.SIGTERM,interrupt)
        try:
            start([sys.executable,'-m','uvicorn','main:app','--app-dir',str(ROOT/'auth-demo'),'--host','127.0.0.1','--port','39443','--ssl-certfile',str(cert),'--ssl-keyfile',str(key),'--no-access-log'],env['AUTH_URL']+'/health')
            start([str(d/'mail-server')],env['MAIL_URL']+'/health')
            admin=request(env['AUTH_URL'],'/auth/login',{'user_id':'admin@interna','password':'Demo-admin-2026!'})['token']
            sender=request(env['AUTH_URL'],'/auth/login',{'user_id':'felipe@interna','password':'Demo-felipe-2026!'})['token']
            for p in ('p1','p2','p3'):
                request(env['AUTH_URL'],'/auth/admin/users',{'user_id':p+'@interna','password':'Laboratorio-2026!'},admin)
                request(env['MAIL_URL'],'/messages',{'recipients':[p+'@interna'],'subject':'Bienvenida','body':'La reunión será el lunes a las 10:00.','attachments':[]},sender)
            for token in (admin,sender):request(env['AUTH_URL'],'/auth/logout',{},token)
            start([str(d/'mail-gui')],'http://127.0.0.1:38080/login')
            print('Cuenta ficticia por participante: p1@interna / p2@interna / p3@interna. Clave de laboratorio: Laboratorio-2026!\nNo use estas claves fuera del laboratorio. Ctrl+C cierra todos los procesos.',flush=True)
            serve(study)
        except KeyboardInterrupt:pass
        finally:
            for proc in reversed(processes):
                if proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=='__main__':main()
