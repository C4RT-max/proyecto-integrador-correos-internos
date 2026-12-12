#!/usr/bin/env python3
"""Ejecuta pruebas reales en un solo equipo, con procesos separados y TLS verificado."""
import base64, json, os, pathlib, ssl, subprocess, sys, tempfile, time, urllib.request, urllib.error, signal
ROOT=pathlib.Path(__file__).resolve().parents[1]
from tls_relay import TLSRelay
def stop_requested(*_):
    raise KeyboardInterrupt
signal.signal(signal.SIGTERM,stop_requested)
results={}
EVIDENCE=pathlib.Path(os.environ.get('EVIDENCE_DIR', str(ROOT/'docs/evidencias/revision-interfaz-2026-12-11/integracion')))
EVIDENCE.mkdir(parents=True, exist_ok=True)
def record(code,ok,detail):
    results[code]={'pass':bool(ok),'detail':detail};print(f'{code} | {"Sí" if ok else "No"} | {detail}',flush=True)
    # El panel de captura recibe el resultado de esta ejecución y confirma la imagen.
    endpoint=os.environ.get('CP_CAPTURE_URL')
    if endpoint:
        if endpoint!='http://127.0.0.1:38082/case':raise ValueError('El panel de captura debe ser local')
        req=urllib.request.Request(endpoint,data=json.dumps({'code':code,'pass':bool(ok),'detail':detail}).encode(),headers={'Content-Type':'application/json','X-Run-Key':os.environ['CP_CAPTURE_KEY']})
        with urllib.request.urlopen(req,timeout=45) as response:
            if response.status!=200:raise RuntimeError('El panel no confirmó la captura')

with tempfile.TemporaryDirectory() as td:
    d=pathlib.Path(td); cert=d/'cert.pem'; key=d/'key.pem'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-sha256','-nodes','-days','1','-subj','/CN=lab','-addext','subjectAltName=IP:127.0.0.1','-keyout',str(key),'-out',str(cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    auth='https://127.0.0.1:19443'; mail='https://127.0.0.1:18443'
    env=os.environ.copy();env.update(MAIL_LISTEN='127.0.0.1:18443',MAIL_URL=mail,AUTH_URL=auth,MAIL_DATA=str(d/'mail.json'),TLS_CERT=str(cert),TLS_KEY=str(key),TLS_CA=str(cert))
    for u in ('martin','kevin','felipe','admin'):env['DEMO_PASSWORD_'+u.upper()]='Demo-'+u+'-2026!'
    for name in ('mail-server','mail-client'):subprocess.run(['go','build','-o',str(d/name),'./cmd/'+name],cwd=ROOT/'app-go',check=True)
    ctx=ssl.create_default_context(cafile=str(cert))
    def request(base,path,method='GET',token='',data=None,context=ctx):
        headers={'Content-Type':'application/json'}
        if token:headers['Authorization']='Bearer '+token
        r=urllib.request.Request(base+path,method=method,headers=headers,data=json.dumps(data).encode() if data is not None else None)
        try:
            with urllib.request.urlopen(r,context=context,timeout=8) as resp:return resp.status,json.load(resp)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
    def login(u,pw=None):return request(auth,'/auth/login','POST',data={'user_id':u+'@interna','password':pw or 'Demo-'+u+'-2026!'})
    def msg(token,to='kevin@interna',subject='Prueba',attachments=None):return request(mail,'/messages','POST',token,{'recipients':[to],'subject':subject,'body':'Mensaje de prueba','attachments':attachments or []})
    def ready(base):
        for _ in range(60):
            try:
                if request(base,'/health')[0]==200:return
            except Exception:time.sleep(.1)
        raise RuntimeError('No inició '+base)
    with open(d/'auth.log','w+') as al,open(d/'server.log','w+') as sl:
        ap=subprocess.Popen([sys.executable,'-m','uvicorn','main:app','--app-dir',str(ROOT/'auth-demo'),'--host','127.0.0.1','--port','19443','--ssl-certfile',str(cert),'--ssl-keyfile',str(key),'--no-access-log'],env=env,stdout=al,stderr=al)
        sp=None
        try:
            ready(auth);sp=subprocess.Popen([str(d/'mail-server')],env=env,stdout=sl,stderr=sl);ready(mail)
            a,t=login('martin');A=t.get('token','');record('CP-01',a==200 and bool(A),f'HTTP {a}; token presente sin imprimirlo')
            b,t=login('kevin');B=t['token'];C=login('felipe')[1]['token'];D=login('admin')[1]['token']
            q=login('martin','incorrecta');record('CP-02',q[0]==401 and 'token' not in q[1],f'HTTP {q[0]}; sin token')
            q=request(mail,'/inbox');record('CP-03',q[0]==401 and 'error' in q[1],f'HTTP {q[0]}; sin mensajes')
            E=login('martin')[1]['token'];request(auth,'/auth/logout','POST',E);q=request(mail,'/inbox',token=E);record('CP-04',q[0]==401,f'HTTP {q[0]} con token revocado; vencimiento temporal se evalúa en CP-20')
            q=msg(A,attachments=[{'name':'hola.txt','media_type':'text/plain','data':base64.b64encode(b'hola').decode()}]);mid=q[1]['id'];pa=request(mail,'/messages/'+mid,token=A);pb=request(mail,'/messages/'+mid,token=B);ins=request(mail,'/inbox',token=B);outs=request(mail,'/sent',token=A);record('CP-05',q[0]==201 and pa[0]==pb[0]==200 and any(x['id']==mid for x in ins[1]) and any(x['id']==mid for x in outs[1]),f'Envío {q[0]}; lectura {pa[0]}/{pb[0]}; bandeja y enviados contienen ID')
            # Estado de lectura por destinatario y reinicio real del proceso Go.
            fresh=request(mail,'/messages','POST',A,{'recipients':['kevin@interna','felipe@interna'],'subject':'Lectura','body':'Estado por copia'})
            rid=fresh[1]['id']
            def state(token):
                status, rows=request(mail,'/inbox',token=token)
                assert status==200
                return next(x['read'] for x in rows if x['id']==rid)
            before=state(B)==False and state(C)==False
            read=request(mail,'/messages/'+rid,token=B)
            sp.terminate();sp.wait(timeout=10)
            sp=subprocess.Popen([str(d/'mail-server')],env=env,stdout=sl,stderr=sl);ready(mail)
            after=state(B)==True and state(C)==False
            record('CP-26',fresh[0]==201 and before and read[0]==200 and read[1]['read'] and after,'Dos destinatarios inicialmente no leídos; solo B lee; tras reiniciar Go B leído y C no leído')
            # Cinco recorridos de las cinco operaciones principales; tiempos de API HTTPS.
            timing={x:[] for x in ('enviar','bandeja','enviados','leer','eliminar')}
            def timed(name,fn,expected):
                st=time.perf_counter();res=fn();timing[name].append((time.perf_counter()-st)*1000);assert res[0]==expected,(name,res);return res
            for _ in range(5):
                tid=timed('enviar',lambda:msg(A),201)[1]['id']
                timed('bandeja',lambda:request(mail,'/inbox',token=B),200)
                timed('enviados',lambda:request(mail,'/sent',token=A),200)
                timed('leer',lambda:request(mail,'/messages/'+tid,token=B),200)
                timed('eliminar',lambda:request(mail,'/messages/'+tid,'DELETE',B),200)
            detail='; '.join(f'{k}: max {max(v):.2f} ms, media {sum(v)/len(v):.2f} ms' for k,v in timing.items())
            record('CP-27',all(max(v)<=2000 for v in timing.values()),'5 muestras por operación, umbral 2000 ms; '+detail)
            q=request(mail,'/messages/'+mid,token=C);record('CP-06',q[0]==403 and 'body' not in q[1],f'HTTP {q[0]}; sin cuerpo')
            q=request(mail,'/messages/'+mid+'/attachments/0',token=C);ok=request(mail,'/messages/'+mid+'/attachments/0',token=B);record('CP-08',q[0]==403 and ok[0]==200 and base64.b64decode(ok[1]['data'])==b'hola',f'Ajeno {q[0]}; destinatario {ok[0]}, contenido íntegro')
            q=request(mail,'/messages/'+mid,'DELETE',B);a=request(mail,'/messages/'+mid,token=A);b=request(mail,'/messages/'+mid,token=B);record('CP-07',q[0]==200 and a[0]==200 and b[0]==404,f'Borrado {q[0]}; remitente {a[0]}; destinatario {b[0]}')
            sl.flush();al.flush();raw=(d/'mail.json').read_text()+ (d/'server.log').read_text()+(d/'auth.log').read_text();count=raw.count('Demo-martin-2026!');record('CP-09',count==0,f'{count} ocurrencias de clave ficticia en datos/logs del ensayo; respuestas sin clave')
            rejected=False
            try:request(auth,'/health',context=ssl.create_default_context())
            except urllib.error.URLError as e:rejected=isinstance(e.reason,ssl.SSLCertVerificationError)
            a=request(mail,'/admin/users','POST',C,{});b=request(mail,'/messages/'+mid,token=D)
            new_user={'user_id':'nuevo@interna','password':'Demo-nuevo-2026!'}
            forbidden=request(auth,'/auth/admin/users','POST',C,new_user)
            created=request(auth,'/auth/admin/users','POST',D,new_user)
            duplicate=request(auth,'/auth/admin/users','POST',D,new_user)
            logged=request(auth,'/auth/login','POST',data=new_user)
            new_token=logged[1].get('token','')
            inbox=request(mail,'/inbox',token=new_token)
            disabled=request(auth,'/auth/admin/users/nuevo@interna','DELETE',D)
            revoked=request(mail,'/inbox',token=new_token)
            relog=request(auth,'/auth/login','POST',data=new_user)
            record('CP-11',a[0]==b[0]==forbidden[0]==403 and created[0]==201 and duplicate[0]==409 and logged[0]==inbox[0]==disabled[0]==200 and revoked[0]==relog[0]==401,f'Común/admin ajeno {a[0]}/{b[0]}; alta prohibida {forbidden[0]}; alta {created[0]}; duplicado {duplicate[0]}; login/bandeja/baja {logged[0]}/{inbox[0]}/{disabled[0]}; revocación/relogin {revoked[0]}/{relog[0]} (FastAPI demo)')
            denied=request(mail,'/admin/backup','POST',C); backup=request(mail,'/admin/backup','POST',D); age=time.time()-(d/'mail.json.bak').stat().st_mtime
            tempmsg=msg(C,to='kevin@interna',subject='Solo restauración');tmpid=tempmsg[1]['id'];start=time.perf_counter();rest=request(mail,'/admin/restore','POST',D);elapsed=time.perf_counter()-start;absent=request(mail,'/messages/'+tmpid,token=C);preserved=request(mail,'/messages/'+mid,token=A)
            record('CP-12',denied[0]==403 and backup[0]==rest[0]==200 and absent[0]==404 and preserved[0]==200 and age<=86400 and elapsed<=7200,f'Común {denied[0]}; respaldo {backup[0]}; restauración {rest[0]}; dato posterior {absent[0]}; previo {preserved[0]}; edad {age:.4f} s; restauración {elapsed:.4f} s')
            codes=[login('felipe','mal')[0] for _ in range(5)];q=login('felipe');record('CP-13',codes==[401]*5 and q[0]==429,f'5 fallos {codes}; clave correcta posterior {q[0]}; duración 900 s configurada, sin esperar 15 min')
            q=login('kevin');record('CP-14',q[0]==200,f'Otra cuenta HTTP {q[0]}')
            att=lambda n:[{'name':'archivo.bin','media_type':'application/octet-stream','data':base64.b64encode(b'x'*n).decode()}]
            q=msg(A,attachments=att(10000000));record('CP-15',q[0]==201,f'10.000.000 bytes; HTTP {q[0]}')
            before=(d/'mail.json').read_bytes();q=msg(A,attachments=att(10000001));record('CP-16',q[0]==400 and before==(d/'mail.json').read_bytes(),f'10.000.001 bytes; HTTP {q[0]}; archivo sin cambios')
            codes=[msg(B,to='martin@interna')[0] for _ in range(21)];record('CP-17',codes[:20]==[201]*20 and codes[20]==429 and request(mail,'/inbox',token=A)[0]==200,f'{codes.count(201)}/21 aceptados; último {codes[-1]}; otra cuenta disponible')
            codes=[request(mail,'/inbox')[0] for _ in range(20)];record('CP-18',codes==[401]*20,f'{codes.count(401)}/20 denegadas')
            # Medición adicional solicitada por el docente: consulta de bandeja.
            ts=[]
            for _ in range(30):
                st=time.perf_counter();q=request(mail,'/inbox',token=A);ts.append((time.perf_counter()-st)*1000);assert q[0]==200
            record('CP-25',max(ts)<=2000,f'30 consultas locales; máximo {max(ts):.2f} ms; promedio {sum(ts)/len(ts):.2f} ms; umbral 2000 ms')
            # Validación de vencimiento con reloj simulado sobre el servicio real.
            script="import main,time; from fastapi import HTTPException; t=time.monotonic(); main.sessions['idle']=('martin@interna',t-1801,t-1801); main.sessions['absolute']=('martin@interna',t-28801,t); n=0\nfor k in ('idle','absolute'):\n try: main.validate('Bearer '+k)\n except HTTPException as e: n+=int(e.status_code==401)\nprint(n)"
            out=subprocess.check_output([sys.executable,'-c',script],cwd=ROOT/'auth-demo',env=env,text=True).strip();record('CP-20',out=='2',f'{out}/2 vencimientos con marcas temporales simuladas; 1800 s inactividad y 28800 s duración')
            record('CP-21',results['CP-12']['pass'],f'Antigüedad {age:.4f} s ≤ 86400 s; restauración {elapsed:.4f} s ≤ 7200 s; renovación simulada en TestBackupSchedule')
            # Cliente Go real, entrada automatizada por teclado (stdin); no imprime credenciales.
            ar=TLSRelay(19444,19443);mr=TLSRelay(18444,18443)
            cli_env=env.copy();cli_env.update(AUTH_URL='https://127.0.0.1:19444',MAIL_URL='https://127.0.0.1:18444')
            cli=subprocess.run([str(d/'mail-client')],cwd=d,input='martin@interna\nDemo-martin-2026!\n9\n1\n2\n3\n'+mid+'\n6\n'+mid+'\nx\n6\n'+mid+'\n0\n4\nkevin@interna\nPrueba consola\nMensaje desde CLI\n\n5\n'+mid+'\n7\n0\n',text=True,capture_output=True,env=cli_env,timeout=30)
            (EVIDENCE/'cliente-local.txt').write_text(cli.stdout+cli.stderr)
            tls_bytes=ar.close()+mr.close()
            (EVIDENCE/'trafico-tls.bin').write_bytes(tls_bytes)
            assert (d/'hola.txt').read_bytes()==b'hola'
            forbidden=[b'Demo-martin-2026!',b'Authorization: Bearer ',b'Mensaje desde CLI']
            record('CP-10',rejected and len(tls_bytes)>1000 and not any(x in tls_bytes for x in forbidden),f'CA no confiable rechazada; cliente Go a FastAPI y Go por TLS; {len(tls_bytes)} bytes reales de flujo TCP cifrado inspeccionados sin clave, token HTTP ni cuerpo en claro. trafico-tls.bin no es pcap; ensayo local')
            record('CP-22',cli.returncode==0 and all(x in cli.stdout for x in ['Sesión iniciada','opción inválida','Bandeja','Enviados','Enviado:','Copia eliminada','Sesión cerrada','Descargado: hola.txt','número inválido']),f'Cliente Go: salida {cli.returncode}; menú textual, entrada inválida y flujo automatizado; accesibilidad humana no evaluada')
            record('CP-23',results['CP-13']['pass'] and results['CP-17']['pass'] and results['CP-14']['pass'],'5 fallos/900 s configurados; 20 envíos/60 s y aislamiento observados')
            before=(d/'mail.json').read_bytes();x=msg(A,to='desconocido@interna');y=msg(A,subject='');record('CP-24',x[0]==y[0]==400 and before==(d/'mail.json').read_bytes(),f'Destinatario inexistente {x[0]}, asunto vacío {y[0]}; datos sin cambios')
            ap.terminate();ap.wait(timeout=10);q=request(mail,'/inbox',token=A);record('CP-19',q[0]==503 and 'error' in q[1],f'FastAPI detenido; HTTP {q[0]}; sin datos')
            (EVIDENCE/'integracion.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
        finally:
            for proc in (sp,ap):
                if proc and proc.poll() is None:proc.terminate();proc.wait(timeout=10)
            sl.flush();al.flush();(EVIDENCE/'servidor-local.txt').write_text((d/'server.log').read_text());(EVIDENCE/'fastapi-local.txt').write_text((d/'auth.log').read_text())

expected = {f'CP-{i:02d}' for i in range(1, 28)}
if set(results) != expected or not all(r['pass'] for r in results.values()):
    sys.exit('Falló una o más comprobaciones de integración')
print(f'{len(results)}/{len(expected)} comprobaciones aprobadas')
