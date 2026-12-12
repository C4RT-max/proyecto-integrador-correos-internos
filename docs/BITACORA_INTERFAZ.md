# Bitácora técnica y grupal de la interfaz

## 11 de diciembre de 2026: formularios rechazados por el navegador

La primera ejecución de Playwright abrió el login, pero al enviar el formulario recibió «Origen no autorizado». Las 12 pruebas HTTP previas pasaban porque sus solicitudes no reproducían el encabezado Origin del navegador. El cliente publicaba `Referrer-Policy: no-referrer`; Chromium enviaba el origen opaco y el control de formularios lo rechazaba.

Se eligió `same-origin` para conservar el origen de los formularios propios sin enviar la referencia a otros sitios. No se relajaron los controles de Host ni CSRF ni se aceptó `Origin: null`. El recorrido real posterior pasó. `TestOriginAndCSRF` verifica por separado el origen permitido, los ajenos, null, Host y token incorrectos. La evidencia está en `evidencias/revision-interfaz-2026-12-11/navegador.txt` y `go.txt`.

## Accesibilidad y precisión de mensajes

La inspección de las capturas ampliadas mostró columnas demasiado estrechas. Se fijó un ancho mínimo de la tabla y se hizo enfocable la región desplazable. Se verificó el recorrido por Tab/Shift+Tab, Enter y Space, incluida descarga y apertura del selector de archivos. La selección del archivo de prueba fue suministrada por Playwright, no por una persona. Se eliminó el aviso de buzón vacío cuando había fallado la consulta: una caída de servicio no permite concluir que no hay mensajes.

## Instrumentación y entorno

Se detectó Python 3.9 en el sistema, por debajo del requisito 3.10. Se usó Python 3.12 y se añadió una comprobación explícita al instalador. El caché Go se situó en una ruta escribible del entorno de pruebas; no se alteró la lógica de correo para resolver ese problema del entorno.

El registro de evaluación se implementó fuera del cliente normal. Mide inicio y fin con reloj monotónico, valida consentimiento, separa ayuda y abandono, evita duplicados y no mezcla repeticiones con la primera ronda. Sus pruebas utilizan datos sintéticos identificados, nunca personas inventadas.

## Antecedente comprobado: lectura persistente

El diff del commit `fe403432a2e9cf7faaf8b44062c71d8ff3427896`, del 7 de diciembre de 2026, incorpora `MarkRead` y `read_by_user`. CP-26 volvió a comprobar que leer para un destinatario no marca al otro y que el estado persiste tras reiniciar Go. La corrección ya funcionaba y se conservó.

## Cierre de evidencias

La regresión completa se repitió y se añadió un panel de resultados en vivo para CP-01 a CP-27. Cada caso comunica el resultado de su ejecución y espera la captura del navegador antes de continuar. El índice conserva código, requisito, método, momento de la comprobación y SHA-256 de la imagen. Se mantuvieron las 19 capturas de GUI previas y se añadió una comprobación visual de contraseña enmascarada.

La entrega conserva las tablas blancas, bordes negros y arquitectura monocromática del informe revisado. Los archivos de coordinación quedaron fuera del repositorio académico. El cierre técnico se publica con la cuenta C4RT-max, con apoyo de Codex, manteniendo el historial existente.

## Intercambio del equipo incorporado el 12 de diciembre de 2026

Intercambio escrito aportado por el equipo para el cierre del proyecto. Las intervenciones reflejan las observaciones y los compromisos expresados por cada integrante. No se presentan como una reunión presencial ni como evidencia de que los compromisos individuales ya se hayan ejecutado. La fecha indicada corresponde a su incorporación documental.

### José Martín Fuel — Problema identificado y cambio prioritario

> Uno de los problemas que encontré fue que faltaban las capturas de las pruebas y había detalles del documento que necesitaban corregirse. Considero que el cambio más importante fue implementar la interfaz gráfica, porque ahora es mucho más fácil utilizar el sistema sin tener que hacerlo desde la consola.

### Kevin Almache — Funcionamiento y revisión propuesta

> Según los resultados de las pruebas, el envío y la recepción de mensajes funcionan correctamente, al igual que el inicio de sesión. Me gustaría comprobar personalmente estas funciones y mejorar la demostración de la conexión entre diferentes equipos.

### Felipe Montenegro — Interfaz y documentación

> En las capturas del proyecto se observa que la interfaz es sencilla y que las opciones están bien organizadas. Considero que sería bueno mejorar la presentación del documento y completar la evaluación con usuarios externos para conocer qué tan fácil es utilizar la aplicación.

### Kevin Almache — Respuesta a Martín

> Estoy de acuerdo con Martín porque la interfaz gráfica facilita bastante el uso del sistema. También considero importante contar con las capturas de las pruebas para demostrar que las operaciones funcionan correctamente.

### Felipe Montenegro — Respuesta a Kevin y Martín

> Estoy de acuerdo con Kevin en que es importante demostrar el funcionamiento del sistema. También comparto la propuesta de Martín porque una interfaz sencilla permite que cualquier persona pueda utilizar la aplicación con mayor facilidad.

### Síntesis del intercambio

El intercambio destaca tres prioridades compartidas: facilitar el uso mediante la interfaz gráfica, respaldar el funcionamiento con capturas y mejorar la documentación. Kevin propone una comprobación personal de las operaciones y de la conexión entre equipos. Felipe plantea revisar la presentación y evaluar la facilidad de uso con personas externas.

### Compromisos expresados

**José Martín Fuel**

> Me comprometo a revisar el funcionamiento general de la interfaz, integrar las correcciones y verificar que la versión definitiva esté publicada en GitHub antes de la entrega.

**Kevin Almache**

> Me comprometo a revisar el inicio de sesión, el envío y la recepción de mensajes, y publicar las mejoras correspondientes desde mi cuenta de GitHub antes de la entrega.

**Felipe Montenegro**

> Me comprometo a revisar el documento final, las evidencias y los criterios de accesibilidad, además de colaborar con la evaluación de usuarios y publicar mis aportes antes de la entrega.

### Seguimiento y relación con el historial

Los siguientes commits permiten comprobar el estado técnico de los temas tratados. No atribuyen retroactivamente los cambios a las intervenciones ni sustituyen la evidencia de aportes individuales.

| Tema | Evidencia | Commit |
|---|---|---|
| Interfaz y pruebas | Implementación de la interfaz, evaluación automatizada y captura de pruebas en vivo. | [86b1823](https://github.com/C4RT-max/proyecto-integrador-correos-internos/commit/86b18239859a161e4566675fa59606cb6c8360f7) |
| Capturas y documento | Cierre documental con 27 capturas CP y conservación de las imágenes anteriores. | [7e67a68](https://github.com/C4RT-max/proyecto-integrador-correos-internos/commit/7e67a688a425e8394e4e48b05ce9a17d8d938216) |
| Evaluación con usuarios y mejoras | 21 observaciones de tres participantes externos, cambios de terminología, ayudas de envío y legibilidad; regresión técnica aprobada. | [ec5edcf](https://github.com/C4RT-max/proyecto-integrador-correos-internos/commit/ec5edcff33ad76c240dded750e3c130202dec5e1) |

La evaluación que Felipe propuso completar cuenta ahora con resultados en [EVALUACION_USABILIDAD.md](EVALUACION_USABILIDAD.md). El presente registro cierra la documentación del intercambio grupal. La demostración entre equipos y los aportes individuales se verifican por sus propias evidencias.
