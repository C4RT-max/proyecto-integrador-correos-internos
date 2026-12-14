# Fase 4 de Seguridad - Grupo 9

Kevin Almache, José Martín Fuel y Felipe Montenegro. Corte local: 13 de diciembre de 2026.

## Entrega y alcance
La versión firmada de Fase4_Seguridad_Grupo9.pdf es privada y está en ENTREGA_CANVAS. El PDF público Fase4_Seguridad_Grupo9_Sin_Firmas.pdf contiene el mismo contenido técnico sin imágenes de firmas. Se reproducen firmas manuscritas autorizadas, no firmas digitales criptográficas.

13 casos: 8 aprobados y 5 parcialmente validados. 100 subcasos: 95 ejecutados y aprobados y 5 no ejecutados. Regresión completa aprobada, más cuatro pruebas unitarias de recuperación y comprobación real del supervisor. Véanse CSV, JSON y capturas. Las fechas UTC del 14 de diciembre en algunos registros corresponden al 13 de diciembre en Ecuador.

No se instalaron Docker ni máquinas virtuales. Los subcasos de sedes físicas permanecen sin acreditar. Se probaron dos imágenes APFS cifradas del mismo disco; no protegen frente a la pérdida del dispositivo físico. La programación de 12 h y la alerta a 24 h se comprobaron con reloj/estado temporal controlado, no mediante una espera física de 24 h. El supervisor funciona mientras se mantiene en ejecución y el Mac está disponible. No se instaló un servicio global de arranque.

## Código y ejecución
El repositorio publica el código en la raíz; el ZIP contiene la misma aplicación en Codigo_Fuente. Requiere Go 1.23+, Python 3.10+ y las dependencias indicadas en auth-demo/requirements.txt. No contiene claves, datos activos ni entornos virtuales.

Desde la raíz del código, un entorno nuevo puede prepararse con `bash scripts/security/setup.sh`. El entorno utilizado en esta entrega ya disponía de Python, Go, Chromium y bibliotecas. El instalador no fue necesario para el cierre. Configure confianza en el certificado PÚBLICO del laboratorio; no ignore errores de certificados en uso normal.

Para inicio manual: `bash scripts/auth.sh`, `bash scripts/server.sh`, `bash scripts/gui.sh`, en terminales separadas. URL: https://127.0.0.1:8080. La modalidad de Seguridad configura HTTPS en GUI; el modo HTTP local anterior se conserva por compatibilidad y no acredita RF-SEC-04.

## Copias conjuntas supervisadas
Detenga primero los servicios manuales. Prepare una clave externa al origen y al destino mediante:

```sh
.venv/bin/python scripts/security/recovery.py key --key /ruta/privada/recuperacion.key
bash scripts/security/managed.sh --backups /ruta/de/copias --key /ruta/privada/recuperacion.key
```

Las rutas son parámetros del custodio. Para almacenamiento cifrado, AUTH_DATA y MAIL_DATA en .env deben apuntar a un volumen cifrado montado; los demás parámetros se mantienen según .env.example. La contraseña de la imagen de disco y la clave AES-GCM son credenciales distintas. El supervisor controla únicamente los procesos que inició: pausa los servicios para la copia consistente, verifica por restauración y los reinicia. Las sesiones se invalidan durante esta pausa. No ejecutar simultáneamente las modalidades manual y supervisada.

Cada copia incluye cuentas, mensajes, adjuntos, lectura y ocultación por usuario. El supervisor comprueba el umbral de 43200 s cada 60 s, registra fallos y antigüedad mayor de 86400 s en runtime/backup-state.json.alerts.jsonl y conserva el estado entre reinicios. Una primera alerta de copia inexistente es normal antes de crear la primera. El custodio debe revisar las alertas, mantener espacio libre y custodiar las claves en otro dispositivo para protección física. No se implementó retención automática de copias.

Recuperación aislada:

```sh
.venv/bin/python scripts/security/recovery.py restore --key /ruta/privada/recuperacion.key --source /ruta/de/copias/copia.g9 --output /ruta/nueva/recuperacion
```

Use un destino NUEVO. Configure AUTH_DATA y MAIL_DATA con los archivos restaurados y reinicie servicios. Se rechaza antigüedad mayor de 24 h, alteración, clave incorrecta y destino existente. Los backups individuales Go usan otro formato/clave y no sustituyen esta copia conjunta. Las claves no se incluyen en esta entrega.

## Reproducir pruebas

```sh
.venv/bin/python scripts/security/run_security.py --out /ruta/nueva/evidencias
.venv/bin/python scripts/security/test_recovery.py
EVIDENCE_ROOT=/ruta/nueva/regresion bash scripts/verify.sh
```

Para repetir la prueba sobre volúmenes previamente montados, añada --runtime-parent, --backup-directory y --key-directory con las rutas correspondientes. El script no configura FileVault ni monta imágenes automáticamente. Playwright necesita Chromium; si ya está instalado, CHROMIUM_PATH permite indicarlo. La GUI del ensayo confía exclusivamente en la clave pública del certificado efímero mediante una excepción SPKI; las pruebas HTTP validan explícitamente el certificado y comprueban rechazos de certificados inválidos.

## Evidencias e integridad
Evidencias_Seguridad contiene resultados, capturas GUI directas, paneles de ejecución, registros y salida de terminal. Las capturas del panel no representan una terminal nativa ni una conexión entre sedes. Los ensayos del evaluador de usabilidad son sintéticos y se usan solo para regresión.

Generador_Informe/generar_pdf.py genera por defecto el PDF sin firmas. La modalidad privada requiere --firmas-dir y --salida; las imágenes originales nunca deben copiarse dentro del repositorio. INTEGRIDAD.sha256 se calcula sobre el respaldo técnico y se actualiza tras generar el PDF público.

La publicación se limita a fase4-seguridad. Las ramas fase4-poo y main se conservan sin cambios.
