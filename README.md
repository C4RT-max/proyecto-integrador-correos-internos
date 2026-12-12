# Correos internos — Fase 4 e interfaz gráfica POO, Grupo 9

Universidad Internacional del Ecuador · Ingeniería en Sistemas · Paralelo 3-B.
José Martín Fuel, Kevin Almache y Felipe Montenegro.

Aplicación cliente-servidor en Go, con interfaz gráfica web local y cliente de consola de diagnóstico, para enviar mensajes internos, consultar bandeja y enviados, leer con estado persistente por destinatario, eliminar únicamente la copia propia, descargar adjuntos y cerrar sesión. No utiliza SMTP ni correo externo.

## Fase 4

[Informe histórico de Fase 4](docs/Fase4_POO_Grupo9.pdf) · [Auditoría y alcance](docs/AUDITORIA_FINAL.md) · [Bitácora](docs/BITACORA_FASE4.md).

Rama de entrega: [fase4-poo](https://github.com/C4RT-max/proyecto-integrador-correos-internos/tree/fase4-poo).

## Arquitectura

Cliente Go → HTTPS → servidor Go → almacenamiento JSON privado y respaldo. El cliente envía la contraseña exclusivamente a FastAPI mediante HTTPS. Recibe un token opaco y lo mantiene en memoria; Go consulta su validez en FastAPI antes de autorizar cada operación. App compone ConsoleUI y utiliza APIClient; no compone Handler del servidor. MailService depende de las interfaces MailRepository, Authorizer y Directory. Store implementa persistencia atómica, lectura por destinatario y ocultación independiente.

[Arquitectura](docs/arquitectura.png) · [Clases cliente](docs/clases-cliente.png) · [Clases servidor](docs/clases-servidor.png) · [Contratos](docs/clases-contratos.png) · [Secuencia login](docs/secuencia-login.png) · [Secuencia consulta](docs/secuencia-consulta.png). Los archivos `.drawio` homónimos son editables. Los miembros privados se resumen; el reloj privado de MailService permite pruebas deterministas sin alterar su interfaz pública.

El servicio `auth-demo` es FastAPI de demostración. No se encontró un servicio original distinto en las ramas e historial accesibles de este repositorio y del de Kevin. Contrato: POST `/auth/login`, `/auth/validate`, `/auth/exists`, `/auth/logout`; administración demo: POST `/auth/admin/users`, DELETE `/auth/admin/users/{user_id}`. El demo mantiene usuarios, sesiones y bloqueos en memoria; no es autenticación persistente de producción.

## Requisitos e instalación desde un clon limpio

Go 1.23 o superior, Python 3.10 o superior con venv/pip, OpenSSL, Git y Bash. macOS/Linux; Windows mediante WSL con `stty`. Se necesita Internet para instalar las dependencias Python. Validación registrada en macOS.

```bash
git clone --branch fase4-poo --single-branch https://github.com/C4RT-max/proyecto-integrador-correos-internos.git
cd proyecto-integrador-correos-internos
bash scripts/setup.sh
```

El instalador crea `.venv`, instala dependencias, copia `.env.example` a `.env` si no existe y genera certificados locales. No sobrescribe una configuración existente. Abrir tres terminales en la raíz del clon:

```bash
# Terminal 1
bash scripts/auth.sh
# Terminal 2
bash scripts/server.sh
# Terminal 3
bash scripts/gui.sh
```

Abra `http://127.0.0.1:8080` para usar la interfaz. La consola sigue disponible como diagnóstico mediante `bash scripts/client.sh`; su menú ofrece las mismas operaciones. Los ID aparecen al enviar/listar. Adjuntos: máximo total 10.000.000 bytes. La consola guarda las descargas en `app-go/` sin sobrescribir archivos; la interfaz web usa la carpeta de descargas del navegador. Probar con datos ficticios y no incluir las descargas en Git.

## Configuración

Los scripts cargan `.env` desde la raíz; las rutas del servidor y cliente Go se resuelven desde `app-go/`.

| Variable | Ejemplo / finalidad |
|---|---|
| GUI_LISTEN | `127.0.0.1:8080`, interfaz únicamente en loopback |
| MAIL_LISTEN | `0.0.0.0:8443`, escucha Go |
| MAIL_URL | `https://127.0.0.1:8443`, URL Go |
| AUTH_URL | `https://127.0.0.1:9443`, URL FastAPI |
| MAIL_DATA | `../runtime/mail.json`, almacén privado |
| TLS_CERT / TLS_KEY | `../runtime/tls/server.crt` / `../runtime/tls/server.key` |
| TLS_CA | `../runtime/tls/server.crt`, certificado público confiable |
| AUTH_LISTEN_HOST / AUTH_LISTEN_PORT | `0.0.0.0` / `9443` |
| AUTH_TLS_CERT / AUTH_TLS_KEY | `runtime/tls/server.crt` / `runtime/tls/server.key`, desde raíz |
| DEMO_PASSWORD_MARTIN / KEVIN / FELIPE / ADMIN | Cuatro variables con prefijo `DEMO_PASSWORD_`; reemplazan las claves ficticias del script |

No desactivar TLS ni compartir `server.key`, `.env` o `mail.json`. `runtime/` y `.env` están excluidos de Git. Se conserva la CA pública únicamente en los equipos autorizados. No exponer el laboratorio a Internet.

## Usuarios ficticios de prueba

| Usuario | Contraseña ficticia | Rol |
|---|---|---|
| martin@interna | Demo-martin-2026! | empleado |
| kevin@interna | Demo-kevin-2026! | empleado |
| felipe@interna | Demo-felipe-2026! | empleado |
| admin@interna | Demo-admin-2026! | administrador |

No reutilizar estas contraseñas. FastAPI deriva hashes PBKDF2-HMAC-SHA256 con 600.000 iteraciones. Cinco fallos bloquean esa cuenta por 900 s; sesión: 1.800 s sin actividad o 28.800 s totales. El límite Go es 20 envíos por usuario en 60 s. Los contadores se reinician al reiniciar sus servicios. Admin no puede leer mensajes ajenos. Respaldo/restauración: POST `/admin/backup` y `/admin/restore`, Bearer admin; la restauración reemplaza datos actuales. Go revisa cada hora y renueva respaldos a partir de 23 horas. Usar solo datos de laboratorio.

## Ejecución entre dos computadoras físicas

La configuración siguiente permite conectar dos computadoras de una LAN autorizada.

1. Clonar la rama en ambos equipos con el comando anterior. Instalar los requisitos; ejecutar `bash scripts/setup.sh` solo en el servidor. Obtener IP LAN: `ipconfig getifaddr en0` en macOS Wi-Fi, `ip -4 addr` en Linux o `ipconfig` en Windows. Usar una LAN autorizada común.
2. En el servidor, sustituir `192.168.1.50` por su IP real y ejecutar `bash scripts/cert.sh 192.168.1.50`. En `.env`, establecer `MAIL_URL=https://192.168.1.50:8443`, `AUTH_URL=https://192.168.1.50:9443`, `MAIL_LISTEN=0.0.0.0:8443` y `AUTH_LISTEN_HOST=0.0.0.0`. Conservar las otras rutas del ejemplo. Ejecutar auth.sh y server.sh en terminales separadas. Permitir TCP 8443 y 9443 únicamente desde la LAN en el firewall.
3. En el cliente: `mkdir -p runtime/tls` y `cp .env.example .env`. Copiar solo `runtime/tls/server.crt` desde el servidor a esa misma ruta. Comparar en ambos equipos `openssl x509 -in runtime/tls/server.crt -noout -fingerprint -sha256` por un canal confiable. Configurar en su `.env` ambas URL con la IP real del servidor y conservar `TLS_CA=../runtime/tls/server.crt`. No generar otro certificado en el cliente ni copiar la clave privada.
4. Desde la raíz del cliente: `curl --cacert runtime/tls/server.crt https://192.168.1.50:9443/health` y el mismo comando con puerto 8443. Ambos deben responder `status: ok`. Si fallan, revisar IP, conectividad, firewall, servicios y SAN del certificado. No usar `-k`.
5. Ejecutar `bash scripts/gui.sh` en el equipo cliente y abrir su dirección loopback. Si se necesita otra sesión, usar una segunda instancia en un puerto loopback distinto. Iniciar como martin en uno y kevin en otro. Enviar con adjunto; consultar enviados, bandeja, leer, descargar, borrar la copia del destinatario y comprobar que la copia del remitente sigue disponible. Reiniciar solo Go y comprobar que lectura y ocultación persisten. Cerrar sesiones.
6. Capturar el navegador y las terminales con la IP de cada equipo visible y los resultados. No capturar claves ni tokens. Guardar evidencias en `docs/evidencias/dos-equipos/` y actualizar el informe con fecha, equipos y resultados reales.

## Pruebas reproducibles

Desde la raíz del clon ya instalado:

```bash
cd app-go
go build ./...
go vet ./...
go test -count=1 -v ./...
go test -race -count=1 ./...
cd ..
.venv/bin/python scripts/test_auth.py
.venv/bin/python scripts/integration.py
```

Integración: 27 casos CP-01 a CP-27, procesos reales, almacenamiento temporal y TLS verificado; necesita libres los puertos locales 18443, 19443, 18444 y 19444. Evidencias de cierre: `docs/evidencias/cierre-2026-12-11/`; la carpeta `revision-interfaz-2026-12-11/` conserva el ensayo anterior y sus 19 capturas de GUI. CP-25 mide 30 consultas y CP-27 cinco repeticiones de cada operación principal, umbral 2.000 ms. El cliente Go real recorre todas sus operaciones, incluida descarga, recuperación de entradas inválidas y cierre. Los ensayos de reloj controlado prueban fronteras de 900/1.800/28.800/60 s sin esperar esos intervalos reales. CP-21 simula antigüedad del archivo y prueba restauración real.

`trafico-tls.bin` contiene bytes cifrados reales de un retransmisor TCP local usado por el cliente Go. No es un pcap, no contiene claves de descifrado y no acredita dos equipos. La comprobación confirma ausencia de los textos de prueba en claro y rechazo de CA no confiable. CP-22 automatizado no sustituye una evaluación humana de usabilidad/accesibilidad.

## Estructura

```text
app-go/cmd/             arranque de mail-client, mail-server y mail-gui
app-go/internal/        client, ui, gui, handler, session, authclient,
                       mail, domain, repository, config, transport
auth-demo/             FastAPI auxiliar y dependencias
scripts/               instalación, ejecución, pruebas y generación del informe
docs/                  PDF de las fases e interfaz, diagramas y evidencias
pkt-topology/          topología histórica de Redes
runtime/               datos y certificados locales, fuera de Git
```

## Historial, integrantes y contribuciones

El historial registra a `elskibidikevinxd` en documentación, requisitos y topología hasta `2fbb0c6`, y a `C4RT-max` en la publicación de Fase 4, incluida `fe40343` (lectura persistente). La interfaz, sus pruebas y la instrumentación de evaluación se integran con `C4RT-max` en el commit técnico `86b18239859a161e4566675fa59606cb6c8360f7`, con apoyo de Codex declarado en créditos. No se atribuyen a otras cuentas los cambios de esta revisión.

## Licencia y créditos

[Licencia MIT](LICENSE). Se mantienen los derechos y créditos históricos y las licencias de dependencias (Go, FastAPI, Uvicorn, ReportLab y Pillow para generar el informe). Se utilizó ChatGPT y Codex como apoyo en revisión técnica, correcciones, documentación y ejecución de pruebas.

## Fases anteriores

[Fase 1 (PDF)](docs/correcciones-fases-1-2/FASE_1.pdf) · [Fase 2 POO original](docs/Fase2_POO_Grupo9.pdf) · [Fase 3 POO original](docs/Fase3_POO_Grupo9.pdf) · [Fase 2 Redes](docs/Redes_informe_fase_2.pdf) · [Topología](pkt-topology/Diagrama_pkt.png). Se restauraron los PDF POO históricos originales con sus declaraciones y créditos. Las observaciones anteriores se cotejaron con los PDF originales.

## Interfaz gráfica

[Informe de interfaz gráfica y correcciones](docs/Interfaz_POO_Grupo9.pdf) · [Correcciones de Fases 1 y 2](docs/correcciones-fases-1-2/Correcciones_Fases1_2.pdf) · [Protocolo de evaluación y capturas](docs/PROTOCOLO_INTERFAZ.md).

La nueva aplicación `app-go/cmd/mail-gui` sirve HTML y CSS desde `internal/gui`, usando la biblioteca estándar de Go (`net/http`, `html/template`, `embed`). Reutiliza `client.APIClient` y `authclient.AuthClient`; no accede al almacén ni duplica las reglas de negocio. Conserva la consola como alternativa de diagnóstico, no como requisito de uso. La sesión es única por proceso local y el token solo está en memoria. Utilice un proceso por usuario/equipo. El navegador se conecta únicamente a loopback; la contraseña se envía desde ese proceso a FastAPI por HTTPS, nunca al servidor de correo. No exponga la interfaz local a la LAN ni a Internet.

### Ejecutar

1. En el servidor, seguir la instalación anterior y arrancar `bash scripts/auth.sh` y `bash scripts/server.sh`.
2. En el equipo cliente, seguir los pasos 1–4 de «Ejecución entre dos computadoras físicas» para copiar el certificado público y configurar las URL HTTPS reales. En el archivo `.env` del cliente añadir `GUI_LISTEN=127.0.0.1:8080` (si el puerto está ocupado, elegir otro puerto libre). En un ensayo local, ambas URL pueden permanecer en 127.0.0.1.
3. Desde la raíz del cliente ejecutar `bash scripts/gui.sh`. Abrir en el navegador `http://127.0.0.1:8080` (o el valor exacto configurado). No abrir la interfaz por la IP LAN: el proceso local de Go es el cliente y se comunica con el servidor remoto por HTTPS.
4. Iniciar sesión con un usuario ficticio de la tabla anterior. Enviar, Bandeja de entrada, Enviados, Leer mensaje, Eliminar copia y Cerrar sesión están en la interfaz; desde Leer mensaje se descargan adjuntos. Cerrar sesión antes de cambiar de usuario. Ctrl+C detiene la interfaz.

### Pruebas de interfaz

```bash
cd app-go && go build ./... && go vet ./... && go test -race -count=1 ./...
cd ..
.venv/bin/python -m pip install -r scripts/requirements-gui-test.txt
.venv/bin/python scripts/test_gui_http.py
.venv/bin/python -m playwright install chromium
.venv/bin/python scripts/test_gui.py
```

La prueba HTTP usa servicios reales locales y analiza las respuestas HTML de los formularios; la de Playwright usa un navegador real y genera capturas locales. Requieren puertos 28080, 28443 y 29443 libres. El cierre repitió 12 casos HTTP y 15 casos con Chromium real; sus capturas están en `docs/evidencias/cierre-2026-12-11/regresion/navegador/`. Las 19 imágenes anteriores permanecen intactas en `docs/evidencias/revision-interfaz-2026-12-11/navegador/`. Se corrigió el rechazo de formularios del navegador conservando Host/Origin/CSRF. Se recorrieron las operaciones con teclado y se verificó ampliación de contenido mediante CSS al 200 %. El zoom comprobado es de contenido; no es zoom nativo del navegador. Si se utiliza Chromium instalado, se puede indicar `CHROMIUM_PATH` con su ruta. Las capturas no muestran claves ni tokens; la imagen adicional comprueba el campo de contraseña enmascarado.

Créditos nuevos: biblioteca estándar de Go, HTML/CSS; Requests, Beautiful Soup y Playwright únicamente para pruebas; Chromium para comprobar la interfaz; ReportLab y Pillow para el nuevo informe y su inspección; pypdf para verificación. Mistune y WeasyPrint se emplearon en las conversiones anteriores incluidas en el kit. ChatGPT apoyó la implementación de interfaz, pruebas y documentación.

## Cambios de interfaz (11 de diciembre de 2026)

La revisión conserva el historial de `fase4-poo` a partir de `2b4b6e5` e incorpora la interfaz, su evaluación automatizada y el cierre de evidencias.


- La política `Referrer-Policy: same-origin` permite los formularios legítimos de Chromium. Los orígenes ajenos y `null`, Host incorrecto y CSRF inválido se rechazan.
- Las tablas tienen un ancho legible y una región desplazable con foco de teclado; un fallo de servidor ya no se presenta simultáneamente como un buzón vacío.
- El instalador rechaza Python anterior a 3.10. Puede seleccionarse el ejecutable con `PYTHON_BIN=/ruta/python3 bash scripts/setup.sh`.
- Las pruebas nuevas escriben en su propia carpeta; `EVIDENCE_DIR` permite elegir otra ubicación sin alterar evidencia histórica.

[Diagrama de GUI editable](docs/arquitectura-gui.drawio) · [Bitácora técnica y grupal](docs/BITACORA_INTERFAZ.md).

## Evaluación automatizada, separada del correo normal

Instalar primero las dependencias mediante `scripts/setup.sh`. Desde la raíz:

```bash
# Ensayo de instrumentación, sin participantes reales:
.venv/bin/python scripts/evaluation_lab.py --simulation
# Solo si se decide realizar un estudio con participantes reales:
.venv/bin/python scripts/evaluation_lab.py
```

Abrir `http://127.0.0.1:38081`. El enlace abre el correo aislado en `127.0.0.1:38080`. Los servicios temporales usan HTTPS en 38443 y 39443; no leen `.env` ni el almacén normal. La ejecución crea tres cuentas ficticias (`p1@interna`, `p2@interna`, `p3@interna`), clave de laboratorio `Laboratorio-2026!`, y un mensaje «Bienvenida» por persona. Usar una cuenta por participante. Ctrl+C detiene los procesos y elimina los datos temporales del correo.

El asistente solicita consentimiento y confirmación previa de criterios y muestra una tarea a la vez. El tiempo lo mide el servidor desde «Iniciar cronómetro» hasta «Terminé» o «Desistir»; la valoración posterior no cuenta. La persona escoge facilidad 1–5. Un observador valida éxito, ayuda y conteos por tipo (navegación, datos, interpretación, bloqueo de teclado, técnico); no se confunden solicitudes HTTP normales con errores. Los comentarios no deben contener datos personales. No se graban teclas, claves ni contenido de mensajes.

Los resultados se guardan tras cada observación en `runtime/evaluation/real/` o `runtime/evaluation/simulation/`, separados y excluidos de Git. El asistente exporta CSV/JSON con tasa sin ayuda, medianas, errores y desglose por tarea. La conclusión compara solo la primera ronda; una repetición conserva los datos previos. Rondas 2 y siguientes requieren una medición inicial y un hallazgo documentado. Si una tarea falla, registrar el fallo y restablecer las condiciones de la tarea siguiente sin atribuir éxito a la anterior. Reiniciar crea un estudio nuevo; no reanuda el cronómetro de una tarea interrumpida. Los registros ya guardados permanecen en disco.

Pruebas sintéticas reproducibles:

```bash
.venv/bin/python scripts/test_evaluation.py
.venv/bin/python scripts/test_evaluation_browser.py
```

Necesitan las dependencias de `scripts/requirements-gui-test.txt` y Chromium. La segunda prueba lanza y cierra su propio laboratorio. Los archivos publicados bajo `docs/evidencias/revision-interfaz-2026-12-11/simulacion/` están rotulados «SIMULACIÓN — NO EVIDENCIA» y no son una evaluación de usuarios.

## Reproducir el informe

```bash
.venv/bin/python -m pip install -r scripts/requirements-report.txt
.venv/bin/python scripts/generate_gui_report.py
```

El generador toma los resultados de la carpeta de evidencias y el identificador del commit técnico de `docs/CONTROL_ENTREGA.json`. No modifica los PDF históricos ni los anexos de correcciones recibidos. Antes de publicar, repetir pruebas, revisar todas las páginas y actualizar `INTEGRIDAD_REVISION.sha256` con `scripts/check_delivery.py --write`.

Para ejecutar toda la regresión con registros separados: `bash scripts/verify.sh`. Instalar previamente los requisitos de pruebas y Chromium indicados arriba. `EVIDENCE_ROOT` permite seleccionar la carpeta de salida; se detiene y devuelve error si falla una comprobación. No lanzar dos suites al mismo tiempo porque comparten puertos de laboratorio.

Los manifiestos `INTEGRIDAD_ORIGINALES.sha256` y `docs/INTEGRIDAD_FASE4_HISTORICA.sha256` se conservan como fotografías de versiones anteriores; no validan el árbol de trabajo actual (sus archivos evolucionaron en commits históricos). El manifiesto vigente es `INTEGRIDAD_REVISION.sha256`. `integridad-protegidos.json` acredita igualdad con el kit de los PDF históricos, licencia, configuración histórica, topología y anexos recibidos.

## Capturas reproducibles de los 27 casos

```bash
.venv/bin/python scripts/capture_integration.py --output runtime/capturas-nuevas
```

El ejecutor inicia servicios reales aislados y abre un panel de navegador local. Después de cada comprobación, el panel recibe su resultado y el ejecutor espera a que Playwright tome la captura antes de continuar. No se cargan resultados de ensayos anteriores. Produce CP-01.png a CP-27.png, registros y un índice JSON con SHA-256 de cada imagen. Requiere Chromium y los puertos de integración, además de 38082 para el panel. No se ejecuta a la vez que otra suite.

Las 27 capturas de cierre se encuentran en `docs/evidencias/cierre-2026-12-11/cp-capturas/` y se identifican en el anexo B del informe. [Guía para repetir y entregar capturas](docs/CAPTURAS.md).

## Alcance de aceptación

La validación corresponde a una Mac y FastAPI de demostración. No se realizó la demostración LAN. El intercambio escrito de José Martín Fuel, Kevin Almache y Felipe Montenegro está incorporado a la bitácora grupal, con sus observaciones, respuestas y compromisos. La evaluación con tres participantes externos registró 21/21 tareas completadas, 17/21 sin ayuda y mediana de facilidad de 4/5. Las mejoras posteriores están verificadas técnicamente, sin segunda evaluación humana. La publicación actual se realiza con C4RT-max. Las contribuciones posteriores se incorporarán con su autoría real, sin modificar el historial.

## Resultados de usabilidad y mejoras

[Evaluación con tres participantes externos](docs/EVALUACION_USABILIDAD.md): registros individuales, cuestionarios, estadísticas y comparación con RNF-05. Los datos humanos proporcionados por el equipo se mantienen separados de las simulaciones del instrumento. Se simplificó el nombre «Eliminar mensaje», se aclaró el alcance de la eliminación, se añadieron ayudas al formulario de envío y se aumentaron textos secundarios de 14 a 16 px. Las 47 capturas anteriores se conservan; las nuevas figuras 48–50 muestran la interfaz corregida.

Recalcular resultados: `python3 scripts/summarize_usability.py`. Regenerar el informe con las dependencias de `scripts/requirements-report.txt`: `python3 scripts/generate_gui_report.py`. Evidencias de la regresión posterior: `docs/evidencias/usabilidad-2026-12-12/regresion/`.
