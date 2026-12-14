# Registro de correcciones de Seguridad

Base local: 45218fd10ce27a692c9845c823a23126d05446c3. Auditoría inicial en rama independiente fase4-seguridad. El cierre se publica exclusivamente en esa rama.

| Hallazgo inicial | Causa / cambio aplicado | Comprobación |
|---|---|---|
| PBKDF2-HMAC-SHA256, 600000 iteraciones, no Argon2id | Sustitución por Argon2id de 19456 KiB, 2 iteraciones, paralelismo 1 y sal de 16 bytes | PS-06: dos sales y hashes distintos; autenticación real |
| Cuentas solo en memoria | Persistencia atómica privada de cuentas, roles y estado; copia conjunta | PS-06 y PS-08 |
| Tokens completos en índice de sesiones | Índice SHA-256 de token aleatorio de 32 bytes | Inspección y PS-12 |
| Sin operación de cambio de rol | PATCH protegido; rol vigente por solicitud y protección del último administrador activo | PS-05 |
| Posible reflejo de entrada en error de validación | Respuesta 422 genérica, sin contraseña | PS-06 |
| TLS mínimo 1.2 y GUI por HTTP | TLS mínimo 1.3 y configuración HTTPS de Seguridad | PS-07, tres servicios |
| Respaldo JSON sin cifrar | AES-256-GCM con nonce aleatorio y clave privada separada del archivo | PS-13 y prueba Go de alteración/clave errónea |
| Copia de correo a las 23 horas | Umbral de 12 horas; revisión horaria conservada | Inspección; no equivale a copia conjunta operativa cada 12 h |
| Copia sin cuentas de autenticación | Herramienta offline conjunta con verificación de edad e integridad y restauración aislada | PS-08; programación conjunta incorporada y comprobada en el cierre |
| Evidencia histórica insuficiente de hashes | Inspección real redactada de almacenamiento y parámetros; se distingue del cifrado de copia | PS-06 |
| PS-03 y PS-05 históricos mal clasificados | Rechazos esperados clasificados como aprobados en sus subcasos; equivalencias con Fase 2 | Informe, apartado 3 |
| Matriz histórica incompleta | Diez relaciones originales con estados y archivos de evidencia | Matriz_Trazabilidad_Final.csv |

## Regresión
Build y vet aprobados; 20 pruebas Go y detector de carreras; 4 pruebas de autenticación; 27 casos de integración; 12 comprobaciones HTTP de interfaz; 15 pruebas de navegador; 6 pruebas del evaluador y su comprobación en navegador. Los registros originales se conservan en Evidencias_Seguridad/Regresion. La validación de la evaluación de usabilidad utiliza datos sintéticos exclusivamente para comprobar su módulo.

## Archivos de código modificados o añadidos
- app-go/cmd/mail-gui/main.go
- app-go/cmd/mail-server/main.go
- app-go/internal/config/config.go
- app-go/internal/gui/gui.go
- app-go/internal/repository/store.go
- app-go/internal/transport/server.go
- auth-demo/main.py
- auth-demo/requirements.txt
- scripts/auth.sh
- app-go/internal/repository/backup_crypto.go
- app-go/internal/repository/security_test.go
- auth-demo/serve_tls.py
- scripts/security/recovery.py
- scripts/security/run_security.py
- scripts/security/setup.sh
- scripts/security/tamper_relay.py

## Cierre definitivo del 13 de diciembre de 2026

- Supervisor opcional de procesos propios con copia conjunta cada 43200 s, revisión cada 60 s, estado persistente y alertas. Las pausas de mantenimiento reinician servicios e invalidan sesiones.
- Verificación de consistencia mediante restauración temporal y comparación de los datos antes de reanudar servicios.
- Operación real sobre imagen APFS cifrada AES-256 y destino en otra imagen cifrada; custodia de clave fuera de ambas. No equivalen a discos físicos independientes.
- Medición de recuperación completa: detención, descifrado, restauración, reinicio y comprobaciones.
- Nuevas capturas directas de GUI, salida real de terminal y cuatro pruebas unitarias de recuperación, todas aprobadas.
- Archivos nuevos: scripts/security/backup_manager.py, managed.py, managed.sh y test_recovery.py. Actualizado run_security.py.
- Se repitió la regresión completa, aprobada, y la ejecución de los trece casos: 95 subcasos aprobados, cinco no ejecutados.
- Firmas autorizadas exclusivamente en PDF privado. El PDF público no contiene firmas.

La base publicada de Programación es 3342f325067cf75d4f8201a6e41d220bfc63fd17. La rama de Seguridad parte de esa base y añade sus cambios, sin publicar el pulido local de otros documentos de la revisión 45218fd.
