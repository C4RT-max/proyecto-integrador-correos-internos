# Revisión del proyecto ejecutable — Fase 4 / Grupo 9

Esta rama integra la revisión del ZIP recibido y la auditoría posterior. Se integra en fase4-poo y el informe Fase 4 se actualiza. Conserva los integrantes, la licencia y la arquitectura cliente Go — servidor Go — FastAPI — almacenamiento privado.

## Inicio rápido

Requisitos: Go 1.23+, Python 3.10+, OpenSSL y Bash (macOS, Linux o WSL). Desde la raíz extraída:

```bash
bash scripts/setup.sh
```

Abrir tres terminales en la raíz, en este orden:

1. `bash scripts/auth.sh` (FastAPI demo, 9443).
2. `bash scripts/server.sh` (servidor Go, 8443).
3. `bash scripts/client.sh` (cliente Go).

Cuenta ficticia: `martin@interna`, clave `Demo-martin-2026!`. Otras cuentas en README.md. No reutilizar esas claves ni exponer el laboratorio a Internet. El cliente es de consola, no una interfaz web. En Windows se recomienda WSL. Si se trabaja entre dos equipos, seguir la sección correspondiente del README y usar la IP real del servidor, no 127.0.0.1 en el cliente remoto.

## Correcciones de la revisión final

- Se registra lectura por destinatario mediante `Store.MarkRead`, `MailService.Read` y `Message.Read`; la bandeja muestra leído/no leído. Compatible con archivos y respaldos previos.
- CP-26 comprueba la independencia de dos destinatarios y persistencia tras reinicio real del servidor Go; CP-27 mide cinco muestras de cada operación principal.
- Se actualizaron los dos diagramas de clases, el informe y las referencias de requisitos usando las fases originales y el comentario de la profesora.

## Correcciones efectuadas

- Cliente HTTP: no sigue redirecciones, valida URL HTTPS sin rutas ambiguas y no interpreta respuestas 3xx como éxito. Escapa identificadores al construir rutas, bloquea operaciones sin sesión y distingue bloqueo de login.
- API: valida formato Bearer y rechaza JSON adicional o con campos desconocidos. Mantiene límites de adjuntos y exige destinatarios válidos; limita cantidad y nombres de adjuntos.
- Repositorio: copia datos mutables al guardar y leer, comprueba existencia y participación al ocultar una copia, evita ocultaciones repetidas y sincroniza la renovación de respaldo.
- Consola: conserva espacios de contraseña, usa el terminal asociado a la entrada, restaura el estado de terminal, cierra sesión al finalizar entrada y mejora manejo de archivos y errores. La descarga no sobreescribe archivos existentes.
- FastAPI demo: valida longitudes, limpia estados de autenticación vencidos, incorpora altas de empleados y bajas lógicas restringidas al administrador y revoca sesiones al desactivar una cuenta. Las credenciales de nuevas cuentas se transmiten directamente a FastAPI; nunca al servidor Go. No se reutiliza un identificador desactivado durante la vida del proceso.
- Preparación: script setup, mensajes claros si falta .env o certificado, uso del Python del entorno virtual, configuración de contraseñas demo por variables de entorno y generación de certificado mediante configuración de OpenSSL.
- Pruebas: se agregan pruebas de regresión, se amplía CP-11 con alta, baja y revocación reales en demo, la integración devuelve código distinto de cero si falla y guarda evidencia nueva separada de los registros históricos.

## Administración de usuarios demo

Las rutas se ejecutan contra FastAPI (puerto 9443) por HTTPS con un token administrador. `POST /auth/admin/users` recibe `user_id` y `password` (mínimo 12 caracteres, usuario `nombre@interna`) y crea únicamente empleados. `DELETE /auth/admin/users/{user_id}` desactiva el empleado y revoca sus sesiones. No elimina mensajes históricos ni desactiva al administrador. No existe menú administrativo en Go; es una extensión del servicio demo, no un contrato confirmado del FastAPI oficial.

## Cotejo con Fase 2 POO

Fuente: `docs/Fase2_POO_Grupo9.pdf`, sección 4, requisitos funcionales y no funcionales. Los códigos RNF no deben confundirse con las etiquetas de seguridad de Fase 3. Las pruebas CP se conservan por compatibilidad con el informe existente.

| Requisito de Fase 2 | Validación de esta revisión |
|---|---|
| RF-SW-01 cliente-servidor Go | CP-05, CP-22 |
| RF-SW-02.1 envío interno | CP-05, CP-24 |
| RF-SW-02.2 bandeja de entrada | CP-05, CP-22 |
| RF-SW-02.3 enviados | CP-05, CP-22 |
| RF-SW-02.4 leer mensajes | CP-05, CP-06, CP-26 |
| RF-SW-02.5 eliminar mensajes | CP-07, CP-22 |
| RF-SW-03 autenticación | CP-01 a CP-04, CP-18, CP-20 |
| RF-INT-01 integración FastAPI | CP-01, CP-05, CP-19 (demo; oficial pendiente) |
| RNF-01 rendimiento ≤ 2 s | CP-25 y CP-27, consultas y cinco operaciones principales; red real pendiente |
| RNF-02 disponibilidad | CP-25: 30/30 consultas normales; CP-19 verifica fallo seguro; disponibilidad prolongada pendiente |
| RNF-03 seguridad | CP-03, CP-06, CP-08 a CP-11, CP-13, CP-18 |
| RNF-04 mantenibilidad | módulos Go, README y pruebas automatizadas |
| RNF-05 usabilidad y accesibilidad | CP-22, flujo automatizado; usuarios reales pendientes |
| RNF-06 escalabilidad (alta sin modificar operaciones) | CP-11, alta e inicio de sesión demo sin cambiar código Go |
| RNF-07 validación científica | comandos reproducibles, resultados medibles y evidencia local |

## Pruebas y limitaciones

Evidencia nueva: `docs/evidencias/validacion-macos-final/`. Para repetir:

```bash
cd app-go
go build ./...
go vet ./...
go test -count=1 -v ./...
go test -race -count=1 ./...
cd ..
source .venv/bin/activate
python3 scripts/test_auth.py
python3 scripts/integration.py
```

Las pruebas son locales, con procesos separados y TLS verificado. No prueban el FastAPI oficial, dos equipos físicos, la topología Packet Tracer ni la experiencia de accesibilidad con personas. No se ha esperado el vencimiento de 15 minutos/8 horas ni el respaldo de 24 horas en tiempo real; los casos correspondientes usan configuración y marcas temporales simuladas. Las cuentas, bloqueo y sesiones demo y el límite de envío Go son volátiles; no es una solución productiva. La revisión actual verifica instalación y ejecución en macOS con Go 1.27.0. WSL no fue verificado.

El PDF Fase4_POO_Grupo9.pdf se actualizó con las correcciones y resultados de esta revisión. Los registros originales siguen siendo históricos; `INTEGRIDAD_ORIGINALES.sha256` describe la versión previa. `INTEGRIDAD_REVISION.sha256` describe los archivos de esta copia (excepto el propio manifiesto). Los cambios se publican en fase4-poo sin atribuir aportes a integrantes que no los hayan realizado.
