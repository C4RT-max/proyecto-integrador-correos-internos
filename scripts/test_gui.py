#!/usr/bin/env python3
"""Prueba de navegador real con procesos separados; solo laboratorio local."""
import os, pathlib, ssl, subprocess, sys, tempfile, time, urllib.request, shutil, json
from playwright.sync_api import sync_playwright, expect
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=pathlib.Path(os.environ.get('EVIDENCE_DIR', str(ROOT/'docs/evidencias/revision-interfaz-2026-12-11/navegador'))); OUT.mkdir(parents=True,exist_ok=True)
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
        with sync_playwright() as pw:
            chrome=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium') or shutil.which('chromium-browser')
            browser=pw.chromium.launch(executable_path=chrome,headless=True,args=['--no-sandbox'] if os.geteuid()==0 else [])
            page=browser.new_page(viewport={'width':1280,'height':850},device_scale_factor=1,accept_downloads=True)
            def snap(name):page.screenshot(path=str(OUT/(name+'.png')),full_page=True)
            def msg(text):expect(page.get_by_role('status')).to_contain_text(text)
            def err(text):expect(page.get_by_role('alert')).to_contain_text(text)
            def go(name):page.get_by_role('navigation').get_by_role('link',name=name,exact=True).click()
            def login(user,password=None):
                page.get_by_label('Usuario',exact=True).fill(user+'@interna');page.get_by_label('Contraseña',exact=True).fill(password or 'Demo-'+user+'-2026!');page.get_by_role('button',name='Iniciar sesión').click()
            def logout():page.get_by_role('button',name='Cerrar sesión').click();msg('Sesión cerrada')
            page.goto(base);expect(page.get_by_label('Contraseña',exact=True)).to_have_attribute('type','password');snap('01-login');page.get_by_label('Contraseña',exact=True).fill('Demo-martin-2026!');snap('20-password-oculta');page.get_by_label('Contraseña',exact=True).fill('');page.get_by_label('Contraseña',exact=True).blur();page.reload();record('GUI-01','Inicio de sesión, campo password y etiquetas visibles.')
            page.keyboard.press('Tab');expect(page.locator('.skip')).to_be_focused();page.keyboard.press('Tab');expect(page.get_by_label('Usuario',exact=True)).to_be_focused();snap('02-teclado');page.keyboard.type('martin@interna');page.keyboard.press('Tab');page.keyboard.type('incorrecta');page.keyboard.press('Tab');page.keyboard.press('Enter');err('incorrectos');snap('03-clave-incorrecta');record('GUI-02','Navegación y envío de formulario solo con teclado; error visible.')
            login('martin');msg('Sesión iniciada');go('Enviar mensaje');snap('04-enviar');page.get_by_label('Destinatarios').fill('noexiste@interna');page.get_by_label('Asunto').fill('Prueba');page.get_by_label('Mensaje',exact=True).fill('Contenido de laboratorio');page.get_by_role('button',name='Enviar mensaje',exact=True).click();err('Dato inválido');snap('05-dato-invalido');record('GUI-03','Destinatario inexistente rechazado por servidor; formulario se conserva.')
            page.get_by_label('Destinatarios').fill('kevin@interna');page.get_by_label('Asunto').fill('Prueba interfaz');page.get_by_label('Adjuntos').set_input_files({'name':'hola.txt','mimeType':'text/plain','buffer':b'hola desde GUI'});page.get_by_role('button',name='Enviar mensaje',exact=True).click();msg('Mensaje enviado');snap('06-exito');record('GUI-04','RF-SW-02.1 envío con adjunto a través de APIClient.')
            go('Enviados');expect(page.get_by_text('Prueba interfaz',exact=True)).to_be_visible();snap('07-enviados');record('GUI-05','RF-SW-02.3 consulta de enviados.')
            logout();snap('08-cierre');login('kevin');expect(page.get_by_text('No leído',exact=True)).to_be_visible();snap('09-bandeja');record('GUI-06','RF-SW-02.2 destinatario recibe mensaje no leído.')
            go('Leer mensaje');page.get_by_role('button',name='Leer mensaje: Prueba interfaz').click();expect(page.get_by_text('Contenido de laboratorio',exact=True)).to_be_visible();snap('10-leer');with_download=page.expect_download()
            with with_download as download:page.get_by_role('button',name='Descargar hola.txt').click()
            assert pathlib.Path(download.value.path()).read_bytes()==b'hola desde GUI';go('Bandeja de entrada');expect(page.get_by_text('Leído',exact=True)).to_be_visible();stop(sp);sp=server();page.reload();expect(page.get_by_text('Leído',exact=True)).to_be_visible();record('GUI-07','RF-SW-02.4 lectura y descarga íntegra; leído persiste al reiniciar Go.')
            go('Eliminar mensaje');snap('11-eliminar');page.get_by_role('button',name='Eliminar mensaje: Prueba interfaz').click();msg('Copia eliminada');expect(page.get_by_text('No hay mensajes disponibles.')).to_be_visible();snap('12-eliminado');logout();login('martin');go('Enviados');expect(page.get_by_text('Prueba interfaz',exact=True)).to_be_visible();record('GUI-08','RF-SW-02.5 borrado de copia propia; remitente conserva mensaje.')
            stop(sp);go('Bandeja de entrada');err('Servidor de correo sin respuesta');snap('13-servidor-caido');sp=server();page.reload();expect(page.get_by_role('heading',name='Bandeja de entrada')).to_be_visible();record('GUI-09','Servidor caído, aviso y recuperación sin cerrar interfaz.')
            stop(ap);go('Enviados');err('FastAPI no disponible');snap('14-fastapi-caido');ap=auth();page.reload();err('Sesión vencida o revocada');snap('15-sesion-revocada');record('GUI-10','FastAPI caído y sesión revocada tras reinicio; regreso al login.')
            stop(ap);login('martin');err('FastAPI no disponible');snap('16-fastapi-login');ap=auth();login('martin');msg('Sesión iniciada');logout();record('GUI-11','FastAPI caído al iniciar sesión; login recuperado y cierre correcto.')
            page.goto(base+'/inbox');err('Inicie sesión');record('GUI-12','Operación protegida sin sesión no muestra datos.')
            # Keyboard-only traversal: focus targets are reached by real Tab/Shift+Tab,
            # never by locator.focus(). File chooser payload is supplied via Playwright.
            def tab_to(locator, reverse=False):
                for _ in range(80):
                    if locator.evaluate('(e)=>document.activeElement===e'):return
                    page.keyboard.press('Shift+Tab' if reverse else 'Tab')
                raise AssertionError('No se pudo alcanzar un control por teclado')
            def activate(locator,key='Enter'):
                tab_to(locator);page.keyboard.press(key)
            def type_field(label,value):
                target=page.get_by_label(label,exact=True);tab_to(target);page.keyboard.type(value)
            def keynav(name):activate(page.get_by_role('navigation').get_by_role('link',name=name,exact=True))
            page.goto(base+'/login');type_field('Usuario','martin@interna');type_field('Contraseña','Demo-martin-2026!');activate(page.get_by_role('button',name='Iniciar sesión'))
            keynav('Enviar mensaje');type_field('Destinatarios (separados por comas)','kevin@interna');type_field('Asunto','Teclado');type_field('Mensaje','Recorrido completo con teclado')
            tab_to(page.get_by_label('Adjuntos',exact=False))
            with page.expect_file_chooser() as chooser:page.keyboard.press('Space')
            chooser.value.set_files({'name':'teclado.txt','mimeType':'text/plain','buffer':b'prueba teclado'})
            tab_to(page.get_by_label('Mensaje',exact=True),reverse=True);snap('17-foco-teclado')
            activate(page.get_by_role('button',name='Enviar mensaje',exact=True));msg('Mensaje enviado');keynav('Enviados');expect(page.get_by_text('Teclado',exact=True)).to_be_visible()
            activate(page.get_by_role('button',name='Cerrar sesión'));type_field('Usuario','kevin@interna');type_field('Contraseña','Demo-kevin-2026!');activate(page.get_by_role('button',name='Iniciar sesión'))
            keynav('Bandeja de entrada');keynav('Leer mensaje');activate(page.get_by_role('button',name='Leer mensaje: Teclado'));expect(page.get_by_text('Recorrido completo con teclado',exact=True)).to_be_visible()
            with page.expect_download() as kd:activate(page.get_by_role('button',name='Descargar teclado.txt'),'Space')
            assert pathlib.Path(kd.value.path()).read_bytes()==b'prueba teclado'
            keynav('Eliminar mensaje');activate(page.get_by_role('button',name='Eliminar mensaje: Teclado'),'Space');msg('Copia eliminada');activate(page.get_by_role('button',name='Cerrar sesión'),'Space')
            record('GUI-13','Todas las operaciones y descarga con Tab/Shift+Tab, Enter/Space; selector de archivo abierto con Space, archivo de prueba suministrado por automatización. No es evaluación humana.')
            login('martin');go('Enviados')
            # Zoom 200% via CSS zoom changes layout, unlike device_scale_factor.
            page.evaluate("document.documentElement.style.zoom='2'")
            expect(page.get_by_role('button',name='Cerrar sesión')).to_be_visible()
            region=page.get_by_role('region',name='Lista de mensajes, desplazable con teclado');tab_to(region)
            assert region.evaluate("e=>getComputedStyle(e).outlineStyle")!='none'
            page.keyboard.press('ArrowRight');snap('18-zoom-200');go('Enviar mensaje');page.evaluate("document.documentElement.style.zoom='2'");expect(page.get_by_label('Mensaje',exact=True)).to_be_visible();snap('19-formulario-200')
            record('GUI-14','Zoom de contenido 200%: tabla desplazable con foco, navegación y formulario accesibles. Inspección automatizada; zoom nativo del navegador no medido.')
            page.evaluate("document.documentElement.style.zoom='1'")
            # Measure the actual rendered color pairs rather than assume CSS declarations.
            def contrast(fg,bg):
                def lum(c):
                    import re
                    rgb=[int(x)/255 for x in re.findall(r'\d+',c)[:3]]
                    rgb=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in rgb]
                    return sum(a*b for a,b in zip(rgb,[.2126,.7152,.0722]))
                a,b=sorted([lum(fg),lum(bg)]);return round((b+.05)/(a+.05),2)
            pairs=[]
            for selector in ('main','.form button','button.secondary','nav a[aria-current]','input:not([type=hidden])','textarea','footer'):
                colors=page.locator(selector).first.evaluate("e=>[getComputedStyle(e).color,getComputedStyle(e).backgroundColor]")
                if colors[1]=='rgba(0, 0, 0, 0)':colors[1]='rgb(244,246,248)' if selector=='footer' else 'rgb(255,255,255)'
                ratio=contrast(*colors);assert ratio>=4.5,(selector,ratio);pairs.append({'selector':selector,'ratio':ratio,'colors':colors})
            (OUT/'contraste.json').write_text(json.dumps(pairs,indent=2))
            record('GUI-15','Contraste de siete pares de colores renderizados ≥4,5:1; etiquetas y nombres accesibles usados por las pruebas.')
            logout()
            browser.close()
    finally:
        for proc in reversed(procs):stop(proc)
        (OUT/'resultados.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
        for name in ('gui','server','auth'):
            src=d/(name+'.log')
            if src.exists():shutil.copyfile(src,OUT/(name+'.txt'))
print(f'{len(records)} comprobaciones GUI aprobadas. Laboratorio local; no acredita dos equipos ni usuarios humanos.')
