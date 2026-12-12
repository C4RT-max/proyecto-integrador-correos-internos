# Obtención y entrega de capturas

## Repetir automáticamente CP-01 a CP-27

1. Instalar el proyecto siguiendo README. Desde su raíz, instalar las herramientas de pruebas:

```bash
.venv/bin/python -m pip install -r scripts/requirements-gui-test.txt
.venv/bin/python -m playwright install chromium
```

2. Cerrar cualquier otra suite del proyecto y ejecutar:

```bash
.venv/bin/python scripts/capture_integration.py --output runtime/capturas-nuevas
```

El comando ejecuta los 27 casos con Go y FastAPI reales y captura el navegador mientras se muestra cada resultado. Al terminar indica «27/27». No es necesario tomar fotos manualmente. La carpeta contiene las imágenes, el registro y capturas.json con la correspondencia y los hashes. Conservar también los fallos si los hubiera.

3. Comprimir la carpeta y entregar el archivo resultante para incorporarlo al informe:

```bash
.venv/bin/python -m zipfile -c runtime/Capturas_CP.zip runtime/capturas-nuevas
```

## Repetir las pantallas de la interfaz

```bash
EVIDENCE_DIR="$PWD/runtime/capturas-gui" .venv/bin/python scripts/test_gui.py
.venv/bin/python -m zipfile -c runtime/Capturas_GUI.zip runtime/capturas-gui
```

El recorrido comprueba operaciones, mensajes, teclado, contraste y contenido ampliado. El nombre de cada PNG identifica su pantalla. No modificar las imágenes antes de entregarlas. Si se utiliza un Chromium ya instalado, configurar CHROMIUM_PATH como explica README.

## Capturas manuales de una futura demostración LAN

Seguir primero la configuración HTTPS de README en dos computadoras físicas. En el servidor, mostrar su IP LAN junto a Go y FastAPI en ejecución. En el cliente, mostrar su IP LAN en una terminal y el navegador de su propia instancia loopback.

Capturar login con contraseña oculta; envío; bandeja; enviados; lectura y descarga; eliminación; cierre; credenciales incorrectas; sesión revocada; caída de Go; caída de FastAPI; dato inválido y éxito. Añadir una captura después de reiniciar Go para demostrar persistencia y otra de la copia conservada por el remitente. Detener servicios solo en el laboratorio; después restablecerlos.

En macOS, Mayús + Comando + 4 permite seleccionar el área o, pulsando Espacio, una ventana. En Windows, Windows + Mayús + S permite seleccionar el área. Guardar las imágenes originales en PNG, con un nombre que describa la operación. No capturar contraseñas visibles, tokens, claves privadas o conversaciones personales. Entregar las imágenes comprimidas, con fecha y sistema operativo de ambos equipos y sus IP de laboratorio; no reemplazar las capturas por fotos de registros antiguos.
