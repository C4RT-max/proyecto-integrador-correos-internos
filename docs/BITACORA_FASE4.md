# Bitácora del punto crítico

Fecha de revisión: 7 de diciembre de 2026.

Problema: la lectura mostraba el mensaje sin registrar persistentemente el estado por destinatario requerido en la matriz de Fase 2, p. 9.

Decisión: conservar lectura por destinatario en `read_by_user`, incorporar `MarkRead` a MailRepository y Store, y mostrar `[Leído]` o `[No leído]` en la bandeja. No marcar las otras copias ni la del remitente por leer la propia.

Archivos: `app-go/internal/repository/store.go`, `internal/mail/service.go`, `internal/domain/domain.go`, `internal/ui/ui.go`, pruebas de repositorio e integración y diagramas de contratos/servidor.

Solución: escritura JSON atómica, inicialización compatible con archivos previos, autorización antes de marcar y reversión de la modificación en memoria si falla la escritura.

CP-26: dos destinatarios reciben un mensaje no leído; solo uno lo abre; tras reiniciar realmente Go, ese destinatario conserva leído y el otro no leído. Registro vigente: `evidencias/validacion-macos-final/integracion.txt`. Prueba Go: `TestReadStatusPersistenceAndIsolation`.

Commit auténtico que incorpora la corrección: [fe403432a2e9cf7faaf8b44062c71d8ff3427896](https://github.com/C4RT-max/proyecto-integrador-correos-internos/commit/fe403432a2e9cf7faaf8b44062c71d8ff3427896). La revisión previa no tenía MarkRead; el diff de ese commit lo incorpora. El commit reúne la revisión recibida y no acredita por sí solo una conversación o contribución individual.

El intercambio posterior de José Martín Fuel, Kevin Almache y Felipe Montenegro sobre el cierre de la interfaz, las capturas y la documentación se recoge en [BITACORA_INTERFAZ.md](BITACORA_INTERFAZ.md). Ese registro no se atribuye a la decisión histórica sobre MarkRead.
