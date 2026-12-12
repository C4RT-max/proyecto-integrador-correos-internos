"""Registro explícito de usabilidad. No escucha teclado ni guarda credenciales."""
import csv
import io
import json
import os
import statistics
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

TASKS = [
    ('login', 'Acceda con la cuenta ficticia facilitada para esta sesión.'),
    ('enviar', 'Envíe a felipe@interna un mensaje con asunto «Reunión» y texto «Confirmo asistencia».'),
    ('bandeja', 'Consulte los mensajes que ha recibido e identifique el mensaje «Bienvenida».'),
    ('enviados', 'Compruebe que su mensaje «Reunión» figura entre los mensajes enviados.'),
    ('leer', 'Abra el mensaje recibido «Bienvenida» y lea su contenido.'),
    ('eliminar', 'Elimine su copia del mensaje recibido «Bienvenida».'),
    ('cerrar', 'Cierre la sesión de correo.'),
]
ERROR_TYPES = ('navegacion', 'datos', 'interpretacion', 'teclado', 'tecnico')

def summary(rows):
    """Solo primeras rondas; repetición se informa por separado, sin inflar éxitos."""
    base = [r for r in rows if r['round'] == 1]
    def stats(items):
        return dict(observaciones=len(items), completadas_sin_ayuda=sum(r['success'] and not r['help'] for r in items),
                    tasa_sin_ayuda=round(100*sum(r['success'] and not r['help'] for r in items)/len(items),2) if items else None,
                    mediana_segundos=statistics.median(r['seconds'] for r in items) if items else None,
                    mediana_facilidad=statistics.median(r['rating'] for r in items) if items else None,
                    errores=sum(sum(r['errors'].values()) for r in items),
                    bloqueos_teclado=sum(r['errors']['teclado'] for r in items))
    result=stats(base)
    result['por_tarea']={t:stats([r for r in base if r['task']==t]) for t,_ in TASKS}
    complete = len(base)==21 and {(r['participant'],r['task']) for r in base}=={(p,t) for p in ('P1','P2','P3') for t,_ in TASKS}
    result['21_observaciones_completas']=complete
    result['cumple_propuesta']=complete and result['tasa_sin_ayuda']==100 and result['mediana_facilidad']>=4 and result['bloqueos_teclado']==0
    result['repeticiones']=[r for r in rows if r['round']>1]
    result['conclusion']=('Se cumplen los indicadores propuestos en la primera ronda.' if result['cumple_propuesta'] else 'Evaluación incompleta.' if not complete else 'Hay indicadores incumplidos; revisar los hallazgos y repetir las tareas afectadas.')
    return result

class Study:
    def __init__(self, directory, simulation=False, clock=time.monotonic):
        self.directory=Path(directory); self.directory.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.simulation=simulation; self.clock=clock; self.active=None; self.rows=[]
        self.id=uuid.uuid4().hex; self.path=self.directory/(self.id+'.json')
        self.agreements={}
        self.persist()
    def persist(self):
        data=self.export()
        temp=self.path.with_suffix('.tmp')
        with open(temp,'w',encoding='utf-8') as f:
            os.chmod(temp,0o600);json.dump(data,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
        temp.replace(self.path)
    def export(self):
        return dict(schema=1,study=self.id,mode='SIMULACIÓN — NO EVIDENCIA' if self.simulation else 'REAL',
                    agreements=self.agreements,observations=self.rows,summary=summary(self.rows))
    def begin(self, data):
        if self.active: raise ValueError('Hay una tarea en curso o pendiente de valorar.')
        p=data.get('participant');task=data.get('task');rnd=data.get('round',1)
        if p not in ('P1','P2','P3') or task not in dict(TASKS) or type(rnd)!=int or rnd<1: raise ValueError('Persona, tarea o ronda inválida.')
        if not all(data.get(k) is True for k in ('consent','external','thresholds')): raise ValueError('Confirme consentimiento, participante externo y criterios antes de medir.')
        if any(r['participant']==p and r['task']==task and r['round']==rnd for r in self.rows): raise ValueError('Observación duplicada; use una nueva ronda para repetir.')
        prior=[r['task'] for r in self.rows if r['participant']==p and r['round']==1]
        if rnd==1 and task!=TASKS[len(prior)][0]: raise ValueError('Complete las tareas en orden.')
        if rnd>1 and not any(r['participant']==p and r['task']==task for r in self.rows): raise ValueError('Falta la medición inicial.')
        now=datetime.now(timezone.utc).isoformat()
        self.agreements.setdefault(p,dict(consent=True,external=True,thresholds=True,at=now))
        self.active=dict(participant=p,task=task,round=rnd,started_at=now,start=self.clock())
        self.persist()
    def stop(self, abandoned=False):
        if not self.active or 'seconds' in self.active: raise ValueError('No hay una tarea cronometrada.')
        self.active['seconds']=round(max(0,self.clock()-self.active.pop('start')),3)
        self.active['abandoned']=bool(abandoned)
    def save(self,data):
        if not self.active or 'seconds' not in self.active: raise ValueError('Termine o desista antes de valorar.')
        if type(data.get('rating'))!=int or not 1<=data['rating']<=5: raise ValueError('La persona debe indicar facilidad de 1 a 5.')
        if any(type(data.get(k))!=bool for k in ('success','help','observer_validated')) or not data['observer_validated']: raise ValueError('El observador debe validar resultado, ayuda y errores.')
        errors=data.get('errors',{})
        if set(errors)!=set(ERROR_TYPES) or any(type(v)!=int or v<0 or v>1000 for v in errors.values()): raise ValueError('Conteos de errores inválidos.')
        comment=data.get('comment','')
        if not isinstance(comment,str) or len(comment)>500: raise ValueError('Comentario demasiado largo.')
        row={**self.active,**{k:data[k] for k in ('rating','help','observer_validated')},'success':data['success'] and not self.active['abandoned'],'errors':errors,'comment':comment}
        self.rows.append(row)
        try:self.persist()
        except Exception:
            self.rows.pop();raise
        self.active=None
    def csv(self):
        out=io.StringIO();w=csv.writer(out)
        w.writerow(['modo','persona','ronda','tarea','inicio_utc','segundos','completo','ayuda','sin_ayuda','desistio','nota',*ERROR_TYPES,'comentario'])
        for r in self.rows:
            # Prevent spreadsheet formula execution in user-supplied comments.
            c=r['comment'];c="'"+c if c[:1] in ('=','+','-','@','\t','\r') else c
            w.writerow([self.export()['mode'],r['participant'],r['round'],r['task'],r['started_at'],r['seconds'],r['success'],r['help'],r['success'] and not r['help'],r['abandoned'],r['rating'],*[r['errors'][e] for e in ERROR_TYPES],c])
        return out.getvalue()
