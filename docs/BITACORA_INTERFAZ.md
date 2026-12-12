# Bitácora técnica de la interfaz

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
