"""Copias coordinadas de cuentas y correo: ejecutar con ambos servicios detenidos.
La clave es un archivo privado externo al archivo cifrado. Restaurar a un directorio nuevo.
"""
import argparse,json,os,secrets,stat,time,tempfile,shutil
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
MAGIC=b'G9REC1'
def private(path):
    p=Path(path)
    if p.stat().st_mode & 0o077:raise ValueError('Permisos excesivos en archivo privado')
    return p.read_bytes()
def create_key(path):
    p=Path(path);p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'wb') as f:f.write(AESGCM.generate_key(bit_length=256))
def backup(auth,mail,destination,key,services_stopped=False):
    if not services_stopped:raise ValueError('Detenga ambos servicios antes de la copia coordinada')
    keybytes=private(key)
    accounts=json.loads(private(auth));messages=json.loads(private(mail))
    for v in accounts.values():
        if not v['password_hash'].startswith('$argon2id$'):raise ValueError('Registro de contraseña incompatible')
    if not {'messages','hidden','read_by_user'}<=messages.keys():raise ValueError('Almacén de correo incompleto')
    payload=json.dumps(dict(created_at=time.time(),accounts=accounts,mail=messages)).encode()
    nonce=secrets.token_bytes(12);data=MAGIC+nonce+AESGCM(keybytes).encrypt(nonce,payload,MAGIC)
    dest=Path(destination);dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    return {'bytes':len(data),'algorithm':'AES-256-GCM'}
def restore(source,target,key):
    data=private(source)
    if not data.startswith(MAGIC):raise ValueError('Formato inválido')
    n=len(MAGIC);plain=AESGCM(private(key)).decrypt(data[n:n+12],data[n+12:],MAGIC)
    payload=json.loads(plain)
    age=time.time()-payload['created_at']
    if age<0 or age>86400:raise ValueError('Respaldo fuera de la antigüedad permitida')
    dest=Path(target)
    if dest.exists():raise ValueError('La restauración aislada requiere un destino nuevo')
    dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=Path(tempfile.mkdtemp(prefix='.restore-',dir=dest.parent))
    try:
        for name,content in [('auth.json',payload['accounts']),('mail.json',payload['mail'])]:
            fd=os.open(tmp/name,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            with os.fdopen(fd,'w') as f:json.dump(content,f);f.flush();os.fsync(f.fileno())
        os.rename(tmp,dest)
    finally:
        if tmp.exists():shutil.rmtree(tmp)
    return {'age_seconds':age,'accounts':len(payload['accounts']),'messages':len(payload['mail']['messages'])}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['key','backup','restore']);p.add_argument('--key',required=True);p.add_argument('--auth');p.add_argument('--mail');p.add_argument('--output');p.add_argument('--source');p.add_argument('--services-stopped',action='store_true');a=p.parse_args()
    if a.action=='key':create_key(a.key)
    elif a.action=='backup':print(backup(a.auth,a.mail,a.output,a.key,a.services_stopped))
    else:print(restore(a.source,a.output,a.key))
