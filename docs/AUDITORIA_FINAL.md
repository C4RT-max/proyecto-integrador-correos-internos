# Auditoría definitiva — Fase 4 POO

Fecha: 7 de diciembre de 2026. Grupo 9, paralelo 3-B.

## Repositorio y procedencia

Se consultaron ambas ramas remotas del repositorio C4RT-max (main y fase4-poo) y main de Kevin. Al comenzar, fase4-poo apuntaba a fe403432a2e9cf7faaf8b44062c71d8ff3427896; no había commits posteriores. Se conserva su historial y se publican correcciones mediante commits nuevos, sin force push ni cambios en main o en el repositorio de Kevin.

Se examinaron los árboles y blobs únicos de todas las revisiones accesibles. Solo se encontró el FastAPI de demostración, no otro servicio de autenticación original. El alcance no comprende repositorios privados no suministrados. La búsqueda de patrones de tokens comunes y claves privadas no encontró coincidencias publicadas. Las claves Demo-* son ficticias. Este análisis de patrones no demuestra ausencia absoluta de cualquier secreto arbitrario. Se excluyen .env, runtime, claves, cachés y entornos virtuales. Los registros históricos se conservan como evidencia histórica; el generador antiguo y el ignore duplicado se retiraron para evitar confusiones.

Se restauraron los PDF de Fase 2 y Fase 3, idénticos a los de 1018d07, anteriores a la retirada de créditos. Los requisitos originales de Fase 2 permanecen intactos. Las correcciones de Fase 4 y sus resultados se documentan en el PDF actual.

## Pruebas

Evidencias actuales: `evidencias/validacion-macos-final/`. Compilación, vet, pruebas Go y race; cuatro pruebas Python de reloj controlado; CP-01 a CP-27 y ejecución de los scripts del README. `checks.json`, `go-test.txt`, `auth-clock.txt`, `integracion.json` y `readme-smoke.txt` permiten verificar resultados. Las medidas son locales, no un ensayo de LAN ni una garantía bajo toda carga posible.

| Caso antes parcial | Evidencia ampliada | Alcance real |
|---|---|---|
| CP-10 | Cliente Go con retransmisión TCP transparente, bytes TLS reales y ausencia de textos de prueba en claro; CA no confiable rechazada por Python y cliente HTTP Go | Flujo local capturado sin descifrar, no pcap ni captura visual |
| CP-13 | Cinco fallos bloquean; rechazo a 899,999 s; aceptación a 900 s; otra cuenta funciona | Reloj monotónico controlado en funciones reales FastAPI demo; no espera de 15 minutos |
| CP-20 | Límite de inactividad de 1.800 s; duración absoluta de 28.800 s incluso renovando actividad | Reloj controlado, no espera real de ocho horas |
| CP-21 | Backup y restore HTTP reales; renovación con fecha de archivo envejecida; conserva respaldo reciente; restaura estado leído y rechaza respaldo corrupto | No espera real de 24 horas |
| CP-22 | Cliente Go real: login, teclado, entrada inválida, ocho operaciones y descarga íntegra | Falta evaluación humana de usabilidad y accesibilidad |
| CP-23 | Aislamiento de cuentas y emisores, 20 envíos aceptados, 21 denegado, bloqueo antes de 60 s y aceptación al cumplirlos; ventana de fallos 900 s | Reloj controlado en prueba Go y Python; contadores volátiles |

Los cinco escenarios de Fase 3 están cubiertos: CP-01 login correcto, CP-02 credenciales incorrectas, CP-19 FastAPI detenido sin datos protegidos, CP-05 operación válida y CP-04 token revocado. CP-20 amplía los límites temporales. El test del cliente comprueba que un 401 elimina el token y vuelve a login. CP-22 y readme-cliente.txt comprueban recuperación frente a entradas y credenciales incorrectas. La contraseña se envía desde el cliente solo a FastAPI; el servidor Go recibe Bearer y valida cada operación.

RNF-01: cinco muestras por enviar, bandeja, enviados, leer y eliminar en CP-27; 30 consultas adicionales en CP-25. Todos los máximos deben ser menores o iguales a 2.000 ms para que la integración apruebe. Valores concretos en integracion.json y el PDF.

## Observaciones, diagramas y trazabilidad

Se cotejaron código, tipos, interfaces y diagramas actuales. El almacenamiento aparece en arquitectura; clases se separan en cliente, servidor y contratos; App no compone Handler; las secuencias contienen alternativas y flechas dentro de la hoja. Los diagramas resumen miembros privados; la inyección privada de reloj para pruebas no cambia sus relaciones ni firmas públicas, por lo que no se regeneraron innecesariamente. Los diagramas antiguos se conservan como antecedentes, no son los enlazados como vigentes en README.

La matriz del PDF responde a todas las observaciones comunicadas: almacenamiento, seis tipos insuficientes, composición incorrecta, FastAPI fuera de página, alt/flechas, RF-SW, límite de dos segundos, operaciones faltantes, portada, PDF y actualización del repositorio. Según el grupo, solo hay comentario directo de Canvas de Fase 3; los textos de fases anteriores son antecedentes documentales. La trazabilidad de RNF-01 a RNF-07 se conserva en el PDF y CAMBIOS_REVISION.md.

## Contribuciones y bitácora

Los autores registrados son C4RT-max y elskibidikevinxd. No se encontró un autor identificable como Felipe Montenegro. No se infiere contribución por aparecer en una portada ni se fabrican coautores. Ver BITACORA_FASE4.md: problema real de lectura persistente, decisión, archivos, CP-26 y commit fe403432a2e9cf7faaf8b44062c71d8ff3427896. Actualización documental del 12/12/2026: el intercambio escrito del cierre se incorporó a [BITACORA_INTERFAZ.md](BITACORA_INTERFAZ.md), con nombres completos, intervenciones y compromisos.

## Seis criterios de la rúbrica

| Criterio | Máximo | Verificación y límite |
|---|---|---|
| Repositorio | 0,8 | Rama y archivos auditados; historial conservado. Falta acreditar aportes individuales del grupo que no constan en Git. |
| Funcionamiento | 0,8 | Operaciones y persistencia comprobadas localmente. Falta demostración en dos equipos físicos. |
| FastAPI | 0,6 | Cinco escenarios comprobados con servicio demo. No se encontró servicio original alternativo. |
| Pruebas | 0,6 | Ensayos automatizados y registros reproducibles; falta evaluación humana y capturas exigidas. |
| Observaciones y decisiones | 0,8 | Observaciones respondidas y trazabilidad documentada; no se atribuyen conversaciones inexistentes. |
| Bitácora | 0,4 | Problema, decisión, código, resultado y commit reales; intercambio de cierre incorporado en BITACORA_INTERFAZ.md (actualización del 12/12/2026). |

No se asigna una calificación: corresponde a la profesora. No se declara cumplimiento total mientras falten las evidencias obligatorias entre dos equipos.

## Participación humana pendiente

- Ejecutar la guía LAN del README en dos computadoras físicas y capturar ambas IP y operaciones reales.
- Evaluar usabilidad y accesibilidad con personas y registrar método, participantes consentidos y resultados reales.
- Aportar las contribuciones individuales que puedan acreditarse; revisar y defender la entrega. El intercambio grupal de cierre ya está documentado.
- Aportar capturas auténticas de terminal: la herramienta disponible bloqueó el acceso a Terminal. No se generaron imágenes que simulen capturas.

Créditos: ChatGPT y Codex apoyaron revisión técnica, correcciones, documentación y pruebas, conforme a la solicitud y al apartado exigido. Se mantienen licencias y créditos históricos.
