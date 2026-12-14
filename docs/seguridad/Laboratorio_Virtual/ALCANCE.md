# Alcance del laboratorio

Por instrucción del equipo no se instalaron Docker, máquinas virtuales ni programas adicionales. No se implementaron dos redes virtuales ni se acredita una conexión entre sedes físicas.

La ejecución usa servicios reales en loopback de macOS: autenticación HTTPS 49443, correo HTTPS 48443 e interfaz HTTPS 48080. El supervisor se comprobó aparte en 59443, 58443 y 58080. Cada ejecución utiliza datos ficticios y certificados de laboratorio.

El almacenamiento utiliza las herramientas nativas hdiutil y APFS: dos imágenes dinámicas AES-256 de 128 MiB con puntos de montaje distintos. Son volúmenes virtuales del MISMO disco físico, no dos sedes ni un respaldo externo. hdiutil imageinfo confirmó Encrypted=true. No se modificó FileVault ni discos personales.

Los archivos originales de imagen, claves y contraseñas permanecen fuera del repositorio. Los resultados públicos están redactados. Para reproducir el laboratorio sin volúmenes montados, run_security.py admite directorios temporales ordinarios; en ese caso no acredita cifrado del almacenamiento activo ni separación de dispositivos.
