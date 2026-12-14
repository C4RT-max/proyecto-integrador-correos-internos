"""Supervisor local de copias conjuntas. Posee sus procesos; no detiene procesos ajenos.
Las pausas de mantenimiento detienen correo y autenticación, copian y reinician.
"""
import argparse, json, os, time, tempfile, subprocess, signal, threading
from pathlib import Path
import recovery

class Scheduler:
    def __init__(self, auth, mail, destination, key, state, stop, start, clock=time.time):
        self.auth=Path(auth);self.mail=Path(mail);self.destination=Path(destination)
        self.key=Path(key);self.state=Path(state);self.stop=stop;self.start=start;self.clock=clock
        self.last=None;self.alerts=[]
        if self.state.exists():
            v=json.loads(self.state.read_text());self.last=v.get('last_success')
    def alert(self,code):
        event={'time':self.clock(),'code':code};self.alerts.append(event)
        self.state.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        fd=os.open(str(self.state)+'.alerts.jsonl',os.O_CREAT|os.O_APPEND|os.O_WRONLY,0o600)
        with os.fdopen(fd,'a') as f:f.write(json.dumps(event)+'\n')
        print(json.dumps(event),flush=True)
    def tick(self):
        now=self.clock()
        if self.last is None or now-self.last>86400:self.alert('BACKUP_MISSING_OR_OLDER_THAN_24H')
        if self.last is not None and 0<=now-self.last<43200:return False
        if self.last is not None and now<self.last:self.alert('CLOCK_MOVED_BACKWARDS')
        # Clave fuera de datos y destino; rutas privadas suministradas por el operador.
        if self.key.resolve().is_relative_to(self.destination.resolve()):
            self.alert('KEY_INSIDE_BACKUP_DESTINATION');return False
        try:
            self.stop()
            self.destination.mkdir(parents=True,exist_ok=True,mode=0o700)
            path=self.destination/('conjunto-'+str(time.time_ns())+'.g9')
            recovery.backup(self.auth,self.mail,path,self.key,True)
            # Descifrar y comparar mientras los servicios siguen detenidos.
            with tempfile.TemporaryDirectory(prefix='verificar-',dir=self.auth.parent) as t:
                restored=Path(t)/'datos';recovery.restore(path,restored,self.key)
                for src,name in [(self.auth,'auth.json'),(self.mail,'mail.json')]:
                    if json.loads(src.read_text())!=json.loads((restored/name).read_text()):raise ValueError('Consistency')
            self.last=now
            self.state.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            fd,tmp=tempfile.mkstemp(dir=self.state.parent)
            with os.fdopen(fd,'w') as f:json.dump({'last_success':now,'file':path.name,'verified':True},f);f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.state)
            return True
        except Exception as exc:
            # No incluir rutas privadas, claves ni mensajes de excepciones en las alertas.
            self.alert('BACKUP_FAILED_'+type(exc).__name__);return False
        finally:
            self.start()

class OwnedServices:
    def __init__(self,config):self.config=config;self.processes=[];self.logs=[]
    def stop(self):
        for p in reversed(self.processes):
            if p.poll() is None:p.terminate()
        for p in self.processes:
            try:p.wait(timeout=20)
            except subprocess.TimeoutExpired:
                p.kill();p.wait();raise RuntimeError('Service did not stop cleanly')
        self.processes=[]
        for f in self.logs:f.close()
        self.logs=[]
    def start(self):
        import requests
        if any(p.poll() is None for p in self.processes):return
        self.processes=[]
        for s in self.config['services']:
            env=os.environ.copy();env.update(s.get('env',{}))
            log=Path(s['log']);log.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            fd=os.open(log,os.O_CREAT|os.O_APPEND|os.O_WRONLY,0o600);f=os.fdopen(fd,'a');self.logs.append(f)
            p=subprocess.Popen(s['argv'],cwd=s['cwd'],env=env,stdout=f,stderr=f);self.processes.append(p)
            for _ in range(150):
                try:
                    if requests.get(s['health'],verify=self.config['ca'],timeout=1).status_code==200:break
                except requests.RequestException:pass
                if p.poll() is not None:raise RuntimeError('Service exited')
                time.sleep(.1)
            else:raise RuntimeError('Service not ready')
    def healthy(self):return bool(self.processes) and all(p.poll() is None for p in self.processes)

def main():
    p=argparse.ArgumentParser();p.add_argument('--config',required=True);a=p.parse_args()
    cfg=json.loads(Path(a.config).read_text());owned=OwnedServices(cfg)
    lockpath=Path(cfg['state']+'.lock');lockpath.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    import fcntl
    with lockpath.open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        scheduler=Scheduler(cfg['auth'],cfg['mail'],cfg['destination'],cfg['key'],cfg['state'],owned.stop,owned.start)
        done=threading.Event()
        signal.signal(signal.SIGTERM,lambda *_:done.set());signal.signal(signal.SIGINT,lambda *_:done.set())
        try:
            owned.start()
            while not done.is_set():
                if not owned.healthy():scheduler.alert('SERVICE_EXITED');owned.stop();owned.start()
                scheduler.tick();done.wait(60)
        finally:owned.stop()
if __name__=='__main__':main()
