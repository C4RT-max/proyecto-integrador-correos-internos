#!/usr/bin/env python3
"""Informe académico de interfaz gráfica y correcciones, basado en las evidencias disponibles."""
from pathlib import Path
import json,re
from xml.sax.saxutils import escape
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.pagesizes import A4,landscape
from reportlab.platypus import BaseDocTemplate,PageTemplate,Frame,Paragraph,Spacer,Table,TableStyle,Image,PageBreak,NextPageTemplate
from reportlab.graphics.shapes import Drawing,Rect,String,Line,Polygon
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs';E=D/'evidencias/revision-interfaz-2026-12-11';N=E/'navegador'
F=D/'evidencias/cierre-2026-12-11'; CP=F/'cp-capturas'; V=F/'regresion'
R=json.loads((CP/'integracion/integracion.json').read_text()); CAP=json.loads((CP/'capturas.json').read_text()); CASES={x['code']:x for x in CAP['cases']}
assert len(CASES)==27 and all(x['pass'] for x in CASES.values())
G=json.loads((N/'resultados.json').read_text());C=json.loads((D/'CONTROL_ENTREGA.json').read_text())
URL='https://github.com/C4RT-max/proyecto-integrador-correos-internos/tree/fase4-poo'
styles=getSampleStyleSheet()
for name,size,leading,font in [('BodyX',10,14,'Helvetica'),('SmallX',8.5,11,'Helvetica'),('CellX',8.3,11,'Helvetica'),('HeadX',8.5,11,'Helvetica-Bold'),('TitleX',18,23,'Helvetica-Bold'),('SubX',12,16,'Helvetica-Bold')]:
 styles.add(ParagraphStyle(name=name,fontName=font,fontSize=size,leading=leading,spaceAfter=8,textColor=colors.black))
styles.add(ParagraphStyle(name='CoverX',fontName='Helvetica-Bold',fontSize=16,leading=23,alignment=1,textColor=colors.black,spaceAfter=12))
styles.add(ParagraphStyle(name='CenterX',parent=styles['BodyX'],alignment=1,fontSize=12,leading=18))
S=[]
def p(text,style='BodyX'):return Paragraph(escape(str(text)),styles[style])
def add(text,style='BodyX'):S.append(p(text,style))
def title(text):add(text,'TitleX')
def sub(text):add(text,'SubX')
def new(text):S.append(PageBreak());title(text)
def table(rows,widths,compact=False):
 t=Table([[p(v,'HeadX' if i==0 else 'CellX') for v in row] for i,row in enumerate(rows)],colWidths=widths,repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.5,colors.black),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),2 if compact else 6),('BOTTOMPADDING',(0,0),(-1,-1),2 if compact else 6)]));S.extend([t,Spacer(1,10)])
def image(path,maxw,maxh):
 with PILImage.open(path) as im:w,h=im.size
 scale=min(maxw/w,maxh/h);S.append(Image(str(path),width=w*scale,height=h*scale))
def footer(c,doc):
 w,h=c._pagesize;c.setFont('Helvetica',8);c.setFillColor(colors.black);c.drawString(44,26,'UIDE · POO · Grupo 9');c.drawRightString(w-44,26,str(doc.page))
# Cover
S.append(Spacer(1,28));image(D/'logo-uide.jpg',350,170);S.append(Spacer(1,25))
add('UNIVERSIDAD INTERNACIONAL DEL ECUADOR','CoverX');add('PROYECTO INTEGRADOR','CoverX');add('INTERFAZ GRÁFICA Y CORRECCIONES DE LA FASE 4','CoverX');S.append(Spacer(1,15));add('Sistema de gestión de correos internos entre dos sedes','CenterX');add('Programación Orientada a Objetos · 3-B · Grupo 9','CenterX');S.append(Spacer(1,18))
for name in ('José Martín Fuel','Kevin Almache','Felipe Montenegro'):add(name,'CenterX')
S.append(Spacer(1,20));add('11 de diciembre de 2026','CenterX');S.append(Paragraph('<link href="'+URL+'">'+URL+'</link>',styles['CenterX']))
new('1. Interfaz gráfica y alcance')
add('La plataforma de correos internos incorpora una interfaz gráfica web servida por Go. Conserva las operaciones, persistencia y autenticación de la Fase 4, sin duplicar las reglas de negocio del servidor. El acceso se realiza mediante el navegador del equipo cliente.')
table([['Requisito','Operación','Evidencia (anexo A)'],['RF-SW-03','Iniciar sesión / cerrar sesión','Figuras 1, 8 y 15'],['RF-SW-02.1','Enviar mensaje con adjunto','Figuras 4 y 6'],['RF-SW-02.2','Consultar bandeja de entrada','Figura 9'],['RF-SW-02.3','Consultar enviados','Figura 7'],['RF-SW-02.4','Leer mensaje y descargar adjunto','Figura 10'],['RF-SW-02.5','Eliminar copia propia','Figuras 11 y 12'],['RF-INT-01','Integración con FastAPI','Figuras 3, 14, 15 y 16']],[125,230,152])
sub('Alcance de la evidencia')
add('Las pruebas y capturas corresponden a un laboratorio local con FastAPI de demostración. No se realizó la demostración entre dos equipos físicos. La sección 7 presenta la evaluación con tres participantes externos y las mejoras posteriores. El intercambio grupal está documentado en la sección 8; las contribuciones de las otras cuentas conservan su verificación independiente. Se incorporan 27 capturas de pruebas obtenidas durante su ejecución. Los resultados automatizados se presentan como tales.')
sub('Repositorio')
add('Rama: '+C['rama']+'. Código de esta revisión: '+C['commit_tecnico']+'. El identificador corresponde al commit técnico previo al cierre documental.')
new('2. Respuesta a la retroalimentación')
add('La retroalimentación de Fase 4 reconoce las operaciones y 16 pruebas Go existentes. Las cinco observaciones y la sugerencia final se atienden con el siguiente alcance, sin modificar el informe histórico.')
table([['Observación de la profesora','Estado','Respuesta y evidencia'],['Una sola cuenta publicó Fase 4; faltan aportes individuales en README.','Parcial','README: historial y contribución técnica publicada con C4RT-max. Las aportaciones de las otras cuentas se registrarán con sus cambios reales.'],['No hay ejecución en dos equipos (p. 10).','Parcial','README y PROTOCOLO_INTERFAZ.md: configuración de cliente y servidor mediante HTTPS. Falta la demostración en dos equipos.'],['Faltan actor, criterios medibles y documentos en PDF de Fases 1 y 2.','Corregida','Correcciones_Fases1_2.pdf, pp. 1–2: actores e indicadores; ocho conversiones PDF en docs/correcciones-fases-1-2/.'],['Pruebas de Fase 4 sin capturas (pp. 11–14).','Corregida','27/27 casos ejecutados y capturados en un panel de navegador en vivo. Matriz de trazabilidad y figuras 20–46 en anexo B; se conservan las 19 capturas de GUI.'],['La bitácora no cuenta cómo se conversó el problema.','Corregida','BITACORA_INTERFAZ.md y sección 8: intervenciones de José Martín Fuel, Kevin Almache y Felipe Montenegro, compromisos y seguimiento de commits.'],['Ejecutar el cliente en otro equipo y repartir los commits.','Parcial','Cliente separado del servidor mediante TLS; quedan por acreditar la ejecución LAN y los aportes individuales.']],[162,65,280])
new('3. Correcciones documentales anteriores')
table([['Antecedente','Decisión y ubicación'],['Fase 1: documentos .md y enlace poco visible.','Se mantienen ocho conversiones PDF: FASE_1, MATRIZ_ACTORES_ROLES, CONTRATO_COMUNICACION, INTEGRIDAD_Y_LICENCIA, GUION_VIDEO, ENTREGA, TABLERO_SEGUIMIENTO y updated_schedule. Enlace visible en portada y README. '],['Fase 2: actores y aceptación medible.','El anexo Correcciones_Fases1_2.pdf añade actores por requisito y criterios observables sin alterar códigos ni umbrales históricos. La matriz original de p. 9 exige lectura persistente; CP-26 la comprueba.'],['Fase 3: almacenamiento no ubicado y App componía Handler.','Se conservan arquitectura.drawio y clases por responsabilidad ya corregidas. El nuevo arquitectura-gui.drawio muestra composición local y uso de APIClient; el cliente no accede a Store.'],['Fase 3: secuencias recortadas, sin alternativas.','Se conservan secuencia-login.drawio y secuencia-consulta.drawio con alternativas y participantes dentro del diagrama. '],['Fase 3: códigos RF-SEC y ausencia de medición de 2 s.','Se usan RF-SW y RNF de Fase 2. CP-25 y CP-27 conservan mediciones locales contra el máximo original de 2.000 ms.'],['Fase 3: faltaban pantallas y entrega visible.','La GUI permite las cinco operaciones, login y logout. Las capturas se incluyen en el anexo A.']],[170,337])
add('Fuentes: documentos de Fases 1–4 y retroalimentación de Fase 4. Se conserva el alcance de correos internos establecido en Fase 2.','SmallX')
new('4. Arquitectura de la interfaz')
add('El navegador se conecta al proceso mail-gui del mismo equipo por loopback. Ese proceso reutiliza APIClient y AuthClient para hablar por HTTPS con Go y FastAPI. La contraseña solo sale del proceso cliente hacia FastAPI; el token permanece en memoria y no se incorpora al HTML. La sesión es única por proceso: cada usuario debe usar su propia instancia.')
d=Drawing(507,253)
# Esquema monocromático: conexiones ortogonales y flechas en el sentido de la solicitud.
boxes=[(0,181,130,60,['Navegador','HTML / CSS','Equipo cliente']), (185,181,137,60,['gui.App','MailClient','Host / Origin / CSRF']), (377,181,130,60,['APIClient','AuthClient','Token en memoria']), (27,20,170,76,['Servidor Go','Handler / MailService','Store: datos privados']), (320,20,187,76,['FastAPI demo','Credenciales y sesiones','Servicio de autenticación'])]
for x,y,w,h,lines in boxes:
 d.add(Rect(x,y,w,h,strokeColor=colors.black,fillColor=colors.white,strokeWidth=.8))
 for i,line in enumerate(lines):d.add(String(x+w/2,y+h-17-i*15,line,fontName='Helvetica-Bold' if i==0 else 'Helvetica',fontSize=9,textAnchor='middle',fillColor=colors.black))
def arrow(points):
 for (x1,y1),(x2,y2) in zip(points,points[1:]):d.add(Line(x1,y1,x2,y2,strokeWidth=.9,strokeColor=colors.black))
 (x1,y1),(x2,y2)=points[-2:]; length=((x2-x1)**2+(y2-y1)**2)**.5; ux=(x2-x1)/length;uy=(y2-y1)/length
 d.add(Polygon([x2,y2,x2-7*ux+3*uy,y2-7*uy-3*ux,x2-7*ux-3*uy,y2-7*uy+3*ux],fillColor=colors.black,strokeColor=colors.black,strokeWidth=.4))
def label(x,y,text):d.add(String(x,y,text,fontName='Helvetica',fontSize=8,textAnchor='middle',fillColor=colors.black))
arrow([(130,211),(185,211)]);label(157.5,220,'HTTP local')
arrow([(322,211),(377,211)]);label(349.5,220,'Reutiliza')
arrow([(403,181),(403,141),(112,141),(112,96)]);label(252,149,'HTTPS: operaciones de correo')
arrow([(474,181),(474,96)]);label(441,126,'HTTPS');label(441,115,'login/logout')
arrow([(197,58),(320,58)]);label(258.5,68,'HTTPS: valida sesión')
S.append(d)
add('Diagrama editable: docs/arquitectura-gui.drawio.','SmallX')
table([['Archivo o paquete','Responsabilidad'],['cmd/mail-gui/main.go','Configuración, escucha loopback y cierre ordenado.'],['internal/gui/gui.go','Formularios, rutas, avisos, Host/Origin/CSRF y adaptación al cliente existente.'],['internal/gui/pages.html / style.css','Presentación semántica, etiquetas, foco y región de tabla desplazable.'],['internal/client / authclient','Operaciones y sesión por HTTPS con CA verificada.'],['scripts/evaluation/ y evaluation_lab.py','Asistente de tareas separado, correo temporal, registro y exportación.']],[205,302])
new('5. Pruebas de funcionamiento')
add('Fecha: 11/12/2026, America/Guayaquil. Entorno: macOS, Go y Python 3.12; Chromium 148. FastAPI demo y Go se ejecutaron como procesos reales con certificados temporales y verificación TLS. Los datos de prueba son ficticios y se aíslan de la configuración normal.')
table([['Verificación','Resultado','Evidencia en docs/evidencias/cierre-2026-12-11/'],['Go build / vet / test / race','Aprobados; 19 pruebas Go','regresion/go-test.txt; build.txt, vet.txt y race.txt. 16 anteriores y 3 nuevas de GUI.'],['Reloj controlado de autenticación','4/4','regresion/auth.txt. Fronteras con reloj controlado; no espera real.'],['Integración de Fase 4','27/27 comprobaciones','cp-capturas/ejecucion.txt e integracion/integracion.json; 27 imágenes y capturas.json.'],['Formularios HTTP','12/12','regresion/http.txt y http/resultados.json.'],['Navegador real','15/15','regresion/navegador.txt; 19 imágenes anteriores conservadas y contraseña enmascarada adicional.'],['Registro de evaluación','6/6 pruebas unitarias y flujo de navegador','regresion/evaluacion.txt y evaluacion-navegador.txt; datos sintéticos separados.']],[145,110,252])
add('La revisión anterior se verificó desde una copia limpia; el cierre vuelve a ejecutar todas las suites. Los resultados de rendimiento de este informe corresponden a la ejecución capturada, identificada en capturas.json.','SmallX')
sub('Fallo detectado y corregido')
add('La primera prueba real de login falló con «Origen no autorizado», aunque los ensayos HTTP pasaban. Referrer-Policy: no-referrer impedía conservar el Origin esperado en Chromium. Se cambió a same-origin y se repitió el recorrido completo. Las pruebas de regresión mantienen el rechazo de orígenes ajenos, null, Host incorrecto y CSRF inválido.')
sub('Persistencia y aceptación')
add(R['CP-26']['detail']);add(R['CP-27']['detail']);add('Las mediciones corresponden al entorno local descrito en la sección 1.','SmallX')
new('6. Accesibilidad y RNF-05')
add('Fase 3, p. 10: teclado, etiquetas, errores que expliquen lo ocurrido y la acción posible, significado independiente del color y orden constante. La consigna nueva añade legibilidad/contraste y nombres de botones consistentes.')
table([['Criterio','Implementación y verificación','Captura del anexo'],['Teclado y foco','GUI-13 recorre operaciones con Tab/Shift+Tab y Enter/Space. Descarga y apertura del selector comprobadas. El archivo de prueba se seleccionó mediante automatización.','17-foco-teclado; 02-teclado'],['Etiquetas','label asociado a usuario, clave, destinatarios, asunto, mensaje y adjuntos. Las pruebas usan sus nombres accesibles.','01-login; 04-enviar'],['Legibilidad y contraste','Texto y controles visibles medidos en Chromium. Todos los siete pares comprobados superan 4,5:1.','04-enviar; contraste.json'],['Ampliación 200 %','Zoom de contenido mediante CSS, tabla con ancho mínimo y desplazamiento por teclado. No equivale a ensayo manual de zoom nativo.','18-zoom-200; 19-formulario-200'],['Consistencia y orden','Navegación compartida, nombres estables y encabezados semánticos.','07-enviados; 09-bandeja'],['Errores sin depender del color','Texto de Error/Resultado con explicación y recuperación; no se muestra buzón vacío cuando falló la consulta.','03-clave-incorrecta; 13-servidor-caido; 14-fastapi-caido']],[107,290,110])
contrast=json.loads((N/'contraste.json').read_text());table([['Elemento medido','Relación de contraste']]+[[c['selector'],str(c['ratio'])+':1'] for c in contrast],[330,177])
add('4,5:1 es un objetivo complementario propuesto, no un umbral numérico de RNF-05 de Fase 2. La comprensión por usuarios se evalúa mediante el protocolo de la sección 7.','SmallX')
from usability_report import blocks, write_markdown
write_markdown()
for kind,args in blocks():
 if kind=='page':new(*args)
 elif kind=='sub':sub(*args)
 elif kind=='table':table(*args)
 else:add(*args)
new('8. Bitácora, contribuciones y créditos')
sub('Lectura persistente: antecedente conservado')
add('Se revisó el diff de fe403432a2e9cf7faaf8b44062c71d8ff3427896, del 7/12/2026: incorpora MarkRead y read_by_user. CP-26 comprobó nuevamente persistencia e independencia por destinatario. La corrección se conserva en esta entrega.')
sub('Decisiones técnicas del 11/12/2026')
add('Se corrigió la incompatibilidad del origen de formularios detectada por Chromium, se mejoró la tabla ampliada para conservar legibilidad y foco, y se evitó confundir un fallo del servidor con una bandeja vacía. El instalador ahora comprueba Python 3.10 o superior. El instrumento de evaluación utiliza un laboratorio separado del correo normal.')
add('La bitácora técnica se encuentra en docs/BITACORA_INTERFAZ.md y relaciona cada decisión con su implementación y sus comprobaciones.')
sub('Contribuciones verificadas')
add('El historial registra a C4RT-max en la publicación de Fase 4 y el cambio de MarkRead, y a elskibidikevinxd en aportes históricos de documentación y topología. La implementación y el cierre técnico de esta entrega se registran con C4RT-max.')
for contribution in C['contribuciones']:add(str(contribution))
sub('Créditos y licencia')
add('Se conserva la licencia MIT y los créditos históricos. Go y su biblioteca estándar sirven la interfaz HTML/CSS. FastAPI y Uvicorn proporcionan la autenticación demo. Requests, Beautiful Soup, Playwright y Chromium se usan para pruebas; ReportLab genera este PDF y Pillow/pypdf apoyan su revisión. Las conversiones previas del kit utilizaron Mistune y WeasyPrint.')
add('ChatGPT y Codex se utilizaron como apoyo en implementación, correcciones, documentación y pruebas.')
# Intercambio proporcionado por el equipo, conservado con sus nombres completos.
TEAM=json.loads((D/'REGISTRO_INTERCAMBIO_GRUPAL.json').read_text())
new('8.1. Intercambio escrito del equipo')
add('Registro incorporado el 12/12/2026. '+TEAM['registro'])
for turn in TEAM['intervenciones']:
 sub(turn['nombre']+' · '+turn['tema'])
 add('«'+turn['texto']+'»')
new('8.2. Compromisos y seguimiento')
sub('Síntesis del intercambio')
add(TEAM['sintesis'])
sub('Compromisos expresados antes de la entrega')
for item in TEAM['compromisos']:
 sub(item['nombre'])
 add('«'+item['texto']+'»')
sub('Seguimiento de los temas tratados')
table([['Tema','Evidencia publicada','Commit']]+[[x['tema'],x['evidencia'],x['commit'][:7]] for x in TEAM['seguimiento']],[115,320,72])
add('Los commits permiten comprobar los temas tratados; no atribuyen retroactivamente los cambios a las intervenciones ni acreditan por sí solos los compromisos individuales. La evaluación propuesta por Felipe cuenta ahora con resultados en la sección 7. El intercambio grupal queda documentado de forma independiente de la demostración entre computadoras.')
add(TEAM['alcance'],'SmallX')
# Appendix of actual browser captures, landscape for legibility.
S.extend([NextPageTemplate('horizontal'),PageBreak()]);title('Anexo A. Pantallas y mensajes de la interfaz')
add('Ensayo local en una sola Mac, 11/12/2026. GUI: 127.0.0.1:28080; servidor Go: HTTPS 127.0.0.1:28443; FastAPI demo: HTTPS 127.0.0.1:29443.  Imágenes originales en docs/evidencias/revision-interfaz-2026-12-11/navegador/.')
add('Las capturas se obtuvieron mediante Chromium con cuentas y mensajes de prueba. Los resultados de persistencia, recuperación y descarga se registran en navegador.txt.')
add('Figura 47: comprobación adicional de contraseña enmascarada, archivo cierre-2026-12-11/regresion/navegador/20-password-oculta.png.','SmallX')
sub('Índice de pantallas y mensajes')
names={'01-login':'Formulario de inicio de sesión','02-teclado':'Foco visible alcanzado con Tab','03-clave-incorrecta':'Credenciales incorrectas','04-enviar':'Pantalla de envío y etiquetas','05-dato-invalido':'Destinatario inválido; formulario conservado','06-exito':'Envío completado','07-enviados':'Mensajes enviados','08-cierre':'Cierre de sesión','09-bandeja':'Bandeja del destinatario, no leído','10-leer':'Lectura y descarga de adjunto','11-eliminar':'Eliminar solo la copia propia','12-eliminado':'Copia eliminada','13-servidor-caido':'Servidor Go detenido; recuperación posterior verificada','14-fastapi-caido':'FastAPI detenido; no se entregan datos','15-sesion-revocada':'Sesión revocada al reiniciar FastAPI','16-fastapi-login':'FastAPI sin respuesta durante login','17-foco-teclado':'Recorrido por teclado y adjunto ficticio','18-zoom-200':'Tabla ampliada al 200 %, foco y desplazamiento','19-formulario-200':'Formulario ampliado al 200 %'}
table([['Figura','Archivo de evidencia','Descripción']]+[[str(i),k+'.png',v] for i,(k,v) in enumerate(names.items(),1)],[55,190,500],True)
for i,(name,caption) in enumerate(names.items(),1):
 S.extend([NextPageTemplate('vertical' if i>=18 else 'horizontal'),PageBreak()]);title(f'Figura {i}. {caption}');image(N/(name+'.png'),507 if i>=18 else 745,620 if i>=18 else 430)
 if 'zoom' in name or '200' in name:add('Ampliación de contenido CSS al 200 %. La imagen completa conserva la altura necesaria para acceder a todos los controles.','SmallX')
# Matriz y capturas de la ejecución real de los 27 casos.
S.extend([NextPageTemplate('horizontal'),PageBreak()]);title('Anexo B. Matriz y evidencia de las 27 pruebas')
add('Las imágenes se capturaron en Chromium durante una ejecución de integration.py. Después de cada comprobación, el panel recibió su resultado y el ejecutor esperó la captura antes de continuar. No se cargaron logs previos. La marca de tiempo de cada panel está expresada en UTC. Fuente: docs/evidencias/cierre-2026-12-11/cp-capturas/.','SmallX')
add('CP-20 utiliza reloj controlado. CP-13 y CP-21 se complementan con las pruebas de frontera y respaldo de las suites Python/Go. CP-22 acredita el recorrido automatizado de consola, no una evaluación con participantes. Los archivos Go se indican relativos a app-go/internal/; auth-demo/main.py se indica desde la raíz.','SmallX')
for group in (range(1,7),range(7,13),range(13,19),range(19,25),range(25,28)):
 if group.start!=1:S.append(PageBreak());title('Anexo B. Matriz de trazabilidad (continuación)')
 rows=[['Caso','Requisito','Archivo y método','Resultado observado','Estado','Evidencia']]
 for i in group:
  code=f'CP-{i:02d}';c=CASES[code]
  rows.append([code,c['requirement'],c['source']+' · '+c['method'],c['detail'],'Sí' if c['pass'] else 'No',f'Figura {i+19} · '+c['file']])
 table(rows,[47,88,180,300,50,80])
for i in range(1,28):
 c=CASES[f'CP-{i:02d}'];S.append(PageBreak());title(f'Figura {i+19}. '+c['code']+' · '+c['title']);image(CP/c['file'],745,440)
S.append(PageBreak());title('Figura 47. Contraseña enmascarada antes de iniciar sesión');image(V/'navegador/20-password-oculta.png',745,440)


S.append(PageBreak());title('Anexo C. Mejoras tras la evaluación')
add('Capturas reales de la regresión técnica del 12/12/2026. No son una segunda evaluación con participantes. Las figuras 1–47 se conservan sin sustituir sus imágenes originales.')
table([['Antes','Después','Cambio observable'],['Figura 4','Figura 48','Instrucciones de destinatarios, asunto y adjuntos; textos secundarios a 16 px.'],['Figura 11','Figura 49','Nombre «Eliminar mensaje» y explicación de que solo afecta a la cuenta del usuario.'],['Figura 19','Figura 50','Formulario corregido con ampliación de contenido al 200 %.']],[130,130,485])
U=D/'evidencias/usabilidad-2026-12-12/regresion/navegador'
for number,name,caption,vertical in [(48,'04-enviar','Instrucciones del formulario y textos secundarios',False),(49,'11-eliminar','Eliminación con explicación del alcance',False),(50,'19-formulario-200','Formulario corregido ampliado al 200 %',True)]:
 S.extend([NextPageTemplate('vertical' if vertical else 'horizontal'),PageBreak()]);title(f'Figura {number}. {caption}');image(U/(name+'.png'),507 if vertical else 745,620 if vertical else 440)


doc=BaseDocTemplate(str(D/'Interfaz_POO_Grupo9.pdf'),pagesize=A4,title='Interfaz gráfica y correcciones - Grupo 9',author='José Martín Fuel; Kevin Almache; Felipe Montenegro')
for ident,size in [('vertical',A4),('horizontal',landscape(A4))]:
 w,h=size;doc.addPageTemplates(PageTemplate(id=ident,frames=[Frame(44,43,w-88,h-85,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)],pagesize=size,onPage=footer))
doc.build(S)
print(D/'Interfaz_POO_Grupo9.pdf')
