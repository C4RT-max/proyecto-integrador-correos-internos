# Correos internos — Fase 4 POO, Grupo 9

Universidad Internacional del Ecuador · Ingeniería en Sistemas · Paralelo 3-B.
José Martín Fuel, Kevin Almache y Felipe Montenegro.

Aplicación de consola en Go para enviar mensajes internos, consultar bandeja y enviados, leer con estado persistente por destinatario, eliminar únicamente la copia propia, descargar adjuntos y cerrar sesión. No utiliza SMTP ni correo externo.

## Fase 4

[PDF definitivo para Canvas](docs/Fase4_POO_Grupo9.pdf) · [Auditoría y alcance](docs/AUDITORIA_FINAL.md) · [Bitácora](docs/BITACORA_FASE4.md).

Rama de entrega: [fase4-poo](https://github.com/C4RT-max/proyecto-integrador-correos-internos/tree/fase4-poo). Las pruebas se realizan en una computadora; la demostración entre dos equipos físicos y la evaluación de usabilidad con personas requieren participación del grupo.

## Arquitectura

Cliente Go → HTTPS → servidor Go → almacenamiento JSON privado y respaldo. El cliente envía la contraseña exclusivamente a FastAPI mediante HTTPS. Recibe un token opaco y lo mantiene en memoria; Go consulta su validez en FastAPI antes de autorizar cada operación. App compone ConsoleUI y utiliza APIClient; no compone Handler del servidor. MailService depende de las interfaces MailRepository, Authorizer y Directory. Store implementa persistencia atómica, lectura por destinatario y ocultación independiente.

[Arquitectura](docs/arquitectura.png) · [Clases cliente](docs/clases-cliente.png) · [Clases servidor](docs/clases-servidor.png) · [Contratos](docs/clases-contratos.png) · [Secuencia login](docs/secuencia-login.png) · [Secuencia consulta](docs/secuencia-consulta.png). Los archivos `.drawio` homónimos son editables. Los miembros privados se resumen; el reloj privado de MailService permite pruebas deterministas sin alterar su interfaz pública.

El servicio `auth-demo` es FastAPI de demostración. No se encontró un servicio original distinto en las ramas e historial accesibles de este repositorio y del de Kevin. Contrato: POST `/auth/login`, `/auth/validate`, `/auth/exists`, `/auth/logout`; administración demo: POST `/auth/admin/users`, DELETE `/auth/admin/users/{user_id}`. El demo mantiene usuarios, sesiones y bloqueos en memoria; no es autenticación persistente de producción.

## Requisitos e instalación desde un clon limpio

Go 1.23 o superior, Python 3.10 o superior con venv/pip, OpenSSL, Git y Bash. macOS/Linux; Windows mediante WSL con `stty`. Se necesita Internet para instalar las dependencias Python. Validación realizada en macOS; no se afirma validación en otros sistemas.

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
bash scripts/client.sh
```

En el menú: 1 Bandeja, 2 Enviados, 3 Leer, 4 Enviar, 5 Eliminar copia, 6 Descargar, 7 Cerrar sesión, 0 Salir. Los ID aparecen al enviar/listar. Adjuntos: máximo total 10.000.000 bytes. Las descargas se guardan en `app-go/` y no sobrescriben un archivo existente. Probar con datos ficticios y no incluir las descargas en Git.

## Configuración

Los scripts cargan `.env` desde la raíz; las rutas del servidor y cliente Go se resuelven desde `app-go/`.

| Variable | Ejemplo / finalidad |
|---|---|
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

Esta prueba aún requiere dos equipos y capturas auténticas. Localhost y los procesos separados del ensayo automatizado no satisfacen ese requisito.

1. Clonar la rama en ambos equipos con el comando anterior. Instalar los requisitos; ejecutar `bash scripts/setup.sh` solo en el servidor. Obtener IP LAN: `ipconfig getifaddr en0` en macOS Wi-Fi, `ip -4 addr` en Linux o `ipconfig` en Windows. Usar una LAN autorizada común.
2. En el servidor, sustituir `192.168.1.50` por su IP real y ejecutar `bash scripts/cert.sh 192.168.1.50`. En `.env`, establecer `MAIL_URL=https://192.168.1.50:8443`, `AUTH_URL=https://192.168.1.50:9443`, `MAIL_LISTEN=0.0.0.0:8443` y `AUTH_LISTEN_HOST=0.0.0.0`. Conservar las otras rutas del ejemplo. Ejecutar auth.sh y server.sh en terminales separadas. Permitir TCP 8443 y 9443 únicamente desde la LAN en el firewall.
3. En el cliente: `mkdir -p runtime/tls` y `cp .env.example .env`. Copiar solo `runtime/tls/server.crt` desde el servidor a esa misma ruta. Comparar en ambos equipos `openssl x509 -in runtime/tls/server.crt -noout -fingerprint -sha256` por un canal confiable. Configurar en su `.env` ambas URL con la IP real del servidor y conservar `TLS_CA=../runtime/tls/server.crt`. No generar otro certificado en el cliente ni copiar la clave privada.
4. Desde la raíz del cliente: `curl --cacert runtime/tls/server.crt https://192.168.1.50:9443/health` y el mismo comando con puerto 8443. Ambos deben responder `status: ok`. Si fallan, revisar IP, conectividad, firewall, servicios y SAN del certificado. No usar `-k`.
5. Ejecutar `bash scripts/client.sh` en ambos equipos. Iniciar como martin en uno y kevin en otro. Enviar con adjunto; consultar enviados, bandeja, leer, descargar, borrar la copia del destinatario y comprobar que la copia del remitente sigue disponible. Reiniciar solo Go y comprobar que lectura y ocultación persisten. Cerrar sesiones.
6. Capturar realmente las terminales con la IP de cada equipo visible y los resultados. No capturar claves ni tokens. Guardar evidencias en `docs/evidencias/dos-equipos/` y actualizar el informe con fecha, equipos y resultados reales.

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

Integración: 27 casos CP-01 a CP-27, procesos reales, almacenamiento temporal y TLS verificado; necesita libres los puertos locales 18443, 19443, 18444 y 19444. Evidencias vigentes: `docs/evidencias/validacion-macos-final/`. CP-25 mide 30 consultas y CP-27 cinco repeticiones de cada operación principal, umbral 2.000 ms. El cliente Go real recorre todas sus operaciones, incluida descarga, recuperación de entradas inválidas y cierre. Los ensayos de reloj controlado prueban fronteras de 900/1.800/28.800/60 s sin esperar esos intervalos reales. CP-21 simula antigüedad del archivo y prueba restauración real.

`trafico-tls.bin` contiene bytes cifrados reales de un retransmisor TCP local usado por el cliente Go. No es un pcap, no contiene claves de descifrado y no acredita dos equipos. La comprobación confirma ausencia de los textos de prueba en claro y rechazo de CA no confiable. CP-22 automatizado no sustituye una evaluación humana de usabilidad/accesibilidad.

## Estructura

```text
app-go/cmd/             arranque de mail-client y mail-server
app-go/internal/        client, ui, handler, session, authclient,
                       mail, domain, repository, config, transport
auth-demo/             FastAPI auxiliar y dependencias
scripts/               instalación, ejecución, pruebas y generación del informe
docs/                  PDF históricos, PDF Fase 4, diagramas y evidencias
pkt-topology/          topología histórica de Redes
runtime/               datos y certificados locales, fuera de Git
```

## Historial, integrantes y contribuciones

El historial original se conserva. Kevin figura como `elskibidikevinxd` en commits de documentación, requisitos y topología hasta `2fbb0c6`; `C4RT-max` figura en Fase 1 y en la publicación de Fase 4, incluida `fe40343`, que incorpora lectura persistente. Las cuentas son evidencia del autor registrado en Git, no una demostración de autoría individual de cada línea. No se encontró un autor Git identificable como Felipe Montenegro. Su participación y la conversación grupal deben acreditarse con evidencia real; no se fabrican commits ni coautores. Los tres integrantes figuran en los informes del proyecto.

## Licencia y créditos

[Licencia MIT](LICENSE). Se mantienen los derechos y créditos históricos y las licencias de dependencias (Go, FastAPI, Uvicorn, ReportLab y Pillow para generar el informe). Se utilizó ChatGPT y Codex como apoyo en revisión técnica, correcciones, documentación y ejecución de pruebas. Los integrantes deben revisar, comprender y defender la entrega; el uso de herramientas no acredita contribuciones humanas que no consten en el historial.

## Fases anteriores

[Fase 1](docs/FASE_1.md) · [Fase 2 POO original](docs/Fase2_POO_Grupo9.pdf) · [Fase 3 POO original](docs/Fase3_POO_Grupo9.pdf) · [Fase 2 Redes](docs/Redes_informe_fase_2.pdf) · [Topología](pkt-topology/Diagrama_pkt.png). Se restauraron los PDF POO históricos originales con sus declaraciones y créditos. El grupo dispone únicamente del comentario directo de Canvas de Fase 3; las observaciones recogidas en documentos anteriores son antecedentes documentales.
