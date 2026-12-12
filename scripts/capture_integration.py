#!/usr/bin/env python3
"""Captura un panel de navegador durante una ejecución real, nunca desde logs previos."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time
from datetime import datetime,timezone
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=ROOT/'docs/evidencias/cierre-2026-12-11/cp-capturas');args=parser.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    cases=json.loads((ROOT/'scripts/capture/cases.json').read_text())
    secret=secrets.token_urlsafe(32);run=secrets.token_hex(6)
    state={'run':run,'case':None,'count':0};pending=threading.Event();released=threading.Event();records=[]
    host='127.0.0.1:38082'
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_):pass
        def reply(self,status,data,content='application/json'):
            body=data.encode();self.send_response(status);self.send_header('Content-Type',content+'; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
        def do_GET(self):
            if self.headers.get('Host')!=host:return self.reply(403,'{}')
            if self.path=='/':return self.reply(200,(ROOT/'scripts/capture/index.html').read_text(),'text/html')
            if self.path=='/state':return self.reply(200,json.dumps(state,ensure_ascii=False))
            self.reply(404,'{}')
        def do_POST(self):
            if self.path!='/case' or self.headers.get('Host')!=host or not secrets.compare_digest(self.headers.get('X-Run-Key',''),secret):return self.reply(403,'{}')
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=8192:raise ValueError('size')
                data=json.loads(self.rfile.read(n));code=data['code']
                if code not in cases or type(data['pass'])!=bool or any(x['code']==code for x in records):raise ValueError('case')
                state['case']={**data,**cases[code],'observed_at':datetime.now(timezone.utc).isoformat(timespec='seconds')};state['count']+=1
                released.clear();pending.set()
                if not released.wait(40):return self.reply(500,'{"error":"No se obtuvo captura en vivo"}')
                self.reply(200,'{}')
            except (ValueError,KeyError):self.reply(400,'{}')
    server=ThreadingHTTPServer(('127.0.0.1',38082),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    env=os.environ.copy();env.update(CP_CAPTURE_URL='http://'+host+'/case',CP_CAPTURE_KEY=secret,EVIDENCE_DIR=str(out/'integracion'))
    proc=None
    try:
        with sync_playwright() as pw,open(out/'ejecucion.txt','w') as log:
            browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),headless=True)
            page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
            page.goto('http://'+host)
            proc=subprocess.Popen([sys.executable,str(ROOT/'scripts/integration.py')],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
            deadline=time.monotonic()+240
            while proc.poll() is None or pending.is_set():
                if time.monotonic()>deadline:raise TimeoutError('La ejecución no terminó a tiempo')
                if pending.wait(.1):
                    case=dict(state['case']);expect(page.locator('body')).to_have_attribute('data-case',case['code']);expect(page.locator('#detail')).to_have_text(case['detail'])
                    path=out/(case['code']+'.png');page.screenshot(path=str(path),full_page=True)
                    case.update(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),captured_at=datetime.now(timezone.utc).isoformat(timespec='seconds'))
                    records.append(case);pending.clear();released.set()
            browser.close()
            if proc.wait()!=0:raise RuntimeError('Falló integration.py; consultar ejecucion.txt')
            if len(records)!=27 or not all(x['pass'] for x in records):raise RuntimeError('Cobertura incompleta o prueba fallida')
    finally:
        released.set()
        if proc and proc.poll() is None:proc.terminate();proc.wait(timeout=15)
        server.shutdown();server.server_close();thread.join(timeout=5)
        (out/'capturas.json').write_text(json.dumps({'run':run,'method':'Navegador real sobre panel en vivo. Cada prueba notifica tras ejecutar; el runner espera la captura antes de continuar. No se cargan logs anteriores.','cases':records},ensure_ascii=False,indent=2)+'\n')
    print('27/27 casos ejecutados y capturados en navegador durante la ejecución real.')
if __name__=='__main__':main()
