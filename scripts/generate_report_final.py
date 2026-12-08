from pathlib import Path
import json, html
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, NextPageTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PILImage
ROOT=Path(__file__).resolve().parents[1]; D=ROOT/'docs'; E=D/'evidencias'/'validacion-macos-final'; R=json.loads((E/'integracion.json').read_text())
# Formato académico basado en la Fase 3: portada UIDE y cuerpo A4.
# Fuentes estándar PDF, sin dependencias de fuentes del equipo.
W,H=A4
navy=colors.black; wine=colors.black; grey=colors.black; pale=colors.HexColor('#f4f6f7')
styles={}
for name,size,lead,font in [('h1',16,20,'Times-Bold'),('h2',13,16,'Times-Bold'),('body',11,14,'Times-Roman'),('small',9.5,12,'Times-Roman'),('cell',9.2,11.5,'Times-Roman'),('th',9.3,11.5,'Times-Bold'),('cover',17,22,'Times-Bold')]:
 styles[name]=ParagraphStyle(name,fontName=font,fontSize=size,leading=lead,textColor=colors.black,spaceAfter=9,allowWidows=0,allowOrphans=0)
for name,size,lead,font in [('coverline',13,17,'Times-Bold'),('covername',12,16,'Times-Roman'),('coverlink',10,13,'Times-Roman')]:
 styles[name]=ParagraphStyle(name,fontName=font,fontSize=size,leading=lead,alignment=TA_CENTER,textColor=colors.black,spaceAfter=6)
S=[]; wide=False
def p(t,style='body'):
 return Paragraph(t.replace('→','->').replace('≤','&lt;=').replace('≥','&gt;='),styles[style])
def add(t,style='body'):S.append(p(t,style))
def page(title,kicker=None):
 global wide
 wide=title.startswith(('3. Arquitectura','4. Clases','5. Secuencia','7. Resultados'))
 if S:S.extend([NextPageTemplate('horizontal' if wide else 'vertical'),PageBreak()])
 add(title,'h1')
 if kicker:add(kicker,'small')
def table(headers,rows,widths):
 total=735 if wide else 487
 widths=[w*total/sum(widths) for w in widths]
 data=[[p(html.escape(str(x)),'th') for x in headers]]+[[p(html.escape(str(x)),'cell') for x in row] for row in rows]
 t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#edf1f3')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('GRID',(0,0),(-1,-1),0.5,colors.HexColor('#84939c'))]));S.append(t);S.append(Spacer(1,10))
def fig(path,maxw=730,maxh=365):
 with PILImage.open(path) as i:w,h=i.size
 scale=min(maxw/w,maxh/h,(730 if wide else 485)/w);S.append(Image(str(path),width=w*scale,height=h*scale,hAlign='CENTER'))
# Portada de la misma línea visual, con el logo extraído de la Fase 3.
S.append(Spacer(1,30));fig(D/'logo-uide.jpg',420,214);S.append(Spacer(1,20));add('UNIVERSIDAD INTERNACIONAL DEL ECUADOR','coverline');S.append(Spacer(1,12));add('PROYECTO INTEGRADOR - FASE 4','coverline');add('Sistema de gestión de correos internos entre dos sedes','coverline');S.append(Spacer(1,23));add('Asignatura: PROGRAMACIÓN ORIENTADA A OBJETOS','coverline');add('3-B  |  Grupo 9','coverline');S.append(Spacer(1,14));add('Integrantes:','coverline');add('Kevin Almache','covername');add('José Martín Fuel','covername');add('Felipe Montenegro','covername');S.append(Spacer(1,13));add('FECHA:','coverline');add('07/12/2026','covername');S.append(Spacer(1,10));add('Repositorio de entrega: <link href="https://github.com/C4RT-max/proyecto-integrador-correos-internos/tree/fase4-poo">github.com/C4RT-max/proyecto-integrador-correos-internos/tree/fase4-poo</link>','coverlink')
page('1. Respuesta a observaciones','Revisión de fases anteriores')
add('Implementación y pruebas locales: 27 comprobaciones automatizadas. Rama de entrega: fase4-poo.','small')
add('Se incorpora la retroalimentación textual de Fase 3 suministrada por el grupo y la observación previa resumida en el PDF de Fase 3, p. 11. El grupo informa que no tiene comentarios directos de Canvas de Fases 1 y 2. La Fase 2 (p. 9) sí registra dos observaciones previas; se incorporan como antecedentes.','body')
table(['Fase / criterio','Observación','Respuesta y evidencia en archivos'],[
('1 y 2 · antecedente','Precisar protección de credenciales, controles de acceso, comunicaciones y viabilidad técnica (resumen p. 11 Fase 3).','Atendida en la implementación: authclient/auth.go, mail/service.go, handler/handler.go, config/config.go; CP-03, 06, 09, 10 y 19. Antecedente documental, no comentario directo de Canvas.'),
('1 · Fase 2, p. 9','Documentos en Markdown y enlace del repositorio poco visible.','Fase 2 documenta conversión a PDF y enlace visible en Canvas. Se mantienen los PDF históricos y se incluye enlace en portada y README.'),
('3 · Arquitectura 0,30/0,40','El diagrama p. 12 no ubica el almacenamiento.','Corregido: arquitectura.png y arquitectura.drawio; volumen privado dentro del entorno de servidores, unido solo a Go. Store persiste mail.json y respaldo.'),
('3 · Clases 0,45/0,60','Solo seis tipos; App del cliente compone a Handler del servidor.','Corregido: clases-cliente, clases-servidor y clases-contratos (.png/.drawio); App compone ConsoleUI y referencia APIClient; comunicación con Handler por HTTPS, no composición.'),
('3 · Secuencia 0,30/0,40','FastAPI queda fuera de la hoja; sin alt ni flechas.','Corregido: secuencia-login y secuencia-consulta (.png/.drawio); alternativas de éxito y error, todos los participantes dentro de la hoja.'),
('3 · Pruebas 0,30/0,40','Uso de RF-SEC en vez de RF-SW y no prueba de 2 s de RNF-01.','CP-25 mide 30 consultas y CP-27 cinco muestras de cada operación; umbral 2 s. Requisitos cotejados con Fase 2, pp. 3-4 y 9.'),
('3 · Prototipo/entrega 0,15/0,20','Faltan Bandeja, Enviados, Leer, Eliminar; portada de otra tarea; PDF ausente y repo sin cambios desde 4/11.','Implementadas operaciones en cliente, servicio y handlers; portada nueva; se añade PDF original de Fase 3 para subsanar ausencia al incorporar el ZIP. Versión publicada en fase4-poo; contribuciones individuales sujetas al historial del grupo.')],[145,260,345])
page('2. Cambios introducidos al programar','Decisiones técnicas')
add('El avance inicial (25/09/2026, p. 3) describía un chat empresarial. La Fase 2 (31/10/2026, pp. 2-4) definió correos internos y cinco operaciones; se adopta esa versión del alcance, sin SMTP ni correo externo.','small')
table(['Cambio frente a Fase 3','Justificación','Ubicación'],[
('Login directo cliente → FastAPI, no POST /login intermediado por Go servidor.','Evita que la contraseña llegue al servidor de correo; cumple exigencia de que solo viaje a FastAPI. HTTPS validado, token en memoria.','internal/client/client.go; internal/authclient/auth.go'),
('App separado de Handler; clases e interfaces del diseño ampliadas.','Se preserva composición local; cliente y servidor se comunican por HTTP sobre TLS.','internal/ui, client, handler, transport'),
('MailService recibe Principal validado y Directory; Handler valida la sesión una vez por solicitud.','Evita duplicar validación y obliga a comprobar identidad antes de entrar al dominio.','internal/handler/handler.go; internal/mail/service.go'),
('Persistencia privada JSON con escritura atómica y ocultación por usuario.','Materializa el almacenamiento privado de Fase 3 sin dependencia adicional. El archivo se mantiene en volumen del servidor.','internal/repository/store.go'),
('Estado de lectura por destinatario (Read y MarkRead).','La matriz de Fase 2, p. 9, exige marcar como leído. CP-26 verifica independencia y persistencia tras reinicio real.','internal/domain/domain.go; repository/store.go; mail/service.go; ui/ui.go'),
('Adjuntos como bytes en el almacén privado; DTO sin datos al leer mensaje.','Simplifica prueba local; la descarga autorizada se realiza por ruta específica. Límite total 10 MB.','internal/domain/domain.go; MailService.Download'),
('Rutas admin de respaldo/restauración, control de rol y renovación periódica.','Responde al plan de recuperación de Fase 3, sin entregar buzones ajenos al administrador.','Store.Backup, Restore, BackupIfDue; Handler.ServeHTTP'),
('FastAPI auxiliar de demostración; contrato /auth/login, /auth/validate, /auth/exists, /auth/logout.','Permite reproducir la integración con TLS. Debe contrastarse con API oficial antes del despliegue.','auth-demo/main.py; README.md')],[250,305,195])
add('Limitaciones de diseño: el servicio de demostración mantiene cuentas y sesiones en memoria, y permite altas y bajas lógicas en memoria, restringidas al administrador. La cuota de envío de Go también se mantiene en memoria por proceso. No se afirma cumplimiento productivo ni integración con el servicio oficial.','small')
page('3. Arquitectura actualizada','Diagrama corregido · ubicación de almacenamiento')
fig(D/'arquitectura.png',730,320);S.append(Spacer(1,10));add('La persistencia se ubica en el servidor de la organización. El cliente no accede directamente al volumen. FastAPI conserva sus credenciales y sesiones de demostración de forma independiente; el servidor Go solicita la validación de cada token.','body');add('Editable: docs/arquitectura.drawio. El certificado de laboratorio se genera para la IP real del servidor y solo se distribuye su parte pública.','small')
for name,title,caption in [
 ('clases-cliente','4. Clases: cliente','App contiene ConsoleUI y referencia APIClient. No existe composición con Handler.'),
 ('clases-servidor','4. Clases: servidor y persistencia','Flecha continua: relación de uso. Flecha discontinua rotulada: implementación de interfaz en Go, sin herencia.'),
 ('clases-contratos','4. Clases: contratos y dominio','Flechas discontinuas: implementación de interfaces; continuas entre tipos de dominio: relación por campos. Miembros resumidos; firmas completas en el código.')]:
 page(title,'Diagrama simplificado por responsabilidad')
 fig(D/(name+'.png'),730,370);add(caption,'small');add('Editable: docs/'+name+'.drawio.','small')
for name,title in [('secuencia-login','5. Secuencia: inicio de sesión'),('secuencia-consulta','5. Secuencia: consulta autorizada')]:
 page(title,'Alternativas explícitas de éxito y error')
 fig(D/(name+'.png'),730,370);add('Editable: docs/'+name+'.drawio. HTTPS en las comunicaciones de red; el almacenamiento solo se consulta después de validar la sesión.','small')
page('6. Ejecución y evidencias','Entorno de prueba')
add('Validación ejecutada el 7 de diciembre de 2026: compilación, análisis estático, pruebas unitarias e integración completa. Las 27 comprobaciones automatizadas y 16 pruebas Go finalizaron correctamente; también go build, go vet y go test -race. Se añadieron cuatro pruebas Python de reloj controlado y se ejecutaron los scripts del README desde un clon limpio.','small')
add('Se ejecutaron servidor Go, cliente Go y FastAPI como procesos distintos en un mismo entorno de laboratorio. Se compiló con Go 1.27.0, se verificó TLS con un certificado de laboratorio y se usó un volumen temporal aislado. Los registros de esta ejecución se conservan en docs/evidencias/validacion-macos-final/.','body')
table(['Componente','Evidencia real disponible','Estado de exigencia de dos equipos'],[['Servidor Go','servidor-local.txt: arranque HTTPS en 127.0.0.1:18443','Pendiente: captura con IP LAN del equipo servidor.'],['Cliente Go','cliente-local.txt: sesión, menú, bandeja, enviados, lectura, envío, borrado y cierre','Pendiente: captura en un segundo equipo, con IP propia visible.'],['FastAPI','fastapi-local.txt: arranque del servicio HTTPS','Servicio auxiliar de laboratorio, no servicio oficial confirmado.']],[145,355,250]);add('Para completar el criterio: clonar el fork en el segundo equipo, generar certificado para la IP del servidor y ejecutar los comandos del README. Las capturas deben ser reales y mostrar ambas IP sin secretos.','body');
for n in ('servidor-equipo.png','cliente-equipo.png'):
 if (E/n).exists():fig(E/n,730,170)
add('Alcance de la evidencia: registros de ejecución local; este ensayo no incluye una conexión entre dos equipos físicos. La herramienta de captura no permitió acceder a Terminal; no se sustituyen capturas por imágenes de registros. El archivo trafico-tls.bin contiene bytes reales cifrados del flujo TCP del cliente Go, no un pcap ni una captura de pantalla.','small')
# Results table, retain all CP numbers and distinguish partial coverage.
refs={1:'RF-SW-03 (sesión)',2:'RF-SW-03 (sesión)',3:'RF-SW-03',4:'RF-SW-03',5:'RF-SW-02',6:'RF-SW-02 / 03',7:'RF-SW-02',8:'RF-SW-02 / 03',9:'RF-SW-03',10:'Comunicaciones / cotejar RF-SW',11:'Autorización / cotejar RF-SW',12:'Respaldo / cotejar RF-SW',13:'RF-SW-03',14:'RF-SW-03',15:'RF-SW-02',16:'RF-SW-02',17:'RF-SW-02',18:'RNF-01 anterior* / RF-SW-03',19:'RNF-02*',20:'RNF-03*',21:'RNF-04*',22:'RNF-05*',23:'RNF-06*',24:'RNF-07*',25:'RNF-01 (2 s)'}
methods={1:'authclient/auth.go · Login',2:'authclient/auth.go · Login',3:'handler/handler.go · ServeHTTP',4:'client/client.go · do; authclient/auth.go · Validate',5:'mail/service.go · Send, List, Read',6:'mail/service.go · CanRead',7:'mail/service.go · Delete; repository/store.go · HideCopy',8:'mail/service.go · Download',9:'authclient/auth.go · Login; client/client.go · Login',10:'config/config.go · HTTPClient; transport/server.go · NewServer',11:'handler/handler.go · ServeHTTP; mail/service.go · CanRead; auth-demo/main.py (alta/baja)' ,12:'repository/store.go · Backup, Restore',13:'authclient/auth.go · Login; auth-demo/main.py · login',14:'authclient/auth.go · Login',15:'mail/service.go · Send',16:'mail/service.go · Send; repository/store.go · Save',17:'mail/service.go · Send',18:'handler/handler.go · ServeHTTP',19:'authclient/auth.go · Validate; handler/handler.go · ServeHTTP',20:'authclient/auth.go · Validate; auth-demo/main.py · validate',21:'repository/store.go · BackupIfDue, Restore',22:'ui/ui.go · Run, operation',23:'mail/service.go · Send; authclient/auth.go · Login',24:'mail/service.go · Send; repository/store.go · Save',25:'handler/handler.go · ServeHTTP; mail/service.go · List'}
refs.update({5:'RF-SW-01 / 02.1–02.4',7:'RF-SW-02.5',8:'RNF-03 (adicional)',9:'RNF-03 / RF-INT-01',10:'RNF-03 (TLS)',11:'RNF-03 / RNF-06',12:'RNF-03 (respaldo adicional)',18:'RNF-03 / RF-SW-03',19:'RNF-03 / RF-INT-01 (fallo seguro)',20:'RNF-03',21:'Respaldo adicional',22:'RNF-05',23:'RNF-03 (límites)',24:'RF-SW-02.1 / RNF-03',25:'RNF-01',26:'RF-SW-02.4',27:'RNF-01'})
methods.update({26:'repository/store.go · MarkRead; mail/service.go · Read',27:'mail/service.go · Send, List, Read, Delete'})
partial={22:'Parcial: evaluación humana pendiente'}
extra={13:' Reloj controlado: bloqueado a 899,999 s y permitido a 900 s; otra cuenta disponible (auth-clock.txt).',20:' Reloj controlado: rechazo a 1.800 s sin actividad y a 28.800 s aun con actividad; no se esperaron esos intervalos reales (auth-clock.txt).',21:' Go: respaldo reciente conservado; renovación con antigüedad simulada de 24 h; lectura restaurada tras reapertura y respaldo corrupto rechazado (go-test.txt).',23:' Reloj controlado: envío 21 denegado; otro usuario permitido; 59,999999999 s denegado y 60 s permitido. Ventana de fallos 900 s y reinicio tras login correcto (go-test.txt, auth-clock.txt).'}
for start,end in [(1,8),(9,17),(18,24),(25,27)]:
 page(f'7. Resultados de pruebas CP-{start:02d} a CP-{end:02d}','Trazabilidad actualizada · resultados locales')
 add('Se conserva la numeración del plan de Fase 3 (p. 9). Se usan los requisitos originales de Fase 2 (pp. 3-4 y 9); las pruebas de seguridad y recuperación adicionales conservan sus códigos CP. Se distingue la comprobación automatizada de la aceptación completa.','small')
 rows=[]
 for i in range(start,end+1):
  key=f'CP-{i:02d}'; result=R[key]; status=('No (cobertura parcial)' if i in partial else ('Sí' if result['pass'] else 'No')); evidence='validacion-macos-final/integracion.txt / '+key
  if i in (4,10,12,21,23):evidence+='; go-test.txt'
  if i in (13,20,23):evidence+='; auth-clock.txt'
  if i==10:evidence+='; trafico-tls.bin'
  if i==22:evidence+='; cliente-local.txt'
  rows.append((key,refs[i],methods[i],result['detail']+extra.get(i,''),status,evidence))
 table(['Código','Requisito','Archivo .go / método','Resultado obtenido','¿Pasó?','Registro real (sin captura)'],rows,[55,95,160,235,100,105])
page('7. Aceptación de RNF-01 a RNF-07','Criterios de Fase 2, p. 4; mediciones locales y límites de evidencia')
table(['Requisito','Criterio original / medición','Estado'],[('RNF-01','Máximo 2.000 ms en operaciones normales. '+R['CP-27']['detail'],'Sí, local'),('RNF-02','Servicios operativos durante pruebas planificadas: 30/30 consultas normales exitosas (CP-25); caída deliberada CP-19 excluida. No se mide disponibilidad prolongada.','Sí, ensayo local'),('RNF-03','Sin sesión válida no hay acceso y credenciales protegidas. CP-18: 20/20 denegadas; CP-09: 0 ocurrencias; TLS verificado y flujo cifrado real inspeccionado; fronteras temporales con reloj controlado, sin espera real.','Sí, ensayo demo'),('RNF-04','Código modular y README: 10 paquetes internal, dos puntos de entrada; build, vet y 16 pruebas Go aprobados.','Sí, local'),('RNF-05','Opciones comprensibles por usuarios de prueba: CP-22 recorre teclado y menú, salida 0; falta evaluación con personas.','No, parcial'),('RNF-06','Alta de usuarios sin modificar operaciones principales: CP-11 alta 201, login y bandeja 200 en FastAPI demo.','Sí, demo'),('RNF-07','Pruebas repetibles y datos medibles: 27 comprobaciones registradas, scripts y datos JSON; faltan capturas exigidas.','Sí, ensayo local')],[100,285,100])
page('8. Punto crítico y cierre','Bitácora de implementación')
add('Fecha: 7 de diciembre de 2026. En la revisión de la matriz de Fase 2 (p. 9) se detectó que abrir un mensaje mostraba su contenido pero no registraba el estado leído. Se añadió MarkRead en el repositorio, estado por destinatario y presentación textual en la bandeja. La escritura atómica conserva la independencia de copias y compatibilidad con archivos antiguos.','body')
add('Resultado observado: '+html.escape(R['CP-26']['detail'])+'. Evidencia: CP-26 en docs/evidencias/validacion-macos-final/integracion.txt y TestReadStatusPersistenceAndIsolation en go-test.txt. Código: internal/repository/store.go, internal/mail/service.go, internal/domain/domain.go e internal/ui/ui.go.','body')
add('Commit auténtico de la corrección: <link href="https://github.com/C4RT-max/proyecto-integrador-correos-internos/commit/fe403432a2e9cf7faaf8b44062c71d8ff3427896">fe403432a2e9cf7faaf8b44062c71d8ff3427896</link>. El diff incorpora MarkRead. No se dispone de una conversación grupal acreditada y no se reconstruye una.','small')
add('Alcance y validación complementaria','h2');table(['Pendiente','Acción requerida'],[['Repositorio y autoría','Revisión disponible en fase4-poo; cada integrante registra sus aportes reales.'],['Evidencias','Ejecutar desde dos equipos físicos, capturar ambas IP y resultados; evaluar usabilidad con personas. No se encontró otro FastAPI original en las ramas e historial accesibles.'],['Bitácora','Aportar conversación real del grupo si existe. El commit de la corrección ya está enlazado.']],[140,347]);add('Tecnologías: biblioteca estándar de Go, FastAPI y Uvicorn. Licencia MIT del repositorio base. Se utilizó ChatGPT y Codex como apoyo para revisión técnica, correcciones, documentación y ejecución de pruebas. El grupo debe comprender y defender el trabajo. Se conservan los PDF históricos originales con sus créditos.','small')
def footer(c,doc):
 w,h=c._pagesize
 c.setFont('Times-Roman',9);c.setFillColor(colors.black);c.drawRightString(w-54,31,str(doc.page))
land=landscape(A4)
doc=BaseDocTemplate(str(D/'Fase4_POO_Grupo9.pdf'),pagesize=A4,title='Proyecto integrador - Fase 4 POO Grupo 9',author='José Martín Fuel, Kevin Almache, Felipe Montenegro')
for ident,(w,h) in [('vertical',A4),('horizontal',land)]:
 frame=Frame(48,45,w-96,h-90,leftPadding=3,rightPadding=3,topPadding=3,bottomPadding=3)
 doc.addPageTemplates(PageTemplate(id=ident,frames=[frame],pagesize=(w,h),onPage=footer))
doc.build(S)
