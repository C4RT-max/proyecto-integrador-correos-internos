"""Servicio FastAPI de demostración; no sustituye el servicio oficial sin revisión."""
import os, time, hashlib, secrets, hmac, threading
from collections import defaultdict
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
import re
app = FastAPI(title='Autenticación de correos internos (demostración)')
lock = threading.RLock()
users = {}
sessions = {}
fails = defaultdict(list)
blocked = {}
ITERATIONS = 600_000
class Login(BaseModel):
    user_id: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=1024)
class User(BaseModel):
    user_id: str = Field(min_length=1, max_length=128)
class NewUser(Login):
    pass


def digest(pw, salt):
    return hashlib.pbkdf2_hmac('sha256', pw.encode(), salt, ITERATIONS)
for name, role in [('martin','employee'),('kevin','employee'),('felipe','employee'),('admin','admin')]:
    pw = os.environ.get('DEMO_PASSWORD_'+name.upper())
    if not pw:
        raise RuntimeError('Falta DEMO_PASSWORD_'+name.upper())
    salt = secrets.token_bytes(16)
    users[name+'@interna'] = (salt, digest(pw,salt),role,True)
    del pw

def token_from(authorization):
    if not authorization or not authorization.lower().startswith('bearer ') or not authorization[7:] or any(c.isspace() for c in authorization[7:]):
        raise HTTPException(401, 'Sesión inválida')
    return authorization[7:]

def validate(authorization):
    t=token_from(authorization)
    now=time.monotonic()
    with lock:
        s=sessions.get(t)
        if not s or now-s[1]>=28800 or now-s[2]>=1800 or not users.get(s[0],(None,None,None,False))[3]:
            sessions.pop(t,None)
            raise HTTPException(401,'Sesión inválida')
        sessions[t]=(s[0],s[1],now)
        return {'user_id':s[0],'role':users[s[0]][2]}
@app.post('/auth/login')
def login(data: Login):
    uid=data.user_id
    with lock:
        now=time.monotonic()
        # Eliminar estados vencidos para no retenerlos indefinidamente.
        for k,v in list(sessions.items()):
            if now-v[1]>=28800 or now-v[2]>=1800:
                sessions.pop(k,None)
        for k,until in list(blocked.items()):
            if until<=now:
                blocked.pop(k,None)
        for k,attempts in list(fails.items()):
            recent=[t for t in attempts if now-t<900]
            if recent: fails[k]=recent
            else: fails.pop(k,None)
        if blocked.get(uid,0)>now:
            raise HTTPException(429,'Acceso temporalmente bloqueado')
        rec=users.get(uid)
        # Mantener coste de hash incluso para cuenta inexistente.
        candidate=digest(data.password,rec[0] if rec else bytes(16))
        if not rec or not rec[3] or not hmac.compare_digest(candidate,rec[1]):
            fails[uid]=[t for t in fails[uid] if now-t<900]+[now]
            if len(fails[uid])>=5:
                blocked[uid]=now+900
                fails[uid]=[]
            raise HTTPException(401,'Credenciales inválidas')
        fails.pop(uid,None)
        now=time.monotonic()
        t=secrets.token_urlsafe(32)
        sessions[t]=(uid,now,now)
        return {'token':t}
@app.post('/auth/validate')
def check(authorization: str | None=Header(default=None)):
    return validate(authorization)
@app.post('/auth/exists')
def exists(data: User, authorization: str | None=Header(default=None)):
    with lock:
        validate(authorization)
        if not users.get(data.user_id,(None,None,None,False))[3]:
            raise HTTPException(404,'Usuario no existe')
        return {'exists':True}
@app.post('/auth/logout')
def logout(authorization: str | None=Header(default=None)):
    with lock:
        sessions.pop(token_from(authorization),None)
    return {'status':'ok'}
@app.get('/health')
def health():
    return {'status':'ok'}


def require_admin(authorization):
    principal=validate(authorization)
    if principal['role']!='admin':
        raise HTTPException(403,'Acceso denegado')

@app.post('/auth/admin/users',status_code=201)
def create_user(data: NewUser, authorization: str | None=Header(default=None)):
    """Alta de empleado ficticio, solo en FastAPI de laboratorio."""
    with lock:
        require_admin(authorization)
        if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{0,63}@interna',data.user_id):
            raise HTTPException(400,'Identificador interno inválido')
        if len(data.password)<12:
            raise HTTPException(400,'La clave requiere al menos 12 caracteres')
        if data.user_id in users:
            raise HTTPException(409,'Identificador ya registrado')
        salt=secrets.token_bytes(16)
        users[data.user_id]=(salt,digest(data.password,salt),'employee',True)
        return {'user_id':data.user_id,'role':'employee'}

@app.delete('/auth/admin/users/{user_id}')
def disable_user(user_id: str, authorization: str | None=Header(default=None)):
    """Baja lógica: conserva identidad histórica, revoca sesiones."""
    with lock:
        require_admin(authorization)
        rec=users.get(user_id)
        if not rec or not rec[3]:
            raise HTTPException(404,'Usuario no existe')
        if rec[2]=='admin':
            raise HTTPException(403,'No se puede deshabilitar al administrador')
        users[user_id]=(rec[0],rec[1],rec[2],False)
        for t,v in list(sessions.items()):
            if v[0]==user_id:
                sessions.pop(t,None)
        return {'status':'disabled'}
