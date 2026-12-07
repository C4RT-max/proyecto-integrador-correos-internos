"""Servicio FastAPI de demostración; no sustituye el servicio oficial sin revisión."""
import os, time, hashlib, secrets, hmac, threading
from collections import defaultdict
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel
app = FastAPI(title='Autenticación de correos internos (demostración)')
lock = threading.RLock()
users = {}
sessions = {}
fails = defaultdict(list)
blocked = {}
ITERATIONS = 600_000
class Login(BaseModel):
    user_id: str
    password: str
class User(BaseModel):
    user_id: str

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
    if not authorization or not authorization.startswith('Bearer '):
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
    now=time.monotonic()
    with lock:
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
        t=secrets.token_urlsafe(32)
        sessions[t]=(uid,now,now)
        return {'token':t}
@app.post('/auth/validate')
def check(authorization: str | None=Header(default=None)):
    return validate(authorization)
@app.post('/auth/exists')
def exists(data: User, authorization: str | None=Header(default=None)):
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
