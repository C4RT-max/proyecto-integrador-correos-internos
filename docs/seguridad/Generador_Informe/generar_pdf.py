from pathlib import Path
import json, html, io, argparse
parser=argparse.ArgumentParser();parser.add_argument("--firmas-dir");parser.add_argument("--salida");args=parser.parse_args()
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, NextPageTemplate, KeepTogether, Preformatted
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from PIL import Image as PI
G=Path(__file__).resolve().parent; O=G.parent; d=json.loads((G/'datos_informe.json').read_text()); R=d['results']; catalog=d['catalog']; matrix=d['matrix']
S=getSampleStyleSheet();S.add(ParagraphStyle(name='BodyAcademic',fontName='Times-Roman',fontSize=11,leading=14,spaceAfter=8,allowWidows=0,allowOrphans=0));S.add(ParagraphStyle(name='TitleAcademic',fontName='Times-Bold',fontSize=16,leading=20,spaceAfter=12,keepWithNext=True));S.add(ParagraphStyle(name='SmallAcademic',fontName='Times-Roman',fontSize=9,leading=11));S.add(ParagraphStyle(name='CoverAcademic',fontName='Times-Roman',fontSize=14,leading=22,alignment=1,spaceAfter=14));S.add(ParagraphStyle(name='SubAcademic',fontName='Times-Bold',fontSize=12,leading=15,spaceAfter=8,keepWithNext=True))
story=[]
def p(t,style='BodyAcademic'):
 metrics={'{{RTO}}':next(x['observed']['segundos'] for x in R['PS-08']['subcases'] if x['name']=='Recuperación completa medida'),'{{EDAD}}':next(x['observed']['edad_s'] for x in R['PS-08']['subcases'] if x['name']=='Antigüedad y recuperación'),'{{LOGIN}}':next(x['observed']['login_seconds'] for x in R['PS-06']['subcases'] if x['name']=='Verificación contra hash persistente')}
 for k,v in metrics.items():t=t.replace(k,str(v).replace('.',','))
 return Paragraph(t,S[style])
def add(t):story.append(p(t))
def title(t):story.append(p(t,'TitleAcademic'))
def sub(t):story.append(p(t,'SubAcademic'))
first_break=True
def page():
 global first_break
 if first_break:story.append(PageBreak());first_break=False
 else:story.append(Spacer(1,12))
def table(headers,rows,widths):
 data=[[p(html.escape(str(c)),'SmallAcademic') for c in row] for row in [headers]+rows]
 t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.6,colors.black),('BACKGROUND',(0,0),(-1,-1),colors.white),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]));story.append(t);story.append(Spacer(1,10))
# Cover
story.append(Spacer(1,20));im=PI.open(G/'logo_uide.png');story.append(Image(str(G/'logo_uide.png'),width=230,height=230*im.height/im.width));story.append(Spacer(1,24))
for t in ['<b>UNIVERSIDAD INTERNACIONAL DEL ECUADOR</b>','Fundamentos de la Seguridad','<b>Proyecto integrador</b><br/>Sistema de gestión de correos internos entre dos sedes','<b>Fase 4: Validación y documentación de seguridad</b>','Grupo 9 · Semana 15 · Modalidad grupal','<b>Integrantes</b><br/>Kevin Almache<br/>José Martín Fuel<br/>Felipe Montenegro','13 de diciembre de 2026']:
 story.append(p(t,'CoverAcademic'))
page();title('1. Introducción, objetivo y alcance')
add('Esta fase contrasta los controles del sistema de correos con los riesgos y requisitos definidos en las fases 1 y 2. Se revisó la versión funcional disponible, se corrigieron discrepancias del código y se ejecutaron pruebas positivas y negativas con datos ficticios. La finalidad es demostrar resultados verificables y atender las observaciones de la Fase 3.')
add('El trabajo se realizó sobre una copia independiente de la revisión local <b>45218fd10ce27a692c9845c823a23126d05446c3</b>, como copia de auditoría. La rama de publicación parte de 3342f32, cuya aplicación es la misma; no incorpora el pulido documental local de otras asignaturas. La publicación se limita a la rama fase4-seguridad del mismo repositorio; las ramas de Programación y las entregas anteriores se conservan. Los documentos originales y sus huellas SHA-256 están identificados en el respaldo técnico.')
sub('Arquitectura comprobada')
table(['Componente','Responsabilidad y almacenamiento'],[
['Navegador y cliente Go','Interfaz local y cliente de consola. El navegador se conecta por HTTPS al cliente web en el modo de Seguridad.'],['Servidor Go','Operaciones de correo, autorización por participante, adjuntos, cuotas y persistencia JSON.'],['FastAPI','Validación de credenciales, sesiones y roles. Cuentas persistentes en un archivo JSON privado; sesiones en memoria.'],['Respaldo y recuperación','Copias cifradas de correo en Go y herramienta offline para una copia coordinada de cuentas y correo.']], [125,370])
add('Flujo: navegador → cliente Go → servidor de correo → servicio FastAPI. Los enlaces de la ejecución de Seguridad usan TLS 1.3. La autenticación determina la identidad y vigencia de la sesión; la autorización comprueba la participación en el mensaje o el rol administrativo actual.')
sub('Método y entorno')
add('Se ejecutaron los servicios reales en una computadora macOS, usando direcciones de loopback y puertos aislados. A es el remitente ficticio, B el destinatario, C un tercero y D el administrador. Las pruebas utilizaron solicitudes HTTPS, inspección controlada de archivos, registros y Chromium. Los límites de tiempo extensos se verificaron con relojes controlados; esto no representa una espera física de 15 minutos u 8 horas.')
add('El anexo distingue capturas del panel vivo del ejecutor, capturas directas de la interfaz y extractos de salida real de terminal. No representan una conexión entre sedes. La Fase 3 muestra un cliente de consola anterior; se conserva la continuidad de requisitos sin atribuir a esa versión el código actual.')
page();title('2. Riesgos y requisitos finales de seguridad')
table(['Activo','Descripción original'],[['A-01','Datos de usuarios'],['A-02','Credenciales y acceso'],['A-03','Mensajes y adjuntos'],['A-04','Aplicación y servidor'],['A-05','Almacenamiento y respaldos'],['A-06','Comunicaciones entre sedes']],[65,430])
table(['Riesgo','Descripción'],[['R-01','Acceso a una cuenta ajena'],['R-02','Consulta o eliminación de mensajes ajenos'],['R-03','Pérdida de información almacenada'],['R-04','Interceptación de comunicaciones'],['R-05','Exposición de credenciales almacenadas'],['R-06','Saturación del servicio']],[65,430])
add('Se mantienen los ocho requisitos RF-SEC-01 a RF-SEC-08 y los controles C-01 a C-08 de la Fase 2. Los criterios siguientes se utilizan sin reducir sus umbrales ni sustituir la validación entre sedes por una validación local.')
page();title('2.1. Criterios de aceptación conservados')
table(['Requisito / control','Criterio'],[
['RF-SEC-01 / C-01\nIdentidad y sesión','Cuenta activa, identidad comprobada en cada operación, rechazo si falla autenticación. Inactividad máxima 1800 s y duración absoluta 28800 s. Cierre y deshabilitación revocan acceso.'],
['RF-SEC-02 / C-02\nAcceso por mensaje','Solo remitente y destinatarios acceden al contenido y adjuntos. La eliminación afecta únicamente la copia propia; conocer el ID no concede permisos.'],
['RF-SEC-03 / C-03\nHash y secretos','Argon2id con sal individual: 19456 KiB, dos iteraciones y paralelismo uno. No exponer contraseña, hash ni sesión completa en respuestas o registros.'],
['RF-SEC-04 / C-04\nCanal protegido','TLS 1.3; validar cadena, nombre y vigencia del certificado. Rechazar texto plano, certificados inválidos y alteraciones. Incluye los enlaces entre sedes.'],
['RF-SEC-05 / C-05\nPrivilegios separados','Rol vigente y denegación por defecto. Administrar cuentas no permite leer buzones ajenos ni contraseñas. Recuperación bajo un operador autorizado y auditoría sin secretos.'],
['RF-SEC-06 / C-06\nRespaldo y recuperación','Copia consistente de cuentas, mensajes, adjuntos y permisos cada 12 h, cifrada en otro disco y con clave separada. Antigüedad ≤ 24 h, recuperación aislada ≤ 2 h e invalidación de sesiones anteriores.'],
['RF-SEC-07 / C-07\nRestricción de intentos','Cinco fallos consecutivos en 900 s restringen la cuenta durante 900 s. Sin afectar otras cuentas ni prolongar bloqueo por nuevos intentos.'],
['RF-SEC-08 / C-08\nLímites y guardado','10000000 bytes acumulados de adjuntos por mensaje y 20 envíos válidos por cuenta en ventana fija de 60 s. Reservas atómicas, rechazo sin guardado parcial ni alteración previa.']],[145,350])
page();title('3. Atención a las observaciones de la Fase 3')
table(['Observación','Atención y evidencia actual'],[
['Identificar algoritmo y almacenamiento','La inspección inicial encontró PBKDF2-HMAC-SHA256 con 600000 iteraciones y cuentas solo en memoria. Se implementó Argon2id con los parámetros originales y persistencia privada. PS-06 muestra la estructura redactada y verifica sales y hashes distintos.'],
['Corregir PS-03 histórica','El HTTP 401 ante credenciales incorrectas, visible en Fase 3, corresponde al rechazo esperado. Se corrige a aprobada para ese subcaso; equivale a una parte de PS-02 original.'],
['Corregir PS-05 histórica','El rechazo por falta de perfil administrador corresponde al resultado esperado. Se corrige a aprobada para ese subcaso; equivale a una parte de PS-05 original.'],
['Completar trazabilidad','Se completan las diez relaciones originales con requisitos, controles, casos, resultados y evidencias. Los estados parciales se mantienen explícitos.']],[145,350])
table(['Código de Fase 3','Comportamiento','Equivalencia de Fase 2 y 4'],[['PS-01','Registro autorizado','PS-05, subcaso de creación'],['PS-02','Inicio válido','PS-01'],['PS-03','Inicio inválido','PS-02, subcaso negativo'],['PS-04','Acceso autorizado','PS-03, subcaso permitido'],['PS-05','Administración denegada','PS-05, subcaso negativo']],[110,190,195])
add('Las equivalencias no aprueban automáticamente los casos completos. En esta fase se usa la numeración original de trece pruebas. La corrección histórica se fundamenta en las evidencias de rechazo de las páginas 5, 6, 9 y 10 de la Fase 3; el documento anterior se conserva intacto.')
add('El respaldo cifrado mostrado en la Fase 3 no demuestra el algoritmo de las contraseñas. El hash Argon2id verifica una contraseña sin almacenarla de forma reversible; AES-256-GCM protege una copia que debe poder recuperarse con una clave autorizada.')
page();title('4. Validación de autenticación y autorización')
add('Los cuatro usuarios ficticios iniciaron sesión y A consultó su bandeja. La contraseña incorrecta, la cuenta inexistente y la cuenta deshabilitada recibieron rechazo genérico, sin emisión de sesión. Se verificaron las ocho rutas protegidas con sesiones ausentes, inválidas, cerradas y deshabilitadas; el fallo del servicio de autenticación también impidió operar.')
add('La sesión utiliza un token aleatorio de 32 bytes y el servidor conserva su índice SHA-256. Los límites de 1800 s de inactividad y 28800 s absolutos se verificaron con reloj controlado. La consulta del rol vigente evita que una sesión mantenga permisos administrativos después de una degradación.')
add('En PS-03, A y B leyeron el mensaje y descargaron bytes idénticos. C no pudo leer, descargar ni eliminar por identificador. En PS-04, B eliminó su copia y recibió 404 al solicitarla directamente, mientras A conservó el contenido. En PS-05, el empleado no administró cuentas; el administrador realizó operaciones autorizadas sin obtener acceso a mensajes ajenos.')
sub('Protección de credenciales: evidencia específica')
table(['Propiedad','Resultado observado en PS-06'],[['Algoritmo','Argon2id, versión 19'],['Parámetros','m=19456 KiB; t=2; p=1'],['Sal','16 bytes; dos cuentas con igual contraseña tuvieron sales distintas'],['Hash','Dos valores distintos; representación PHC persistente'],['Autenticación real','HTTP 200 contra la cuenta persistente; una medición local de {{LOGIN}} s'],['Errores y registros','Validación 422 genérica sin reflejar contraseña; búsqueda de valores conocidos sin coincidencias en almacenamiento, logs y copia restaurada']],[135,360])
add('Estructura redactada del registro: identificador → {salt: oculto, password_hash: $argon2id$v=19$m=19456,t=2,p=1$… , role: employee, active: true}. El archivo se escribe de forma atómica con permisos privados. No se muestran hashes completos ni sales en las evidencias. La medición de un inicio de sesión no es una prueba de rendimiento bajo carga.')
page();title('5. Validación de controles de protección')
sub('Comunicaciones y límites')
add('PS-07 negoció TLS 1.3 en autenticación, servidor y GUI, y rechazó TLS 1.2. Se comprobaron CA desconocida, certificado vencido, nombre incorrecto y HTTP sin protección. Un proxy local alteró un registro TLS y la conexión fue rechazada; esto prueba integridad del canal en el flujo ensayado. Los flujos capturados de ingreso, envío y descarga no mostraron los marcadores sensibles conocidos. No se capturó tráfico de terceros.')
add('PS-09 comprobó bloqueo por cuenta, no extensión y recuperación temporal. PS-10 aceptó exactamente 10000000 bytes acumulados y rechazó un byte adicional sin persistencia parcial. PS-11 lanzó 21 envíos concurrentes: 20 se admitieron y uno se limitó. La prueba unitaria verificó el vencimiento de la ventana fija. Estos controles no constituyen una defensa completa frente a una denegación de servicio distribuida.')
sub('Copias y recuperación')
add('Las copias usan AES-256-GCM con nonce aleatorio y autenticación de integridad. Los archivos privados tienen permisos 0600; la clave no se incluye en el archivo cifrado ni en la entrega. PS-13 rechazó claves ausentes o incorrectas y copias alteradas sin reemplazar datos. La prueba Go adicional confirmó que el error no cambia el almacén activo.')
add('La restauración conjunta de PS-08 recuperó 13 cuentas y 23 mensajes en un directorio nuevo, con adjuntos y permisos idénticos. La edad de la copia fue {{EDAD}} s. La recuperación completa tardó {{RTO}} s e incluyó detención, descifrado, restauración, reinicio y comprobación de cuentas, permisos, sesiones y adjuntos. Cumple el límite de dos horas en esta muestra local; no estima una recuperación de producción a otra escala.')
add('El supervisor opcional controla y detiene sus propios procesos para obtener una copia conjunta consistente, la restaura temporalmente, compara los datos y reinicia los servicios. Comprueba cada 60 s el umbral de 12 h, conserva estado entre reinicios y genera alertas de fallo y antigüedad superior a 24 h. Se verificaron los bordes 43199/43200 s con reloj controlado y un fallo real de clave ausente. El supervisor real también creó copias y revocó sesiones tras reiniciar. Estas pausas de mantenimiento interrumpen brevemente el servicio.')
add('Los datos activos y las copias funcionaron sobre dos imágenes APFS cifradas AES-256 creadas con hdiutil. imageinfo confirmó Encrypted=true en ambas. Las claves quedaron fuera de las imágenes. Son dispositivos virtuales del mismo disco físico: PS-08 conserva el alcance parcial por almacenamiento físico independiente y supervisión real continua de 24 h. No se modificó FileVault.');page();title('6. Pruebas de seguridad y evidencias')
add('<b>Resultado:</b> 13 casos con ejecución local; 8 aprobados, 5 parcialmente validados, 0 no aprobados y 0 totalmente no ejecutados. De 100 subcasos registrados, 95 se ejecutaron y aprobaron, y 5 no se ejecutaron. Una prueba negativa se aprueba cuando la operación prohibida es rechazada.')
table(['Caso','Objeto','Estado','Subcasos: aprobados / no ejecutados'],[[c,R[c]['title'],R[c]['status'],str(sum(s['status']=='Aprobada' for s in R[c]['subcases']))+' / '+str(sum(s['status']=='No ejecutada' for s in R[c]['subcases']))] for c in sorted(R)],[52,204,140,99])
add('Los JSON contienen cada petición o comprobación, su resultado y método. Las capturas E-01 a E-13 se incluyen en el anexo y corresponden al mismo conjunto de resultados. Los valores sensibles se redactaron antes de guardar evidencias. Resultados_Seguridad.csv y el catálogo reproducen los campos de cada caso; Subcasos.csv conserva el detalle de los 100 registros.')
sub('Regresión de las funciones existentes')
add('Compilación y análisis Go aprobados; 20 pruebas Go y detector de carreras; 4 de autenticación; 27 casos de integración; 12 comprobaciones HTTP de interfaz; 15 de navegador; 6 del módulo de evaluación y su comprobación en navegador. Además aprobaron cuatro pruebas de recuperación: aceptación a 24 h, rechazo al superar 24 h, preservación de destino existente y rechazo de clave dentro del destino de copias. Se conservaron los registros completos. Las pruebas sintéticas del evaluador no se presentan como una evaluación humana.')
for start in (0,4,8):
 page();title('6.'+str(start//4+1)+'. Procedimientos y resultados esperados')
 for v in catalog[start:start+4]:
  mark=len(story)
  sub(v['codigo']+' · '+v['titulo'])
  add('<b>'+v['requisito']+' / '+v['control']+' · '+v['tipo']+'.</b> '+v['condiciones'])
  add('<b>Procedimiento:</b> '+v['procedimiento']+' <b>Esperado:</b> '+html.escape(v['esperado']))
  add('<b>Obtenido:</b> '+v['estado']+'. Resultado detallado en E-'+v['codigo'][-2:]+' y su JSON. Los subcasos comprobados no registraron fallos.')
  block=story[mark:];del story[mark:];story.append(KeepTogether(block))
page();title('6.4. Protección de copias y claves')
v=catalog[12]
add('<b>PS-13 · RF-SEC-03, RF-SEC-06 / C-03, C-06 · Mixta.</b> '+v['condiciones'])
add('<b>Procedimiento:</b> '+v['procedimiento']);add('<b>Esperado:</b> '+html.escape(v['esperado']));add('<b>Obtenido:</b> aprobada en el alcance local ensayado. Los nueve subcasos aprobaron; E-13 conserva los resultados. La separación física y la supervisión continua de 24 h se mantienen como alcance no acreditado de PS-08; el supervisor local sí se probó.')
sub('Observaciones sobre las evidencias')
add('Las comprobaciones temporales aceleradas corresponden a PS-09, PS-11 y PS-12 y se identifican en sus registros. Las respuestas HTTP provienen de los servicios reales; no se sustituyeron los servidores por respuestas prefabricadas. El proxy de alteración y los certificados inválidos se usaron exclusivamente dentro del laboratorio.')
add('La búsqueda de secretos revisó patrones de claves privadas y tokens en archivos de texto publicables, además de los valores de prueba conocidos en registros. Su resultado no acredita una auditoría universal de secretos ni de todo el historial remoto. El código contiene únicamente contraseñas ficticias explícitas de laboratorio, que deben cambiarse antes de usar cuentas reales.')
sub('Subcasos sin ejecución completa')
table(['Caso','Alcance que no se acredita'],[['PS-01','Repetición de ingreso desde cada sede física.'],['PS-07','Captura y validación del canal en el enlace real entre sedes.'],['PS-08','Supervisión continua real durante 24 h y copia en disco físico independiente; programación y volúmenes cifrados sí comprobados.'],['PS-09','Intentos alternados desde ambas sedes sobre el mismo contador.'],['PS-11','Envíos desde ambas sedes sobre la misma ventana central.']],[65,430])
page();title('7. Matriz de trazabilidad final')
add('Se mantienen las diez relaciones originales. A = aprobada; P = parcialmente validada. Cada evidencia E-nn corresponde al caso PS-nn y a los archivos PNG y JSON de Evidencias_Seguridad/Seguridad. La matriz CSV conserva las denominaciones completas.')
table(['Riesgo','Requisito','Control','Casos y resultado','Evidencia'],[[row[0],row[1],row[2],'; '.join(c+(' A' if R[c]['status']=='Aprobada' else ' P') for c in row[3].split(', ')),', '.join('E-'+c[-2:] for c in row[3].split(', '))] for row in matrix],[45,80,50,215,105])
add('La asociación de PS-13 con C-03 aporta la comprobación de exclusión de secretos en copias; la demostración directa de Argon2id se encuentra en PS-06. En C-06, la aprobación de integridad criptográfica no elimina el alcance pendiente de almacenamiento físico independiente y observación continua de PS-08.')
page();title('8. Hallazgos, riesgos residuales y recomendaciones')
table(['Hallazgo','Estado y recomendación'],[['Contraseñas y persistencia','Corregido: Argon2id, sal individual, cuentas privadas persistentes y errores sin reflejar credenciales. Mantener revisión de dependencias y permisos.'],['Autorización y sesiones','Validado localmente: participación, copia propia, rol vigente y expiración. Proteger el equipo operador y no compartir credenciales administrativas.'],['TLS','Corregido y probado localmente. Instalar confianza legítima, custodiar claves y comprobar renovación y enlaces reales entre sedes.'],['Recuperación','Copia conjunta programada, alertas, consistencia y recuperación completa comprobadas. Llevar copia y clave a dispositivos físicos separados; verificar supervisión continua y capacidad de almacenamiento.'],['Almacenamiento activo','JSON privado dentro de una imagen APFS cifrada AES-256. El servicio funciona mientras está montada. El cifrado protege la imagen cerrada, no impide acceso al operador autorizado durante el montaje.'],['Disponibilidad','Cuotas y bloqueo reducen abuso básico; no acreditan resistencia a ataques distribuidos. Monitorizar recursos y evitar bloqueos deliberados de titulares.']],[130,365])
sub('Autoevaluación de la rúbrica')
table(['Criterio','Máximo','Estimación fundamentada'],[['Autenticación y autorización','1,5','Evidencia local suficiente: ingreso, rechazo, permisos y sesiones.'],['Controles de protección','1,5','Parcial: controles locales y respaldo supervisado comprobados; quedan sedes físicas, disco externo y supervisión continua.'],['Pruebas y evidencias','2,0','Trece casos documentados con evidencia real; cinco estados parciales declarados.'],['Trazabilidad final','1,5','Diez relaciones completas, sin resultados vacíos.'],['Hallazgos y documentación','1,0','Correcciones, riesgos residuales y recomendaciones específicas.'],['Firmas','0,5','Versión privada: tres firmas manuscritas reproducidas con autorización. Versión pública: imágenes omitidas.']],[155,45,295])
add('No se asigna una nota garantizada. La documentación permite evaluar todos los criterios, pero el cumplimiento total de los controles pendientes no se acredita con una ejecución local. Las firmas reproducidas no son firmas digitales criptográficas.')
page();title('9. Conclusiones')
add('La revisión identificó diferencias concretas frente al diseño: PBKDF2 en lugar de Argon2id, cuentas no persistentes, TLS mínimo 1.2 y copias JSON sin cifrar. Las correcciones se incorporaron al código existente y superaron las pruebas locales y la regresión, conservando las operaciones de correo.')
add('La evidencia de contraseñas ahora muestra el algoritmo, parámetros y estructura de almacenamiento sin divulgar valores sensibles. Los rechazos históricos de credenciales y administración se clasifican correctamente como subcasos aprobados. La trazabilidad reúne todos los riesgos, requisitos y controles originales.')
add('Los resultados sustentan los controles ensayados, no una afirmación de seguridad absoluta. Permanecen la validación entre sedes, la separación física del respaldo y la comprobación continua; el respaldo conjunto y el cifrado activo ya fueron ensayados. El respaldo técnico permite reproducir las pruebas sin modificar la entrega publicada de otras asignaturas.')
title('10. Referencias técnicas')
for t in ['Grupo 9. <i>Fase 1 del Proyecto Integrador de Fundamentos de la Seguridad.</i> Documento original proporcionado; activos y riesgos.', 'Grupo 9. <i>Fase 2 de Seguridad.</i> Documento original, apartados de requisitos, controles, pruebas y matriz de trazabilidad; páginas 1 a 10.', 'Grupo 9. <i>Proyecto integrador, Fase 3 de Seguridad.</i> Documento original; evidencias históricas y matriz, páginas 1 a 13.', 'OWASP Foundation. <i>Password Storage Cheat Sheet.</i> https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html', 'argon2-cffi. <i>API Reference: PasswordHasher.</i> https://argon2-cffi.readthedocs.io/en/stable/api.html', 'Cryptography. <i>Authenticated encryption: AESGCM.</i> https://cryptography.io/en/latest/hazmat/primitives/aead/']:
 add(t)
add('Consulta de las referencias técnicas: 13 de diciembre de 2026. Herramientas de verificación: Go, Python, FastAPI, Chromium/Playwright y ReportLab. Las mediciones y capturas proceden de ejecuciones del código entregado.')
page();title('11. Firmas de los integrantes')
add('Firmas manuscritas reproducidas con autorización expresa de los tres integrantes para la entrega privada. No constituyen firmas digitales criptográficas.' if args.firmas_dir else 'La versión privada para Canvas incorpora las firmas manuscritas autorizadas. Esta versión pública omite sus imágenes para protegerlas.')
names=[('Kevin Almache','Kevin_Almache.png'),('José Martín Fuel','Jose_Martin_Fuel.png'),('Felipe Montenegro','Felipe_Montenegro.png')]
cells=[]
for name,filename in names:
 block=[]
 if args.firmas_dir:
  fp=Path(args.firmas_dir)/filename;im=PI.open(fp);w=145;h=w*im.height/im.width
  block.append(Image(str(fp),width=w,height=h));block.append(Spacer(1,max(0,120-h)))
 else:block.append(Spacer(1,120))
 block.append(p(name,'SmallAcademic'));cells.append(block)
sigtable=Table([cells],colWidths=[165]*3);sigtable.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP')]))
story.append(sigtable)
# Capture originals are preserved. Only blank outer margins are omitted in the PDF layout.
story.append(NextPageTemplate('Landscape'));story.append(PageBreak())
groups=[['PS-01','PS-02'],['PS-03'],['PS-04'],['PS-05'],['PS-06'],['PS-07'],['PS-08'],['PS-09','PS-10'],['PS-11'],['PS-12'],['PS-13']]
for group in groups:
 images=[]
 for code in group:
  source=O/'Evidencias_Seguridad/Seguridad'/f'{code}.png';im=PI.open(source).convert('RGB')
  from PIL import ImageChops
  box=ImageChops.difference(im,PI.new('RGB',im.size,'white')).getbbox()
  if box:im=im.crop((0,0,im.width,min(im.height,box[3]+12)))
  images.append((code,im))
 width=min(742,(478-24*(len(group)-1))/sum(im.height/im.width for _,im in images))
 block=[]
 for code,im in images:
  buf=io.BytesIO();im.save(buf,format='PNG');buf.seek(0)
  block.extend([p('E-'+code[-2:]+' · '+R[code]['title'],'SubAcademic'),Image(buf,width=width,height=width*im.height/im.width),Spacer(1,6)])
 story.append(KeepTogether(block))
# Genuine application screenshots, distinct from the automatic panel.
for filename,label in [('DIRECTA-01-rechazo.png','E-14 · Rechazo visible de credenciales incorrectas'),('DIRECTA-02-ingreso.png','E-15 · Inicio de sesión válido en la interfaz'),('DIRECTA-03-correo.png','E-16 · Mensaje propio consultado desde la interfaz')]:
 fp=O/'Evidencias_Seguridad/Seguridad'/filename;im=PI.open(fp);w=700;h=w*im.height/im.width
 story.append(KeepTogether([p(label,'SubAcademic'),Image(str(fp),width=w,height=h),Spacer(1,10)]))
story.append(NextPageTemplate('Portrait'));story.append(PageBreak());title('E-17. Comprobaciones directas y almacenamiento')
add('Extracto de salida real de terminal, con credenciales y tokens omitidos. Complementa las capturas de la interfaz y los registros del ejecutor; no es una captura de terminal nativa.')
raw=(O/'Evidencias_Seguridad/evidencia-terminal.txt').read_text()
for line in raw.splitlines():
 story.append(Paragraph(html.escape(line),S['SmallAcademic']));story.append(Spacer(1,4))
sub('E-18. Cifrado y supervisor')
add('hdiutil imageinfo confirmó Encrypted=true en las imágenes de datos activos y respaldos. Las dos imágenes se montaron como dispositivos distintos del mismo disco físico. El supervisor real creó una copia inicial, volvió a copiar al detectar 43201 s en su estado persistido y reinició los servicios: la sesión anterior recibió HTTP 401 y la GUI respondió HTTP 200.')
add('Los registros completos están en cifrado-verificado.json y supervisor-resultados.json. El cambio temporal del estado se realizó solo en el laboratorio. No se instaló un servicio global ni se alteró FileVault.')
def footer(canvas,doc):
 canvas.saveState();w,h=canvas._pagesize;canvas.setFont('Times-Roman',9);canvas.drawString(42,22,'UIDE · Fundamentos de la Seguridad · Grupo 9');canvas.drawRightString(w-42,22,str(doc.page));canvas.restoreState()
path=Path(args.salida) if args.salida else O/'Fase4_Seguridad_Grupo9_Sin_Firmas.pdf';doc=BaseDocTemplate(str(path),pagesize=A4,leftMargin=50,rightMargin=50,topMargin=42,bottomMargin=42,title='Fase 4: Validación y documentación de seguridad',author='Kevin Almache; José Martín Fuel; Felipe Montenegro')
doc.addPageTemplates([PageTemplate(id='Portrait',frames=[Frame(50,42,495,A4[1]-84,id='p',leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)],onPage=footer,pagesize=A4),PageTemplate(id='Landscape',frames=[Frame(36,38,770,landscape(A4)[1]-72,id='l',leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)],onPage=footer,pagesize=landscape(A4))]);doc.build(story);print(path)
