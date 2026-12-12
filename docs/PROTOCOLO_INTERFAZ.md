# Protocolo de demostración y evaluación RNF-05

Actualización del apartado de usabilidad, 12/12/2026: el equipo proporcionó las 21 observaciones de tres participantes externos. Resultados y mejoras en [EVALUACION_USABILIDAD.md](EVALUACION_USABILIDAD.md). Las instrucciones siguientes se conservan para repetir el estudio; todavía no hay una segunda evaluación humana. La demostración LAN conserva su estado anterior.

## Evidencia en dos equipos físicos

Usar la guía LAN de README. En el servidor mostrar IP LAN real (macOS `ipconfig getifaddr en0`, Linux `ip -4 addr`, Windows `ipconfig`) junto a la terminal de Go y FastAPI. En el cliente mostrar su IP real en una terminal y el navegador con la interfaz. Mantener visible el pie que indica la URL HTTPS del servidor. Capturar ambas computadoras, no dos procesos de la misma máquina. No mostrar secretos.

Guardar imágenes auténticas en `docs/evidencias/interfaz-lan/`: 01-login, 02-enviar, 03-bandeja, 04-enviados, 05-leer, 06-eliminar, 07-cierre, 08-clave-incorrecta, 09-sesion-vencida (revocación real o expiración indicada), 10-servidor-caido, 11-fastapi-caido, 12-dato-invalido, 13-exito, 14-teclado-foco, 15-servidor-ip, 16-cliente-ip. Para errores, usar cuentas de prueba, detener/reiniciar solo el servicio pertinente, recuperar sesión. Registrar la causa real. Capturar los cinco escenarios de sesión y las operaciones anteriores, así como las pruebas CP-01 a CP-27 de Fase 4 cuando se ejecuten. No usar imágenes creadas a partir de logs como capturas. Registrar fecha, equipo e IP real, caso y nombre del archivo.

## Evaluación con tres personas externas al grupo

Invitar tres personas que acepten participar; usar identificadores P1–P3, no nombres completos ni contraseñas reales. Preparar datos ficticios y un mensaje recibido por participante. Entregar únicamente la dirección de la interfaz, una cuenta de prueba y las tareas, sin indicar dónde hacer clic. Cronometrar desde que se comunica cada tarea hasta que se completa o la persona desiste. Registrar errores observados y nota individual de facilidad 1–5 (1 muy difícil, 5 muy fácil). No completar resultados por adelantado. Cada persona debe iniciar sesión, enviar, consultar bandeja, consultar enviados, leer, eliminar su copia y cerrar sesión. Registrar 21 observaciones para 3 personas × 7 tareas en el asistente automático descrito en README; exportar CSV/JSON. La descarga es adicional.

Fase 2, p. 4, RNF-05: opciones principales comprensibles por los usuarios de prueba, sin umbral numérico original. Para operacionalizar ese criterio en esta entrega se propone fijar ANTES de probar: 100% de tareas principales completadas sin ayuda, mediana de facilidad ≥4/5, 0 bloqueos de teclado; registrar tiempo y errores por tarea, sin inventar un límite original. Calcular completadas/intentadas, mediana de notas, tiempos y errores; comparar con los umbrales propuestos, describir la dificultad observada y aplicar al menos un cambio que responda a esa dificultad. Repetir la tarea afectada y documentar antes/después con captura. Confirmar con el grupo los umbrales antes de la evaluación.

## Criterios de accesibilidad

Recorrer todas las tareas exclusivamente con Tab/Shift+Tab, Enter y Space; confirmar foco visible y orden lógico. Verificar etiquetas asociadas, texto legible y contraste, botones y navegación consistentes, errores expresados en texto sin depender del color. Probar a zoom 200% y registrar cualquier desbordamiento. Capturar foco visible, formulario con etiquetas, errores y navegación. Registrar únicamente evidencias obtenidas en la ejecución.
