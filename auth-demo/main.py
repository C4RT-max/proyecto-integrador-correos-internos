"""Servicio FastAPI de demostración; no sustituye el servicio oficial sin revisión."""
import os, time, hashlib, secrets, hmac, threading, json, base64, tempfile, logging
from pathlib import Path
from typing import Literal
from argon2 import PasswordHasher, Type
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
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
PASSWORD_HASHER = PasswordHasher(memory_cost=19456, time_cost=2, parallelism=1, salt_len=16, hash_len=32, type=Type.ID)
DATA_PATH = Path(os.environ['AUTH_DATA']) if os.environ.get('AUTH_DATA') else None

def audit(actor, action, resource, result):
    logging.getLogger('uvicorn.error').info(json.dumps(dict(actor=actor, action=action, resource=resource, result=result, timestamp=time.time()), ensure_ascii=False))

@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    # La respuesta de validación no reproduce contraseñas ni cuerpos recibidos.
    return JSONResponse(status_code=422, content={'detail':'Solicitud inválida'})

def save_users():
    if DATA_PATH is None:
        return
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    content = {u: {'salt':base64.b64encode(v[0]).decode(), 'password_hash':v[1], 'role':v[2], 'active':v[3]} for u,v in users.items()}
    fd, name = tempfile.mkstemp(prefix='.auth-', dir=DATA_PATH.parent)
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(content, f); f.flush(); os.fsync(f.fileno())
        os.replace(name, DATA_PATH)
    finally:
        if os.path.exists(name): os.unlink(name)

def session_key(token):
    return hashlib.sha256(token.encode()).hexdigest()

class Login(BaseModel):
    user_id: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=1024)
class User(BaseModel):
    user_id: str = Field(min_length=1, max_length=128)
class NewUser(Login):
    pass


def digest(pw, salt):
    return PASSWORD_HASHER.hash(pw, salt=salt)
if DATA_PATH is not None and DATA_PATH.exists():
    for uid, v in json.loads(DATA_PATH.read_text()).items():
        if not v['password_hash'].startswith('$argon2id$v=19$m=19456,t=2,p=1$') or v['role'] not in ('employee','admin') or type(v['active']) is not bool:
            raise RuntimeError('Almacén de cuentas incompatible; no se modifica automáticamente')
        users[uid]=(base64.b64decode(v['salt'],validate=True),v['password_hash'],v['role'],v['active'])
else:
    for name, role in [('martin','employee'),('kevin','employee'),('felipe','employee'),('admin','admin')]:
        pw=os.environ.get('DEMO_PASSWORD_'+name.upper())
        if not pw: raise RuntimeError('Falta DEMO_PASSWORD_'+name.upper())
        salt=secrets.token_bytes(16)
        users[name+'@interna']=(salt,digest(pw,salt),role,True)
        del pw
    save_users()

def token_from(authorization):
    if not authorization or not authorization.lower().startswith('bearer ') or not authorization[7:] or any(c.isspace() for c in authorization[7:]):
        raise HTTPException(401, 'Sesión inválida')
    return authorization[7:]

def validate(authorization):
    t=session_key(token_from(authorization))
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
            audit(uid,'login',uid,'blocked')
            raise HTTPException(429,'Credenciales inválidas')
        rec=users.get(uid)
        # Mantener coste de hash incluso para cuenta inexistente.
        candidate=digest(data.password,rec[0] if rec else bytes(16))
        if not rec or not rec[3] or not hmac.compare_digest(candidate,rec[1]):
            fails[uid]=[t for t in fails[uid] if now-t<900]+[now]
            if len(fails[uid])>=5:
                blocked[uid]=now+900
                fails[uid]=[]
            audit(uid,'login',uid,'denied')
            raise HTTPException(401,'Credenciales inválidas')
        fails.pop(uid,None)
        now=time.monotonic()
        t=secrets.token_urlsafe(32)
        sessions[session_key(t)]=(uid,now,now)
        audit(uid,'login',uid,'allowed')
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
        sessions.pop(session_key(token_from(authorization)),None)
    return {'status':'ok'}
@app.get('/health')
def health():
    return {'status':'ok'}


def require_admin(authorization):
    principal=validate(authorization)
    if principal['role']!='admin':
        audit(principal['user_id'],'administration','accounts','denied')
        raise HTTPException(403,'Acceso denegado')
    return principal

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
        try: save_users()
        except Exception:
            users.pop(data.user_id,None); raise
        audit(validate(authorization)['user_id'],'create',data.user_id,'allowed')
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
        try: save_users()
        except Exception:
            users[user_id]=rec; raise
        audit(validate(authorization)['user_id'],'disable',user_id,'allowed')
        for t,v in list(sessions.items()):
            if v[0]==user_id:
                sessions.pop(t,None)
        return {'status':'disabled'}


class Profile(BaseModel):
    role: Literal['employee','admin']

@app.patch('/auth/admin/users/{user_id}/role')
def change_role(user_id: str, data: Profile, authorization: str | None=Header(default=None)):
    with lock:
        principal=require_admin(authorization)
        rec=users.get(user_id)
        if not rec or not rec[3]: raise HTTPException(404,'Usuario no existe')
        if rec[2]=='admin' and data.role=='employee' and sum(v[2]=='admin' and v[3] for v in users.values())<=1:
            raise HTTPException(409,'Debe conservarse un administrador activo')
        users[user_id]=(rec[0],rec[1],data.role,rec[3])
        try: save_users()
        except Exception:
            users[user_id]=rec; raise
        audit(principal['user_id'],'role',user_id,'allowed')
        return {'user_id':user_id,'role':data.role}
