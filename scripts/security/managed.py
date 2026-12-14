"""Arranque opcional del laboratorio con copias conjuntas supervisadas."""
import argparse,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--backups',required=True);p.add_argument('--key',required=True);a=p.parse_args()
runtime=ROOT/'runtime';runtime.mkdir(exist_ok=True,mode=0o700)
def absolute(value,base):return str((base/Path(value)).resolve())
env=dict(os.environ)
for name,role in [('MARTIN','martin'),('KEVIN','kevin'),('FELIPE','felipe'),('ADMIN','admin')]:env.setdefault('DEMO_PASSWORD_'+name,'Demo-'+role+'-2026!')
env['AUTH_DATA']=absolute(env.get('AUTH_DATA','runtime/auth.json'),ROOT)
env['MAIL_DATA']=absolute(env.get('MAIL_DATA','../runtime/mail.json'),ROOT/'app-go')
for k,default in [('AUTH_TLS_CERT','runtime/tls/server.crt'),('AUTH_TLS_KEY','runtime/tls/server.key')]:env[k]=absolute(env.get(k,default),ROOT)
for k,default in [('TLS_CERT','../runtime/tls/server.crt'),('TLS_KEY','../runtime/tls/server.key'),('TLS_CA','../runtime/tls/server.crt'),('GUI_TLS_CERT','../runtime/tls/server.crt'),('GUI_TLS_KEY','../runtime/tls/server.key')]:env[k]=absolute(env.get(k,default),ROOT/'app-go')
env.setdefault('AUTH_LISTEN_HOST','127.0.0.1');env.setdefault('AUTH_LISTEN_PORT','9443');env.setdefault('MAIL_LISTEN','127.0.0.1:8443');env.setdefault('GUI_LISTEN','127.0.0.1:8080');env.setdefault('AUTH_URL','https://127.0.0.1:9443');env.setdefault('MAIL_URL','https://127.0.0.1:8443')
# No copia el entorno completo a disco; solo configuración del proyecto.
allowed={k:v for k,v in env.items() if k.startswith(('AUTH_','MAIL_','TLS_','GUI_','DEMO_PASSWORD_'))}
services=[]
for name,argv,health in [('auth',[sys.executable,str(ROOT/'auth-demo/serve_tls.py')],env['AUTH_URL']+'/health'),('mail-server',[str(runtime/'mail-server')],env['MAIL_URL']+'/health'),('mail-gui',[str(runtime/'mail-gui')],'https://'+env['GUI_LISTEN']+'/login')]:
 if name!='auth':subprocess.run(['go','build','-o',str(runtime/name),'./cmd/'+name],cwd=ROOT/'app-go',check=True)
 services.append(dict(argv=argv,cwd=str(ROOT/'app-go'),env=allowed,log=str(runtime/(name+'.log')),health=health))
config=dict(auth=env['AUTH_DATA'],mail=env['MAIL_DATA'],destination=str(Path(a.backups).resolve()),key=str(Path(a.key).resolve()),state=str(runtime/'backup-state.json'),ca=env['TLS_CA'],services=services)
f=runtime/'backup-private.json';fd=os.open(f,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
with os.fdopen(fd,'w') as out:json.dump(config,out)
os.execv(sys.executable,[sys.executable,str(ROOT/'scripts/security/backup_manager.py'),'--config',str(f)])
