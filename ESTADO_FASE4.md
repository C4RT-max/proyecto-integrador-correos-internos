# Fase 4: revisión e integración

Actualización: 7 de diciembre de 2026.

## Base y destino

Esta rama `fase4-poo` parte del commit `2fbb0c6411bca590a81229d0e97441bf1f3d53cf` de `elskibidikevinxd/proyecto-integrador-correos`. Conserva los 55 commits y todos los archivos de esa base, e incorpora el paquete Fase 4 preparado para revisión. Los README y las reglas de exclusión se amplían sin eliminar su contenido anterior.

El repositorio de Kevin es históricamente un fork de `C4RT-max/proyecto-integrador-correos-internos`. Por eso GitHub no ofrece crear otro fork en la cuenta C4RT-max. La rama en esta cuenta sirve para que Kevin revise e incorpore los cambios a su repositorio. La rama principal de esta cuenta y el repositorio de Kevin no se modifican al publicar esta rama.

## Contenido

- `app-go/`: servidor, cliente y pruebas de Go.
- `auth-demo/`: FastAPI auxiliar de demostración.
- `docs/Fase4_POO_Grupo9.pdf`: informe académico de 14 páginas.
- `docs/*.drawio`: diagramas finales editables; los DOT/Mermaid anteriores se conservan como antecedentes.
- `docs/evidencias/`: registros originales y revisión local adicional de Go.
- `.env.example`, scripts y README: preparación y ejecución.
- `INTEGRIDAD_ORIGINALES.sha256`: hashes de código, scripts originales y evidencias preservadas.

## Validación disponible

El código de aplicación, las pruebas y los scripts originales coinciden byte a byte con el paquete revisado. En la revisión previa pasaron `go build ./...`, `go vet ./...` y `go test -count=1 -v ./...` (este último tras permitir el servidor temporal local). El 7 de diciembre se ejecutó además la integración completa: 25/25 comprobaciones aprobadas. Los registros nuevos están en `docs/evidencias/validacion-2026-12-07/`; los anteriores se conservan como historial. La publicación no añade pruebas entre dos equipos ni certifica la integración con el servicio oficial.

El PDF se actualizó el 7 de diciembre con los resultados de esta ejecución y la cobertura parcial de los escenarios que no se verifican completamente en laboratorio local. La creación de esta rama no representa aportes individuales de los tres integrantes.

## Pendientes antes de la entrega académica

- Contrastar el contrato con FastAPI oficial; el servicio incluido es demo.
- Ejecutar cliente y servidor entre dos equipos y guardar capturas reales con sus IP.
- Cotejar la matriz de requisitos con `docs/Fase2_POO_Grupo9.pdf`, ahora disponible en la base de Kevin, y recuperar comentarios íntegros de Canvas de fases anteriores. No se declara realizado ese cotejo.
- Completar CP-10 (tráfico), CP-11 (altas/bajas no implementadas), CP-13 (15 minutos reales), CP-20 (vencimiento real), CP-21 (renovación real), CP-22 (revisión humana) y CP-23 (bloqueo cronometrado).
- Registrar contribuciones y commits reales de cada integrante, así como la conversación del punto crítico.
- Kevin debe revisar e integrar la rama; no se ha abierto una solicitud de cambios ni fusionado nada en su cuenta.

## Cómo incorpora Kevin los cambios

Desde su copia local del repositorio, con el trabajo guardado:

```bash
git fetch https://github.com/C4RT-max/proyecto-integrador-correos-internos.git fase4-poo
git switch -c revision-fase4 FETCH_HEAD
```

Así puede revisar y probar en una rama separada. Después decide cómo integrarla en su rama principal. También puede comparar las ramas en GitHub y gestionar la integración desde su cuenta. No debe reemplazar todo su repositorio con un ZIP ni borrar fases anteriores.

## Regenerar el informe

Usar `scripts/generate_report_final.py` con Python, reportlab y pillow. El generador original se conserva por integridad; no usarlo para regenerar la presentación final. Tras añadir evidencias reales hay que actualizar el texto de pendientes y revisar visualmente el PDF.

La preparación e integración de archivos se hizo con asistencia de Codex. No se atribuyen revisiones, pruebas ni commits a integrantes que no los hayan realizado.
