#!/usr/bin/env python3
"""Prueba HTTP de formularios reales con procesos separados; solo laboratorio local."""
import os, pathlib, ssl, subprocess, sys, tempfile, time, urllib.request, shutil, json
import requests
from bs4 import BeautifulSoup
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=pathlib.Path(os.environ.get('EVIDENCE_DIR', str(ROOT/'docs/evidencias/revision-interfaz-2026-12-11/http'))); OUT.mkdir(parents=True,exist_ok=True)
records=[]
def record(name,detail):
    records.append({'prueba':name,'resultado':'Sí','detalle':detail});print(name+' | Sí | '+detail,flush=True)
with tempfile.TemporaryDirectory() as tmp:
    d=pathlib.Path(tmp); cert=d/'cert.pem'; key=d/'key.pem'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-sha256','-nodes','-days','1','-subj','/CN=lab','-addext','subjectAltName=IP:127.0.0.1','-keyout',str(key),'-out',str(cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    env=os.environ.copy();env.update(MAIL_LISTEN='127.0.0.1:28443',MAIL_URL='https://127.0.0.1:28443',AUTH_URL='https://127.0.0.1:29443',MAIL_DATA=str(d/'mail.json'),TLS_CERT=str(cert),TLS_KEY=str(key),TLS_CA=str(cert),GUI_LISTEN='127.0.0.1:28080')
    for u in ('martin','kevin','felipe','admin'):env['DEMO_PASSWORD_'+u.upper()]='Demo-'+u+'-2026!'
    for name in ('mail-server','mail-gui'):subprocess.run(['go','build','-o',str(d/name),'./cmd/'+name],cwd=ROOT/'app-go',check=True)
    ctx=ssl.create_default_context(cafile=str(cert));procs=[]
    def start(args,name):
        with open(d/(name+'.log'),'ab') as log:
            p=subprocess.Popen(args,env=env,stdout=log,stderr=log)
        procs.append(p);return p
    def stop(p):
        if p.poll() is None:p.terminate();p.wait(timeout=15)
    def ready(url):
        for _ in range(120):
            try:
                with urllib.request.urlopen(url,context=ctx,timeout=1) as r:
                    if r.status==200:return
            except Exception:time.sleep(.15)
        raise RuntimeError('No inició '+url)
    def auth():
        p=start([sys.executable,'-m','uvicorn','main:app','--app-dir',str(ROOT/'auth-demo'),'--host','127.0.0.1','--port','29443','--ssl-certfile',str(cert),'--ssl-keyfile',str(key),'--no-access-log'],'auth');ready(env['AUTH_URL']+'/health');return p
    def server():
        p=start([str(d/'mail-server')],'server');ready(env['MAIL_URL']+'/health');return p
    try:
        ap=auth();sp=server();gp=start([str(d/'mail-gui')],'gui');base='http://127.0.0.1:28080';ready(base+'/login')
        session=requests.Session()
        def get(path):
            r=session.get(base+path,timeout=15);r.raise_for_status();return r
        def html(r):return BeautifulSoup(r.text,'html.parser')
        def submit(path,data=None,files=None):
            form=html(get('/login' if path=='/login' else '/send' if path=='/send' else '/inbox'))
            token=form.select_one('input[name=csrf]')['value']
            r=session.post(base+path,data={'csrf':token,**(data or {})},files=files,timeout=20);r.raise_for_status();return r
        def login(u,p=None):return submit('/login',{'user':u+'@interna','password':p or 'Demo-'+u+'-2026!'})
        def check(r,text,selector=None):
            node=html(r).select_one(selector) if selector else html(r)
            assert node and text in node.get_text(' ',strip=True),(text,r.url)
        def logout():check(submit('/logout'),'Sesión cerrada','[role=status]')
        r=get('/login');assert html(r).select_one('input#password')['type']=='password';assert all(html(r).select_one('label[for='+i+']') for i in ['user','password']);record('GUI-H01','Formulario de inicio, contraseña oculta y etiquetas HTML.')
        check(login('martin','incorrecta'),'incorrectos','[role=alert]');record('GUI-H02','Credenciales incorrectas; aviso HTML visible en respuesta.')
        check(login('martin'),'Sesión iniciada','[role=status]');r=get('/send');assert all(html(r).select_one('label[for='+i+']') for i in ['recipient','subject','body','attachment']);check(submit('/send',{'recipient':'noexiste@interna','subject':'Prueba','body':'Contenido de laboratorio'}),'Dato inválido','[role=alert]');record('GUI-H03','Destinatario inexistente rechazado y campos etiquetados.')
        check(submit('/send',{'recipient':'kevin@interna','subject':'Prueba interfaz','body':'Contenido de laboratorio'},files={'attachment':('hola.txt',b'hola desde GUI','text/plain')}),'Mensaje enviado','[role=status]');record('GUI-H04','Envío con adjunto por formulario real.')
        r=get('/sent');check(r,'Prueba interfaz');mid=html(r).select_one('input[name=id]')['value'];record('GUI-H05','Enviados muestra el mensaje.')
        logout();check(login('kevin'),'No leído');record('GUI-H06','Bandeja del destinatario muestra no leído.')
        check(submit('/read',{'id':mid}),'Contenido de laboratorio');r=submit('/download',{'id':mid,'index':'0'});assert r.content==b'hola desde GUI' and 'attachment' in r.headers['Content-Disposition'];check(get('/inbox'),'Leído');stop(sp);sp=server();check(get('/inbox'),'Leído');record('GUI-H07','Lectura, descarga íntegra y persistencia tras reinicio del servidor.')
        check(get('/delete'),'Prueba interfaz');check(submit('/delete',{'id':mid}),'Copia eliminada','[role=status]');check(get('/inbox'),'No hay mensajes disponibles');logout();login('martin');check(get('/sent'),'Prueba interfaz');record('GUI-H08','Eliminación independiente de copia y cierre de sesión.')
        stop(sp);check(get('/inbox'),'Servidor de correo sin respuesta','[role=alert]');sp=server();check(get('/inbox'),'Bandeja de entrada');record('GUI-H09','Caída y recuperación del servidor.')
        stop(ap);check(get('/sent'),'FastAPI no disponible','[role=alert]');ap=auth();check(get('/sent'),'Sesión vencida o revocada','[role=alert]');record('GUI-H10','Caída de FastAPI y revocación tras reinicio.')
        stop(ap);check(login('martin'),'FastAPI no disponible','[role=alert]');ap=auth();check(login('martin'),'Sesión iniciada','[role=status]');logout();record('GUI-H11','Caída de FastAPI durante login y recuperación.')
        check(get('/inbox'),'Inicie sesión','[role=alert]');assert session.post(base+'/login',data={'user':'martin@interna','password':'x'}).status_code==403;assert session.get(base+'/login',headers={'Host':'externo.test'}).status_code==403;record('GUI-H12','Sin sesión no hay datos; rechazo CSRF y Host externo.')
    finally:
        for proc in reversed(procs):stop(proc)
        (OUT/'resultados.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
        for name in ('gui','server','auth'):
            src=d/(name+'.log')
            if src.exists():shutil.copyfile(src,OUT/(name+'.txt'))
print(f'{len(records)} comprobaciones HTTP de GUI aprobadas. Laboratorio local; no acredita dos equipos ni usuarios humanos.')
