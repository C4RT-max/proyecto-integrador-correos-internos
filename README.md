# Revisión de código Fase 4 — Grupo 9

Esta copia local corrige el proyecto ejecutable. Consulte [CAMBIOS_REVISION.md](CAMBIOS_REVISION.md) para ver resultados nuevos, requisitos cotejados y limitaciones. Los PDF históricos, topología y evidencias anteriores se conservan sin cambios. El informe de Fase 4 está actualizado. Esta revisión no está publicada en GitHub.

Inicio rápido (macOS/Linux/WSL): `bash scripts/setup.sh`; luego abra tres terminales y ejecute `bash scripts/auth.sh`, `bash scripts/server.sh` y `bash scripts/client.sh`, respectivamente. Las instrucciones de Fase 4 también se encuentran más abajo.

## Fase 1

# Correos internos entre dos sedes

Proyecto integrador de tercer nivel de Ingeniería en Sistemas de Información.
Periodo académico: septiembre de 2026 a enero de 2027.

## Descripción

Una empresa de soluciones tecnológicas abrió una segunda sede y necesita comunicación institucional entre ambas. Seleccionamos un sistema de correos internos con bandeja de entrada, enviados, lectura y eliminación de mensajes entre usuarios registrados, sin correo externo ni SMTP.

El proyecto completo integrará una aplicación cliente-servidor en Go, autenticación FastAPI y una red con OpenWrt, VLAN y OSPF. Este apartado conserva el contexto histórico de Fase 1; la ejecución vigente se documenta en Fase 4.

## Entregables de fase 1

1. [Documento de contexto y selección del sistema](docs/FASE_1.md).
2. [Matriz de actores, roles y responsabilidades](docs/MATRIZ_ACTORES_ROLES.md).
3. [Contrato de comunicación del equipo](docs/CONTRATO_COMUNICACION.md).
4. Repositorio Git con este README y [licencia MIT](LICENSE).
5. Video breve de presentación y distribución de responsabilidades, actualmente en elaboración por el equipo. [Guion de apoyo](docs/GUION_VIDEO.md).

La [declaración de integridad y licenciamiento](docs/INTEGRIDAD_Y_LICENCIA.md) y el [estado de entrega](docs/ENTREGA.md) complementan estos archivos.

## Equipo

| Integrante | Responsabilidad principal |
| --- | --- |
| Jose Martin Fuel | Contexto, selección del sistema y coordinación de software |
| Kevin Almache | Matriz de actores, organización de infraestructura y repositorio |
| Felipe Montenegro | Contrato de comunicación, integridad, seguridad y edición del video |

Los tres integrantes confirman esta distribución. Cada responsable revisará su tarea para comprobar que el documento esté correcto y tenga coherencia. Las decisiones se tomarán entre los tres.

## Repositorio y documentación

[Repositorio público en GitHub](https://github.com/C4RT-max/proyecto-integrador-correos-internos).

La carpeta docs sirve como respaldo organizado de la documentación del proyecto, siguiendo los entregables de fase 1 de la consigna. Contiene documentos separados para contexto, matriz y contrato, además del guion, la declaración de integridad y el estado de entrega.

Para consultar los documentos no hace falta instalar software. No hay aplicación implementada ni pruebas ejecutables en esta fase. La instalación, configuración y ejecución se documentarán cuando correspondan.

## Licencia y créditos

MIT es la licencia preliminar elegida para las aportaciones propias. Las licencias y derechos de terceros se mantienen.

Fuente académica: “PROYECTO INTEGRADOR – TERCER NIVEL”, apartados 1 a 5 y apartado 6, fase 1.


## Fase 2 POO

Aqui se presentaran los archivos entregables de la materia de PROGRAMACION ORIENTADA A OBJETOS

[Ver documento en PDF de la Fase 2](./docs/Fase2_POO_Grupo9.pdf)

# Fase 2 Redes

Aqui se presentaran los archivos entregables de la materia de TECNOLOGIA DE COMUNICACION DE INFORMACION EN RED

1. [Ver documento en PDF de la Fase 2](./docs/Redes_informe_fase_2.pdf)
2. [Ver tabla preliminar](./docs/Preliminary_test_matrix_redes.md)
3. [Ver tabla de vlan's](./docs/tabla_vlans.md)
4. [Ver tabla de cronograma](./docs/updated_schedule.md)
5. [Ver diagrama](./pkt-topology/Diagrama_pkt.png) 
6. [Descargar archivo pkt](./pkt-topology/archivo_pocket_tracer_terminado_proyecto.pkt)


---

# Fase 4 POO: implementación y revisión

Universidad Internacional del Ecuador · Grupo 9 · Paralelo 3-B.
Integrantes: José Martín Fuel, Kevin Almache y Felipe Montenegro.
Repositorio base: https://github.com/elskibidikevinxd/proyecto-integrador-correos

> Esta rama incorpora Fase 4 sobre la versión de Kevin del 4 de noviembre (2fbb0c6), conservando sus archivos e historial. La relación histórica es inversa: el repositorio de Kevin es un fork de este repositorio. Ver [estado e integración](ESTADO_FASE4.md).

## Fase 4

[Informe de implementación y resultados](docs/Fase4_POO_Grupo9.pdf) · [Fase 3 original](docs/Fase3_POO_Grupo9.pdf) · [Diagramas editables](docs/).

La aplicación de consola en Go permite inicio/cierre de sesión, bandeja, enviados, envío, lectura con estado persistente por destinatario, descarga de adjuntos y eliminación de la copia propia. No utiliza SMTP ni correo externo. El cliente inicia sesión directamente en FastAPI por HTTPS; Go valida cada token en FastAPI antes de entregar datos. El servidor es el único que accede al archivo privado JSON y sus respaldos. La elección de JSON es una implementación local de la persistencia privada definida en Fase 3; el PDF POO de Fase 2 no especifica un motor en su tabla de requisitos. El servicio FastAPI incluido es de demostración independiente: verificar los contratos contra el servicio oficial del equipo antes de integrar.

## Requisitos

Go 1.23 o superior, Python 3.10+, OpenSSL, Git, terminal Bash (macOS/Linux o WSL). Python instala FastAPI y Uvicorn. En Windows usar WSL con `stty`; el cliente oculta contraseña mediante `stty` en terminal interactiva. Ejecutar en red privada de laboratorio, no publicar en Internet.

## Instalación y ejecución local

Desde la raíz del proyecto:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r auth-demo/requirements.txt
cp .env.example .env
bash scripts/cert.sh 127.0.0.1
```

También puede ejecutar `bash scripts/setup.sh` para realizar la preparación inicial.

Terminal 1: `bash scripts/auth.sh`

Terminal 2: `bash scripts/server.sh`

Terminal 3: `bash scripts/client.sh`

El certificado de laboratorio se crea localmente. No deshabilitar la validación TLS. No compartir el archivo `server.key`. El usuario de prueba es ficticio; la contraseña se introduce en consola y no se escribe en Go ni se persiste. Las cuentas se inicializan con hash PBKDF2-HMAC-SHA256 de 600.000 iteraciones, sesiones opacas en memoria y bloqueo de cinco fallos por quince minutos. El servicio demo pierde sesiones y estados de bloqueo al reiniciarse; para uso real debe emplearse el servicio oficial persistente.

| Usuario ficticio | Clave de demostración | Rol |
|---|---|---|
| martin@interna | Demo-martin-2026! | empleado |
| kevin@interna | Demo-kevin-2026! | empleado |
| felipe@interna | Demo-felipe-2026! | empleado |
| admin@interna | Demo-admin-2026! | administrador |

No usar estas claves para ninguna cuenta real. Los datos en `runtime/` son privados, se excluyen de Git. La administración de cuentas de demostración se hace directamente en FastAPI mediante `POST /auth/admin/users` y `DELETE /auth/admin/users/{user_id}` (rol admin); las altas/bajas son en memoria y no pasan por Go. El respaldo y restauración de laboratorio están protegidos por el rol admin (`POST /admin/backup` y `POST /admin/restore`). La restauración sustituye el estado actual: probar solo con datos ficticios. Se revisa la antigüedad de respaldo cada hora y se renueva a partir de 23 horas mientras el servidor funciona.

## Variables de entorno

Se cargan desde `.env` por los scripts; se pueden exportar manualmente antes de `go run`.

| Variable | Propósito |
|---|---|
| MAIL_LISTEN | Dirección de escucha del servidor Go |
| MAIL_URL | URL HTTPS del servidor Go |
| AUTH_URL | URL HTTPS del servicio FastAPI |
| MAIL_DATA | Ruta privada del archivo JSON |
| TLS_CERT / TLS_KEY | Certificado y clave privada del servidor |
| TLS_CA | Certificado público que el cliente y servidor confían en laboratorio |
| AUTH_LISTEN_HOST / AUTH_LISTEN_PORT | Interfaz y puerto de FastAPI demo |
| AUTH_TLS_CERT / AUTH_TLS_KEY | Certificado y clave del demo, rutas desde la raíz |
| DEMO_PASSWORD_* | Claves ficticias del servicio FastAPI demo; se establecen en auth.sh |

## Probar en dos equipos (evidencia obligatoria)

1. Equipo servidor: localizar IPv4 LAN (`ipconfig getifaddr en0` en macOS Wi-Fi; `ip -4 addr` en Linux; `ipconfig` en Windows). Ambos equipos deben estar en la misma LAN o red enrutada autorizada.
2. Crear el certificado usando la IPv4 real del servidor: `bash scripts/cert.sh IP_REAL`. Editar `.env`: `MAIL_URL=https://IP_REAL:8443`, `AUTH_URL=https://IP_REAL:9443`, `MAIL_LISTEN=0.0.0.0:8443`. Iniciar FastAPI y servidor como arriba. Permitir solo puertos 8443 y 9443 desde la red de laboratorio si el firewall los bloquea. No abrirlos a Internet.
3. Equipo cliente: clonar el fork; copiar únicamente `runtime/tls/server.crt` del servidor al cliente (verificar huella por canal confiable). Crear `.env` con las mismas URL y `TLS_CA=../runtime/tls/server.crt`. No copiar `server.key`, `mail.json` ni `.env` del servidor. Ejecutar `bash scripts/client.sh`.
4. Registrar la IP real de cada equipo y una operación de envío/lectura. Capturar terminal del servidor con IP y servicio, y terminal del cliente con su IP y menú/resultado. Enviar como martin y consultar como kevin. No capturar contraseñas ni tokens. Guardar capturas en `docs/evidencias/` y añadirlas al informe.

## Pruebas

```bash
cd app-go
go build ./...
go vet ./...
go test -count=1 -v ./...
go test -race -count=1 ./...
cd ..
.venv/bin/python scripts/integration.py
```

La integración inicia procesos reales en un solo equipo, con almacenamiento aislado, TLS verificado y FastAPI demo. Genera resultados y registros nuevos en `docs/evidencias/revision-final/`. No equivale a pruebas en dos equipos. CP-01 a CP-24 conservan numeración de Fase 3; CP-25 añade medición de RNF-01 (2 s), CP-26 comprueba lectura por destinatario tras reinicio real de Go y CP-27 mide las cinco operaciones principales. Los códigos de Fase 2 POO están cotejados en CAMBIOS_REVISION.md; los códigos y umbrales de las pruebas de seguridad de Fase 3 se mantienen como comprobaciones adicionales. No sustituir resultados por afirmaciones generales.

## Estructura

```text
app-go/
  cmd/mail-client/    # arranque cliente
  cmd/mail-server/    # arranque servidor
  internal/client/    # APIClient
  internal/ui/        # App y ConsoleUI
  internal/handler/   # Handler, rutas, validación
  internal/session/   # Principal, SessionValidator
  internal/authclient/# adaptador FastAPI
  internal/mail/      # MailService, Authorizer
  internal/domain/    # Message, Attachment, Box
  internal/repository/# Store, MailRepository
  internal/config/    # variables y TLS
  internal/transport/ # Server HTTPS
  go.mod
auth-demo/            # servicio auxiliar
docs/                 # informe y evidencias
```

## Licencia y créditos

El repositorio base declara licencia MIT; su archivo LICENSE debe conservarse al integrar en el fork (este ZIP es una superposición y no incluye el repositorio completo). Go: biblioteca estándar. FastAPI y Uvicorn: dependencias de demostración. Los integrantes deben revisar, validar y defender el resultado, y registrar sus propias contribuciones reales. No se atribuyen commits ni actividades no verificadas.

Autores del proyecto: José Martín Fuel (coordinación de software según README base), Kevin Almache (infraestructura y repositorio según README base), Felipe Montenegro (comunicación, seguridad e integridad según README base). Distribución sugerida para revisión Fase 4: Martín cliente y operaciones; Kevin integración y red; Felipe pruebas, seguridad y documentación. No son aportes realizados hasta que cada integrante los revise y registre en su propio commit.

## Revisión final del paquete

Consultar `ESTADO_FASE4.md` antes de integrar. Diagramas vigentes: `docs/*.drawio`. Informe final: `docs/Fase4_POO_Grupo9.pdf`. Regenerar con `scripts/generate_report_final.py`. Las comprobaciones nuevas de Go están en `docs/evidencias/revision-final/go-test.txt`; los registros de integración anteriores se conservan sin modificaciones.


Validación de esta revisión: compilación, go vet, 13 pruebas Go, go test -race y 27/27 comprobaciones automatizadas de integración aprobadas. Evidencia actual: `docs/evidencias/revision-final/`. Se verificaron cert.sh, auth.sh, server.sh y client.sh en una copia temporal con dependencias ya instaladas (scripts-smoke.txt); la instalación desde Internet y otras plataformas queda por confirmar. El informe diferencia aprobación del ensayo automatizado y cobertura completa del requisito.
