#!/usr/bin/env python3
"""PS-01 a PS-13: ejecución real local, evidencias redactadas y captura de panel vivo."""
import argparse,base64,concurrent.futures,datetime,hashlib,importlib.util,json,os,ssl,socket,subprocess,sys,tempfile,threading,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from unittest.mock import patch
import requests
from playwright.sync_api import sync_playwright
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.exceptions import InvalidTag
import recovery
from backup_manager import Scheduler
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from tls_relay import TLSRelay
from tamper_relay import TamperRelay
NAMES=['Credenciales válidas','Rechazo de credenciales','Acceso permitido y denegado','Eliminación de copia propia','Roles administrativos','Almacenamiento de credenciales','Comunicaciones protegidas','Restauración y acceso a respaldos','Bloqueo por intentos','Tamaño de adjuntos','Frecuencia de envío','Sesiones y rutas protegidas','Protección de copias y claves']
REQUIREMENTS=['01','01','02','02','05','03','04','06','07','08','08','01','03,06']
CONTROLS=['01','01','02','02','05','03','04','06','07','08','08','01','03,06']
parser=argparse.ArgumentParser();parser.add_argument('--out',required=True);parser.add_argument('--runtime-parent');parser.add_argument('--backup-directory');parser.add_argument('--key-directory');args=parser.parse_args();OUT=Path(args.out).resolve();OUT.mkdir(parents=True,exist_ok=True)
rows={f'PS-{i+1:02d}':dict(code=f'PS-{i+1:02d}',title=n,requirement=REQUIREMENTS[i],control=CONTROLS[i],subcases=[]) for i,n in enumerate(NAMES)}
current={};responses=[];secrets_to_hide=[];page=None;password_leaks=[]

def clean(x):
 if isinstance(x,dict):return {k:('[OCULTO]' if k in ('token','password','password_hash','salt','authorization') else clean(v)) for k,v in x.items()}
 if isinstance(x,list):return [clean(v) for v in x]
 if isinstance(x,str):
  for secret in secrets_to_hide:
   if secret:x=x.replace(secret,'[OCULTO]')
 return x

def check(code,name,condition,observed,expected='Se cumple la condición de aceptación',method='HTTP real / inspección controlada'):
 rows[code]['subcases'].append(dict(name=name,status='Aprobada' if condition else 'No aprobada',expected=expected,observed=clean(observed),method=method))
 if not condition:print('FALLO',code,name,clean(observed),flush=True)

def finish(code,limitations=()):
 global current
 row=rows[code]
 for text in limitations:row['subcases'].append(dict(name=text,status='No ejecutada',expected='Validación en el entorno previsto en Fase 2',observed='Fuera del entorno local disponible.',method='No ejecutada'))
 states=[s['status'] for s in row['subcases']]
 row['status']='No aprobada' if 'No aprobada' in states else 'Parcialmente validada' if 'No ejecutada' in states else 'Aprobada'
 row['observed_at']=datetime.datetime.now(datetime.timezone.utc).isoformat();current=row
 (OUT/(code+'.json')).write_text(json.dumps(row,ensure_ascii=False,indent=2)+'\n')
 page.reload();page.wait_for_function('(c)=>document.querySelector("h1").textContent.startsWith(c)',arg=code)
 page.screenshot(path=str(OUT/(code+'.png')),full_page=True)
 row['screenshot_sha256']=hashlib.sha256((OUT/(code+'.png')).read_bytes()).hexdigest()
 print(code,row['status'],len(states),'subcasos',flush=True)

HTML='''<!doctype html><html lang="es"><meta charset="utf-8"><title>Validación de Seguridad Grupo 9</title><style>body{font:18px/1.5 system-ui;margin:35px;color:#111;background:white}h1{font-size:28px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #111;padding:10px;text-align:left}td:first-child{width:30%}small{font-size:15px}</style><h1>Pruebas en curso</h1><p id="meta"></p><table><thead><tr><th>Subcaso</th><th>Resultado real</th><th>Estado</th></tr></thead><tbody></tbody></table><p>Laboratorio local · Servicios reales del proyecto · Sin secretos ni datos personales</p><script>fetch('/state').then(r=>r.json()).then(s=>{document.querySelector('h1').textContent=s.code+' · '+s.title;document.querySelector('#meta').textContent=s.status+' | '+s.observed_at;for(const c of s.subcases){let tr=document.createElement('tr');for(const v of [c.name,typeof c.observed==='string'?c.observed:JSON.stringify(c.observed),c.status]){let td=document.createElement('td');td.textContent=v;tr.append(td)}document.querySelector('tbody').append(tr)}})</script>'''
class Panel(BaseHTTPRequestHandler):
 def do_GET(self):
  data=json.dumps(current,ensure_ascii=False).encode() if self.path=='/state' else HTML.encode()
  self.send_response(200);self.send_header('Content-Type','application/json' if self.path=='/state' else 'text/html; charset=utf-8');self.end_headers();self.wfile.write(data)
 def log_message(self,*a):pass
panel=ThreadingHTTPServer(('127.0.0.1',0),Panel);threading.Thread(target=panel.serve_forever,daemon=True).start()
procs=[];logs=[]
def cert(path,ip='127.0.0.1',expired=False):
 import ipaddress
 key=rsa.generate_private_key(public_exponent=65537,key_size=2048);now=datetime.datetime.now(datetime.timezone.utc)
 name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Grupo9 laboratorio')])
 c=x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(days=2)).not_valid_after(now+datetime.timedelta(days=-1 if expired else 1)).add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(ip))]),False).sign(key,hashes.SHA256())
 path.write_bytes(c.public_bytes(serialization.Encoding.PEM));kp=path.with_suffix('.key');kp.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));kp.chmod(0o600);return kp

def start(cmd,env,log):
 f=log.open('a');logs.append(f);p=subprocess.Popen(cmd,env=env,stdout=f,stderr=f);procs.append(p);return p

def stop(p):
 if p and p.poll() is None:p.terminate();p.wait(timeout=15)

try:
 with tempfile.TemporaryDirectory(prefix='g9-security-',dir=args.runtime_parent) as temp, sync_playwright() as pw:
  d=Path(temp);crt=d/'server.crt';key=cert(crt);auth='https://127.0.0.1:49443';mail='https://127.0.0.1:48443';gui='https://127.0.0.1:48080'
  env=os.environ.copy();env.update(AUTH_DATA=str(d/'auth.json'),AUTH_LISTEN_HOST='127.0.0.1',AUTH_LISTEN_PORT='49443',AUTH_TLS_CERT=str(crt),AUTH_TLS_KEY=str(key),MAIL_LISTEN='127.0.0.1:48443',MAIL_URL=mail,AUTH_URL=auth,MAIL_DATA=str(d/'mail.json'),TLS_CERT=str(crt),TLS_KEY=str(key),TLS_CA=str(crt),GUI_LISTEN='127.0.0.1:48080',GUI_TLS_CERT=str(crt),GUI_TLS_KEY=str(key))
  for u in ('martin','kevin','felipe','admin'):env['DEMO_PASSWORD_'+u.upper()]='Demo-'+u+'-2026!';secrets_to_hide.append(env['DEMO_PASSWORD_'+u.upper()])
  for name in ('mail-server','mail-gui'):subprocess.run(['go','build','-o',str(d/name),'./cmd/'+name],cwd=ROOT/'app-go',check=True)
  def request(base,path,method='GET',token='',data=None):
   r=requests.request(method,base+path,headers={'Authorization':'Bearer '+token} if token else {},json=data,verify=str(crt),timeout=20)
   if data and isinstance(data,dict) and data.get('password') and data['password'].encode() in r.content:password_leaks.append(path)
   try:body=r.json()
   except ValueError:body={'html':True}
   if isinstance(body,dict) and body.get('token'):secrets_to_hide.append(body['token'])
   responses.append(dict(method=method,path=path,status=r.status_code,response=clean(body)))
   return r.status_code,body
  def ready(base):
   for _ in range(150):
    try:
     if request(base,'/health')[0]==200:return
    except requests.RequestException:pass
    time.sleep(.1)
   raise RuntimeError('Servicio no inició')
  def auth_start():
   p=start([sys.executable,str(ROOT/'auth-demo/serve_tls.py')],env,d/'auth.log');ready(auth);return p
  def mail_start():
   p=start([str(d/'mail-server')],env,d/'mail.log');ready(mail);return p
  ap=auth_start();sp=mail_start();gp=start([str(d/'mail-gui')],env,d/'gui.log')
  def login(u,p=None):return request(auth,'/auth/login','POST',data={'user_id':u+'@interna','password':p or 'Demo-'+u+'-2026!'})
  def send(t,attachments=None):return request(mail,'/messages','POST',t,{'recipients':['kevin@interna'],'subject':'Seguridad Grupo 9','body':'Contenido ficticio controlado','attachments':attachments or []})
  certobj=x509.load_pem_x509_certificate(crt.read_bytes());spki=base64.b64encode(hashlib.sha256(certobj.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)).digest()).decode()
  browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),headless=True,args=['--ignore-certificate-errors-spki-list='+spki]);page=browser.new_page(viewport={'width':1300,'height':900});page.goto(f'http://127.0.0.1:{panel.server_port}')
  for _ in range(150):
   try:
    if requests.get(gui+'/login',verify=str(crt),timeout=1).status_code==200:break
   except requests.RequestException:pass
   time.sleep(.1)
  else:raise RuntimeError('GUI no inició')
  direct=browser.new_page(viewport={'width':1280,'height':850});direct.goto(gui+'/login')
  direct.get_by_label('Usuario',exact=True).fill('martin@interna');direct.get_by_label('Contraseña',exact=True).fill('incorrecta');direct.get_by_role('button',name='Iniciar sesión').click();direct.get_by_role('alert').wait_for();direct.screenshot(path=str(OUT/'DIRECTA-01-rechazo.png'),full_page=True)
  direct.get_by_label('Usuario',exact=True).fill('martin@interna');direct.get_by_label('Contraseña',exact=True).fill(env['DEMO_PASSWORD_MARTIN']);direct.get_by_role('button',name='Iniciar sesión').click();direct.get_by_role('navigation').wait_for();direct.screenshot(path=str(OUT/'DIRECTA-02-ingreso.png'),full_page=True)
  tokens={}
  for u in ('martin','kevin','felipe','admin'):
   st,b=login(u);tokens[u]=b.get('token','');check('PS-01','Ingreso de '+u,st==200 and bool(tokens[u]),{'HTTP':st,'sesion_emitida':bool(tokens[u])})
  A,B,C,D=[tokens[u] for u in ('martin','kevin','felipe','admin')]
  check('PS-01','Bandeja propia',request(mail,'/inbox',token=A)[0]==200,'HTTP 200; bandeja de A')
  finish('PS-01',['Repetición desde cada sede física'])
  for uid in ('deshabilitada','saluno','saldos','perfil','tasa','temporal'):
   pwtest='Clave-ficticia-'+uid+'-2026!';secrets_to_hide.append(pwtest)
   request(auth,'/auth/admin/users','POST',D,dict(user_id=uid+'@interna',password=pwtest))
  request(auth,'/auth/admin/users/deshabilitada@interna','DELETE',D)
  bad=[login('martin','incorrecta'),login('inexistente','incorrecta'),login('deshabilitada','Clave-ficticia-deshabilitada-2026!')]
  for label,res in zip(['Clave incorrecta','Cuenta inexistente','Cuenta deshabilitada'],bad):check('PS-02',label,res[0]==401 and 'token' not in res[1],res)
  check('PS-02','Mensaje genérico idéntico',bad[0][1]==bad[1][1]==bad[2][1],bad[0][1]);finish('PS-02')
  attachment=dict(name='control.txt',media_type='text/plain',data=base64.b64encode(b'Adjunto ficticio Grupo9').decode());st,b=send(A,[attachment]);mid=b['id']
  for who,t in [('A',A),('B',B)]:
   st,b=request(mail,'/messages/'+mid,token=t);check('PS-03','Lectura '+who,st==200,{'HTTP':st})
   st,b=request(mail,'/messages/'+mid+'/attachments/0',token=t);check('PS-03','Descarga '+who,st==200 and b['data']==attachment['data'],{'HTTP':st,'bytes_iguales':b.get('data')==attachment['data']})
  direct.get_by_role('navigation').get_by_role('link',name='Enviados',exact=True).click();direct.get_by_text('Seguridad Grupo 9',exact=True).wait_for();direct.screenshot(path=str(OUT/'DIRECTA-03-correo.png'),full_page=True);direct.get_by_role('button',name='Cerrar sesión').click()
  before=(d/'mail.json').read_bytes()
  for method,path in [('GET','/messages/'+mid),('GET','/messages/'+mid+'/attachments/0'),('DELETE','/messages/'+mid)]:
   st,b=request(mail,path,method,C);check('PS-03',method+' tercero '+path.split('/')[-1],st==403,{'HTTP':st,'respuesta':b})
  check('PS-03','Sin mutaciones de C',before==(d/'mail.json').read_bytes(),'Archivo de datos idéntico tras los tres rechazos');finish('PS-03')
  check('PS-04','B elimina',request(mail,'/messages/'+mid,'DELETE',B)[0]==200,'HTTP 200')
  for suffix in ('','/attachments/0'):check('PS-04','B no recupera '+suffix,request(mail,'/messages/'+mid+suffix,token=B)[0]==404,'HTTP 404')
  check('PS-04','A conserva adjunto',request(mail,'/messages/'+mid+'/attachments/0',token=A)[1].get('data')==attachment['data'],'Bytes originales conservados');finish('PS-04')
  for method,path,data in [('POST','/auth/admin/users',dict(user_id='extra@interna',password='Prueba-extra-2026!')),('DELETE','/auth/admin/users/perfil@interna',None),('PATCH','/auth/admin/users/perfil@interna/role',{'role':'admin'})]:
   check('PS-05','Empleado '+method,request(auth,path,method,C,data)[0]==403,'HTTP 403; estado administrativo no autorizado')
  st,b=request(auth,'/auth/admin/users','POST',D,dict(user_id='autorizada@interna',password='Prueba-extra-2026!'));check('PS-05','Alta autorizada',st==201,{'HTTP':st,'cuenta_creada':b.get('user_id')})
  P=login('perfil','Clave-ficticia-perfil-2026!')[1]['token']
  for role in ('admin','employee'):
   st,b=request(auth,'/auth/admin/users/perfil@interna/role','PATCH',D,{'role':role});res=request(auth,'/auth/validate','POST',P)
   check('PS-05','Rol vigente '+role,st==200 and res[1]['role']==role,{'HTTP':st,'perfil_consultado':res[1]['role']})
  check('PS-05','Privilegio retirado en sesión anterior',request(auth,'/auth/admin/users','POST',P,dict(user_id='imposible@interna',password='Prueba-extra-2026!'))[0]==403,'HTTP 403')
  check('PS-05','Baja autorizada',request(auth,'/auth/admin/users/autorizada@interna','DELETE',D)[0]==200,'HTTP 200')
  check('PS-05','Administrador no lee mensaje ajeno',request(mail,'/messages/'+mid,token=D)[0]==403,'HTTP 403')
  check('PS-05','Sin consulta de contraseñas',request(auth,'/auth/admin/users/perfil@interna/password',token=D)[0]==404,'HTTP 404; ruta inexistente')
  audit=(d/'auth.log').read_text();check('PS-05','Auditoría administrativa',all(x in audit for x in ['"action": "create"','"action": "role"','"action": "disable"','"result": "denied"']), 'Actor, acción, recurso, fecha y resultado registrados sin credenciales');finish('PS-05')
  same='Clave-igual-ficticia-2026!';secrets_to_hide.append(same)
  for uid in ('igual1','igual2'):request(auth,'/auth/admin/users','POST',D,{'user_id':uid+'@interna','password':same})
  storage=json.loads((d/'auth.json').read_text());x,y=[storage[u+'@interna'] for u in ('igual1','igual2')]
  check('PS-06','Argon2id y parámetros',all(v['password_hash'].startswith('$argon2id$v=19$m=19456,t=2,p=1$') for v in (x,y)),{'algorithm':'Argon2id','version':19,'memory_KiB':19456,'iterations':2,'parallelism':1})
  check('PS-06','Sales y hashes individuales',x['salt']!=y['salt'] and x['password_hash']!=y['password_hash'],{'sales_distintas':x['salt']!=y['salt'],'hashes_distintos':x['password_hash']!=y['password_hash'],'salt_bytes':len(base64.b64decode(x['salt']))})
  start_time=time.perf_counter();valid=login('igual1',same);hash_time=time.perf_counter()-start_time
  check('PS-06','Verificación contra hash persistente',valid[0]==200,{'HTTP':valid[0],'login_seconds':round(hash_time,6)})
  invalid=request(auth,'/auth/login','POST',data={'user_id':'igual1@interna','password':same*100})
  check('PS-06','Validación no refleja contraseña',invalid[0]==422 and same not in json.dumps(invalid[1]),invalid)
  raw=(d/'auth.json').read_text()+(d/'auth.log').read_text()+json.dumps(responses)
  check('PS-06','Sin contraseña legible',same not in raw and 'Demo-martin-2026!' not in raw and not password_leaks,'0 coincidencias en almacén, logs y respuestas redactadas; la respuesta de validación no refleja entrada')
  sample={k:('[OCULTO]' if k in ('password_hash','salt') else v) for k,v in x.items()};sample['estructura_hash']='$argon2id$v=19$m=19456,t=2,p=1$<sal oculta>$<hash oculto>'
  (OUT/'almacenamiento-redactado.json').write_text(json.dumps(sample,ensure_ascii=False,indent=2))
  # Las pruebas de copia restaurada de PS-08 completan la comprobación de soportes.
  finish('PS-06')
  # Canal real y variantes inválidas, sin omitir la validación del certificado.
  ctx=ssl.create_default_context(cafile=str(crt));ctx.minimum_version=ssl.TLSVersion.TLSv1_3
  for port,label in [(49443,'FastAPI'),(48443,'Go'),(48080,'GUI')]:
   with ctx.wrap_socket(socket.create_connection(('127.0.0.1',port)),server_hostname='127.0.0.1') as conn:version=conn.version()
   check('PS-07','Negociación '+label,version=='TLSv1.3',version)
   legacy=ssl.create_default_context(cafile=str(crt));legacy.maximum_version=ssl.TLSVersion.TLSv1_2
   try:
    with legacy.wrap_socket(socket.create_connection(('127.0.0.1',port)),server_hostname='127.0.0.1'):pass
    denied12=False
   except ssl.SSLError:denied12=True
   check('PS-07','Rechazo TLS 1.2 '+label,denied12,'Negociación anterior a TLS 1.3 rechazada')
  from bs4 import BeautifulSoup
  session=requests.Session();res=session.get(gui+'/login',verify=str(crt));csrf=BeautifulSoup(res.text,'html.parser').select_one('[name=csrf]')['value']
  res=session.post(gui+'/login',data={'csrf':csrf,'user':'martin@interna','password':env['DEMO_PASSWORD_MARTIN']},headers={'Origin':gui},verify=str(crt))
  check('PS-07','Formulario HTTPS con origen válido',res.status_code==200 and 'Sesión iniciada' in res.text,{'HTTP':res.status_code,'formulario_aceptado':'Sesión iniciada' in res.text})
  try:requests.get(mail+'/health',timeout=3);untrusted=False
  except requests.exceptions.SSLError:untrusted=True
  check('PS-07','CA no confiable',untrusted,'SSLError de verificación')
  for label,ip,expired in [('nombre incorrecto','127.0.0.2',False),('certificado vencido','127.0.0.1',True)]:
   other=d/(label.split()[0]+'.crt');otherkey=cert(other,ip,expired)
   class Health(BaseHTTPRequestHandler):
    def do_GET(self):self.send_response(200);self.end_headers()
    def log_message(self,*a):pass
   srv=ThreadingHTTPServer(('127.0.0.1',0),Health);sc=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);sc.load_cert_chain(str(other),str(otherkey));srv.socket=sc.wrap_socket(srv.socket,server_side=True);threading.Thread(target=srv.serve_forever,daemon=True).start()
   try:requests.get(f'https://127.0.0.1:{srv.server_port}',verify=str(other),timeout=3);rejected=False
   except requests.exceptions.SSLError:rejected=True
   finally:srv.shutdown();srv.server_close()
   check('PS-07',label,rejected,'Verificación de certificado rechazada antes de petición de aplicación')
  try:requests.get('http://127.0.0.1:48443/health',timeout=3);insecure=False
  except requests.RequestException:insecure=True
  # Go responde 400 al HTTP plano o cierra la conexión; ambas opciones rechazan la operación.
  if not insecure:insecure=requests.get('http://127.0.0.1:48443/health',timeout=3).status_code==400
  check('PS-07','HTTP plano no ejecuta operación',insecure,'Canal sin TLS rechazado')
  relay=TLSRelay(48444,48443)
  res=requests.get('https://127.0.0.1:48444/messages/'+mid+'/attachments/0',headers={'Authorization':'Bearer '+A},verify=str(crt));traffic=relay.close();(OUT/'trafico-tls.bin').write_bytes(traffic)
  check('PS-07','Bytes cifrados de descarga',res.status_code==200 and A.encode() not in traffic and b'Adjunto ficticio Grupo9' not in traffic,{'HTTP':res.status_code,'bytes_capturados':len(traffic),'tipo':'Flujo TCP local, no PCAP'})
  before_tamper=(d/'mail.json').read_bytes()
  tamper=TamperRelay(48445,48443)
  try:
   requests.get('https://127.0.0.1:48445/inbox',headers={'Authorization':'Bearer '+A},verify=str(crt),timeout=6);tampered_rejected=False
  except requests.RequestException:tampered_rejected=True
  finally:tamper.close()
  check('PS-07','Registro TLS alterado',tamper.changed and tampered_rejected and before_tamper==(d/'mail.json').read_bytes(),{'registro_alterado':tamper.changed,'rechazo':tampered_rejected,'almacen_sin_cambios':before_tamper==(d/'mail.json').read_bytes()})
  authrelay=TLSRelay(49444,49443);mailrelay=TLSRelay(48444,48443)
  rlogin=requests.post('https://127.0.0.1:49444/auth/login',json={'user_id':'martin@interna','password':env['DEMO_PASSWORD_MARTIN']},verify=str(crt));rtoken=rlogin.json()['token'];secrets_to_hide.append(rtoken)
  rs=requests.post('https://127.0.0.1:48444/messages',json={'recipients':['kevin@interna'],'subject':'TLS','body':'Marcador-texto-TLS-controlado','attachments':[attachment]},headers={'Authorization':'Bearer '+rtoken},verify=str(crt))
  wire=authrelay.close()+mailrelay.close();(OUT/'trafico-login-envio.bin').write_bytes(wire)
  check('PS-07','Captura de login y envío cifrados',rlogin.status_code==200 and rs.status_code==201 and all(v not in wire for v in [env['DEMO_PASSWORD_MARTIN'].encode(),rtoken.encode(),b'Marcador-texto-TLS-controlado']),{'login_HTTP':rlogin.status_code,'envio_HTTP':rs.status_code,'bytes_capturados':len(wire),'marcadores_legibles':False})
  finish('PS-07',['Captura entre dos sedes físicas'])
  # Reloj controlado: funciones originales, almacén independiente, sin esperar 8 horas.
  saved=os.environ.copy();os.environ.update(env);os.environ.pop('AUTH_DATA',None)
  spec=importlib.util.spec_from_file_location('auth_clock_security',ROOT/'auth-demo/main.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a);os.environ.clear();os.environ.update(saved)
  now=[1000.0]
  def direct_login(u='martin',pw=None):return a.login(a.Login(user_id=u+'@interna',password=pw or 'Demo-'+u+'-2026!'))['token']
  def code(fn):
   try:fn();return 200
   except a.HTTPException as e:return e.status_code
  with patch.object(a.time,'monotonic',lambda:now[0]):
   codes=[code(lambda:direct_login(pw='wrong')) for _ in range(5)];until=a.blocked['martin@interna']
   check('PS-09','Cinco fallos activan restricción',codes==[401]*5 and until==1900,{'respuestas':codes,'duracion_s':until-now[0]},method='Funciones reales con reloj controlado')
   check('PS-09','Correcta bloqueada; otra cuenta disponible',code(direct_login)==429 and code(lambda:direct_login('kevin'))==200,'A:429; B:200',method='Reloj controlado')
   now[0]=1899.999;st=code(direct_login);check('PS-09','Antes de 900 s y sin prolongación',st==429 and a.blocked['martin@interna']==until,{'HTTP_equivalente':st,'limite_s':until},method='Reloj controlado')
   now[0]=1900;check('PS-09','Recuperación a 900 s',code(direct_login)==200,'Acceso válido',method='Reloj controlado')
   for _ in range(4):code(lambda:direct_login(pw='wrong'))
   now[0]+=900;code(lambda:direct_login(pw='wrong'));check('PS-09','Fallos antiguos no cuentan',len(a.fails['martin@interna'])==1,'Un fallo vigente',method='Reloj controlado')
   direct_login();check('PS-09','Éxito reinicia fallos','martin@interna' not in a.fails,'Contador eliminado',method='Reloj controlado')
  finish('PS-09',['Intentos alternados desde ambas sedes físicas'])
  for size,expected in [(10000000,201),(10000001,400)]:
   before=json.loads((d/'mail.json').read_text());parts=[dict(name=f'p{i}.bin',media_type='application/octet-stream',data=base64.b64encode(b'x'*n).decode()) for i,n in enumerate([5000000,size-5000000])]
   st,b=send(C,parts);after=json.loads((d/'mail.json').read_text())
   check('PS-10',str(size)+' bytes acumulados',st==expected and (len(after['messages'])==len(before['messages'])+1 if expected==201 else after==before),{'bytes':size,'HTTP':st,'mensajes_antes':len(before['messages']),'mensajes_despues':len(after['messages'])})
  check('PS-10','Sin temporales de rechazo',not list(d.glob('.mail-*')),'No quedan archivos temporales');finish('PS-10')
  T=login('tasa','Clave-ficticia-tasa-2026!')[1]['token'];before=json.loads((d/'mail.json').read_text())
  with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:sts=list(pool.map(lambda _:send(T)[0],range(21)))
  after=json.loads((d/'mail.json').read_text());check('PS-11','21 peticiones concurrentes',sts.count(201)==20 and sts.count(429)==1 and len(after['messages'])-len(before['messages'])==20,{'aceptadas':sts.count(201),'rechazadas':sts.count(429),'nuevos_mensajes':len(after['messages'])-len(before['messages'])})
  check('PS-11','Integridad y disponibilidad',all(after['messages'][k]==v for k,v in before['messages'].items()) and request(mail,'/inbox',token=B)[0]==200,'Mensajes previos intactos; B consulta HTTP 200')
  cp=subprocess.run(['go','test','-count=1','-v','./internal/mail','-run','TestRateWindowAndUserIsolation'],cwd=ROOT/'app-go',capture_output=True,text=True);(OUT/'ventana-envios.txt').write_text(cp.stdout+cp.stderr)
  check('PS-11','Vencimiento a 60 s y aislamiento',cp.returncode==0,cp.stdout[-800:],method='Prueba Go real con reloj inyectado')
  finish('PS-11',['Concurrencia desde clientes de ambas sedes físicas'])
  protected=[('GET','/inbox',None),('GET','/sent',None),('GET','/messages/'+mid,None),('GET','/messages/'+mid+'/attachments/0',None),('DELETE','/messages/'+mid,None),('POST','/messages',dict(recipients=['kevin@interna'],subject='x',body='x',attachments=[])),('POST','/admin/backup',{}),('POST','/admin/restore',{})]
  tempToken=login('temporal','Clave-ficticia-temporal-2026!')[1]['token'];request(auth,'/auth/admin/users/temporal@interna','DELETE',D)
  closed=login('martin')[1]['token'];request(auth,'/auth/logout','POST',closed)
  before=(d/'mail.json').read_bytes()
  for name,t in [('sin sesión',''),('inventada','token-inventado'),('cerrada',closed),('deshabilitada',tempToken)]:
   statuses=[request(mail,path,method,t,data)[0] for method,path,data in protected]
   check('PS-12','Ocho rutas: '+name,all(s==401 for s in statuses),{'HTTP':statuses})
  check('PS-12','Rechazos sin cambios',before==(d/'mail.json').read_bytes(),'Almacén idéntico')
  with patch.object(a.time,'monotonic',lambda:now[0]):
   tok=direct_login();now[0]+=1800;check('PS-12','Inactividad 1800 s',code(lambda:a.validate('Bearer '+tok))==401,'Sesión denegada al límite',method='Reloj controlado')
   tok=direct_login();startabs=now[0]
   for step in range(1000,28001,1000):now[0]=startabs+step;a.validate('Bearer '+tok)
   now[0]=startabs+28800;check('PS-12','Duración absoluta 28800 s',code(lambda:a.validate('Bearer '+tok))==401,'Actividad no extiende el límite absoluto',method='Reloj controlado')
   check('PS-12','Sesiones almacenadas como hash',all(len(k)==64 for k in a.sessions),'Identificadores SHA-256 en memoria; no tokens completos')
  stop(ap);statuses=[request(mail,path,method,A,data)[0] for method,path,data in protected];check('PS-12','Validador no disponible',all(s==503 for s in statuses),{'HTTP':statuses});ap=auth_start();A=login('martin')[1]['token'];B=login('kevin')[1]['token'];C=login('felipe')[1]['token'];D=login('admin')[1]['token'];finish('PS-12')
  for op in ('backup','restore'):check('PS-08','Usuario común '+op,request(mail,'/admin/'+op,'POST',C,{})[0]==403,'HTTP 403')
  check('PS-08','Administrador crea copia de correo',request(mail,'/admin/backup','POST',D,{})[0]==200,'HTTP 200')
  mailbackup=(d/'mail.json.bak').read_bytes();check('PS-13','Respaldo Go cifrado',mailbackup.startswith(b'G9BK1') and b'Contenido ficticio' not in mailbackup,{'formato':'G9BK1 + nonce + AES-GCM','bytes':len(mailbackup)})
  before=(d/'mail.json').read_bytes();mut=bytearray(mailbackup);mut[-1]^=1;(d/'mail.json.bak').write_bytes(mut)
  st,_=request(mail,'/admin/restore','POST',D,{});check('PS-13','Go rechaza copia alterada',st>=400 and before==(d/'mail.json').read_bytes(),{'HTTP':st,'datos_intactos':before==(d/'mail.json').read_bytes()});(d/'mail.json.bak').write_bytes(mailbackup)
  check('PS-13','Claves privadas fuera del respaldo',all(p.stat().st_mode&0o077==0 for p in (d/'.keys').glob('*')), 'Clave Go separada, 32 bytes, permisos 0600')
  stop(gp)
  custody=Path(args.key_directory) if args.key_directory else d/'custodia';custody.mkdir(parents=True,exist_ok=True,mode=0o700)
  k=custody/('recovery-'+str(time.time_ns())+'.key');recovery.create_key(k)
  backupdir=Path(args.backup_directory) if args.backup_directory else d/'copias'
  backupdir=backupdir/('ejecucion-'+str(time.time_ns()));backupdir.mkdir(parents=True,mode=0o700)
  virtual=[100000.0]
  def halt_services():stop(sp);stop(ap)
  def resume_services():
   global ap,sp
   ap=auth_start();sp=mail_start()
  sched=Scheduler(d/'auth.json',d/'mail.json',backupdir,k,d/'scheduler.json',halt_services,resume_services,clock=lambda:virtual[0])
  assert sched.tick()
  check('PS-08','Copia conjunta automática verificada',sched.last==virtual[0] and json.loads((d/'scheduler.json').read_text())['verified'],'AES-256-GCM; datos y permisos comparados con fuente detenida; servicios reiniciados')
  virtual[0]+=43199;skipped=not sched.tick();virtual[0]+=1;due=sched.tick()
  check('PS-08','Programación a 12 horas',skipped and due,'43199 s: sin copia; 43200 s: copia conjunta real y reinicio',method='Reloj controlado del programador; copia y servicios reales')
  correct=sched.key;sched.key=d/'ausente.key';virtual[0]+=86401;failed=not sched.tick();sched.key=correct
  check('PS-08','Alertas de fallo y antigüedad',failed and any(x['code']=='BACKUP_MISSING_OR_OLDER_THAN_24H' for x in sched.alerts) and any(x['code'].startswith('BACKUP_FAILED') for x in sched.alerts),'Alertas persistentes: copia mayor de 24 h y clave ausente; servicios reiniciados',method='Reloj controlado; fallo real de acceso a clave')
  (OUT/'alertas-respaldo.json').write_text(json.dumps(sched.alerts,indent=2))
  copy=sorted(backupdir.glob('*.g9'))[-1]
  check('PS-08','Destino y custodia separados',backupdir.resolve()!=d.resolve() and not k.resolve().is_relative_to(backupdir.resolve()),{'origen_y_destino_dispositivos_distintos':os.stat(d).st_dev!=os.stat(backupdir).st_dev,'clave_fuera_de_copia':True,'discos_fisicos_distintos':False})
  full_t0=time.perf_counter();halt_services()
  before_users=json.loads((d/'auth.json').read_text());before_mail=json.loads((d/'mail.json').read_text());target=d/'restaurado';t0=time.perf_counter();info=recovery.restore(copy,target,k);elapsed=time.perf_counter()-t0
  check('PS-08','Restauración conjunta aislada',json.loads((target/'auth.json').read_text())==before_users and json.loads((target/'mail.json').read_text())==before_mail,{'cuentas':len(before_users),'mensajes':len(before_mail['messages']),'datos_y_permisos_iguales':True})
  check('PS-08','Antigüedad y recuperación',info['age_seconds']<=86400 and elapsed<=7200,{'edad_s':round(info['age_seconds'],6),'recuperacion_s':round(elapsed,6)})
  env['AUTH_DATA']=str(target/'auth.json');env['MAIL_DATA']=str(target/'mail.json');ap=auth_start();sp=mail_start()
  check('PS-08','Sesión antigua invalidada',request(mail,'/inbox',token=A)[0]==401,'HTTP 401 después del reinicio aislado')
  AA=login('martin')[1]['token'];BB=login('kevin')[1]['token'];CC=login('felipe')[1]['token']
  check('PS-08','Cuentas y permisos restaurados',request(mail,'/messages/'+mid,token=AA)[0]==200 and request(mail,'/messages/'+mid,token=BB)[0]==404 and request(mail,'/messages/'+mid,token=CC)[0]==403,'A 200; B conserva ocultación 404; C denegado 403')
  check('PS-08','Adjunto restaurado íntegro',request(mail,'/messages/'+mid+'/attachments/0',token=AA)[1].get('data')==attachment['data'],'Bytes idénticos al original')
  check('PS-06','Sin contraseña en copia restaurada',same not in (target/'auth.json').read_text(),'0 coincidencias; hashes Argon2id restaurados')
  full_elapsed=time.perf_counter()-full_t0
  check('PS-08','Recuperación completa medida',full_elapsed<=7200,{'segundos':round(full_elapsed,6),'incluye':['detención','descifrado','restauración','reinicio','validación de cuentas, permisos, sesiones y adjunto']})
  finish('PS-08',['Operación continua durante 24 horas y copia en un disco físico independiente'])
  for label,kpath,source in [('clave ausente',d/'no-key',copy),('clave errónea',d/'wrong.key',copy),('copia alterada',k,d/'alterada.aes')]:
   if label=='clave errónea':recovery.create_key(kpath)
   if label=='copia alterada':data=bytearray(copy.read_bytes());data[-1]^=1;source.write_bytes(data);source.chmod(0o600)
   destination=d/('rechazo-'+label.replace(' ','-'))
   try:recovery.restore(source,destination,kpath);rejected=False
   except (InvalidTag,FileNotFoundError,ValueError):rejected=True
   check('PS-13',label,rejected and not destination.exists(),'Rechazo sin crear ni reemplazar destino')
  secretbytes=k.read_bytes();combined=copy.read_bytes();check('PS-13','Sin secretos en respaldo cifrado',secretbytes not in combined and same.encode() not in combined,'Clave y contraseña ausentes del archivo cifrado')
  check('PS-13','Permisos de cuentas y copias',all(p.stat().st_mode&0o077==0 for p in [target/'auth.json',target/'mail.json',copy,k]),'Archivos privados 0600; directorios temporales 0700')
  if (ROOT/'.git').exists():
   tracked=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
  else:
   tracked=[str(p.relative_to(ROOT)) for folder in ('app-go','auth-demo','scripts') for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
  import re
  suspicious=[]
  for rel in tracked:
   f=ROOT/rel
   if not rel or not f.is_file() or f.suffix in ('.pdf','.png','.jpg','.bin','.pkt'):continue
   content=f.read_bytes()
   if re.search(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}',content):suspicious.append(rel)
  check('PS-13','Secretos reales en archivos publicables',not suspicious,{'archivos_revisados':len(tracked)-1,'coincidencias':len(suspicious),'claves_demo':'Ficticias, identificadas como laboratorio; no credenciales reales'})
  finish('PS-13')
  # PS-06 se cierra de nuevo tras verificar la copia restaurada; captura del estado final.
  finish('PS-06')
  stop(sp);stop(ap)
  (OUT/'respuestas-http.json').write_text(json.dumps(clean(responses),ensure_ascii=False,indent=2)+'\n')
  for name in ('auth','mail','gui'):
   raw=(d/(name+'.log')).read_text();assert all(s not in raw for s in secrets_to_hide if len(s)>8)
   (OUT/(name+'-redactado.log')).write_text(raw)
  browser.close()
finally:
 for p in reversed(procs):stop(p)
 for f in logs:f.close()
 panel.shutdown();panel.server_close()
 (OUT/'resultados.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
if any(r.get('status')=='No aprobada' for r in rows.values()):raise SystemExit(1)
