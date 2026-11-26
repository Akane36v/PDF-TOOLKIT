# PDF Toolkit

Aplicación web en español con 15 herramientas para editar, convertir y reconocer texto en PDF. FastAPI sirve la aplicación compilada y procesa los archivos en tu computadora. La instalación descarga dependencias. Después, el procesamiento, las vistas previas y las descargas funcionan sin conexión a Internet.

## Primer uso

1. En Windows, abre `PDF Toolkit.exe` con doble clic. En Linux o macOS, arranca con el script de tu sistema y abre [PDF Toolkit](http://127.0.0.1:8000).
2. Elige una herramienta, arrastra un archivo o selecciónalo desde el explorador.
3. Ajusta las opciones disponibles. Por ejemplo, en «Eliminar páginas de un PDF» selecciona las miniaturas que quieres eliminar.
4. Pulsa el botón de procesamiento y descarga el resultado cuando esté listo. Si la operación produce varios archivos, se descargan juntos en un ZIP.

## Instalación en Windows

1. Instala [Python 3.11 o posterior](https://www.python.org/downloads/windows/) y activa la opción para agregarlo al PATH durante la instalación. Se recomienda Python 3.13.
2. Instala [Node.js 24 LTS](https://nodejs.org/en/download). También es compatible Node.js 22 desde la versión 22.13.
3. Instala [Ghostscript](https://ghostscript.com/releases/gsdnld.html) para comprimir PDF, [LibreOffice](https://www.libreoffice.org/download/) para convertir documentos de Office y [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html#windows) para OCR. Instala los datos de idioma para español (`spa`) e inglés (`eng`). Puedes agregar más archivos `.traineddata` al directorio `tessdata` de Tesseract. [Datos de idiomas de Tesseract](https://github.com/tesseract-ocr/tessdata_fast)
4. Abre PowerShell en la carpeta `pdf-toolkit` y ejecuta el instalador.

   ```powershell
   .\scripts\setup.bat
   ```

   El script prepara `.venv`, instala las dependencias de Python y JavaScript, compila la interfaz y el lanzador de Windows, y crea `.env` si hace falta. Si necesitas elegir un intérprete específico, ejecuta `.\scripts\setup.ps1 -Python 'C:\ruta\python.exe'`. Los motores externos pueden estar en el PATH o en las rutas indicadas en `.env`.

5. Haz doble clic en `PDF Toolkit.exe` dentro de `pdf-toolkit`. Se abrirá tu navegador predeterminado. El lanzador usa el puerto 8000 si está disponible y muestra la dirección que eligió. Descarga los resultados que quieras guardar y pulsa **Cerrar** en la ventana del lanzador. El servidor termina los trabajos aceptados antes de salir y sus enlaces dejan de estar disponibles al iniciar el cierre.

   Mantén el ejecutable en la carpeta `pdf-toolkit`, donde usa `.venv`, `backend` y la interfaz compilada. Si ya tienes la aplicación instalada y necesitas volver a crear el ejecutable, cierra el lanzador y ejecuta `.\scripts\build-launcher.ps1`.

   También puedes iniciar PDF Toolkit desde una terminal.

   ```powershell
   .\scripts\start.bat
   ```

   Abre [PDF Toolkit](http://127.0.0.1:8000). Para utilizar otro puerto, ejecuta `.\scripts\start.bat -Port 8080` y abre [el puerto 8080](http://127.0.0.1:8080). Pulsa Ctrl+C para detener el servidor y confirma el cierre si Windows te lo pide.

## Instalación en Linux

1. En Debian o Ubuntu con Python 3.11 o posterior, instala estas dependencias. Si tu distribución usa una versión anterior de Python, instala una versión compatible. Instala también [Node.js 24 LTS](https://nodejs.org/en/download).

   ```bash
   sudo apt update
   sudo apt install python3 python3-venv ghostscript \
     libreoffice-writer libreoffice-calc libreoffice-impress \
     tesseract-ocr tesseract-ocr-eng tesseract-ocr-spa \
     fonts-liberation fonts-dejavu-core
   ```

2. Desde `pdf-toolkit`, ejecuta los scripts y abre [PDF Toolkit](http://127.0.0.1:8000).

   ```bash
   bash scripts/setup.sh
   bash scripts/start.sh
   ```

   Para seleccionar Python, ejecuta `PDF_TOOLKIT_PYTHON=/ruta/a/python3.13 bash scripts/setup.sh`. Para seleccionar el puerto, ejecuta `bash scripts/start.sh --port 8080`.

## Instalación en macOS

1. Con [Homebrew](https://brew.sh/), instala Python, Node.js y los motores de conversión. El paquete de idiomas incluye los datos para español. [Paquete tesseract-lang](https://formulae.brew.sh/formula/tesseract-lang)

   ```bash
   brew install python@3.13 node@24 ghostscript tesseract tesseract-lang
   brew install --cask libreoffice
   export PATH="$(brew --prefix node@24)/bin:$PATH"
   ```

2. Desde `pdf-toolkit`, ejecuta los scripts y abre [PDF Toolkit](http://127.0.0.1:8000).

   ```bash
   PDF_TOOLKIT_PYTHON="$(brew --prefix python@3.13)/bin/python3.13" bash scripts/setup.sh
   bash scripts/start.sh
   ```

   Si LibreOffice está instalado en `/Applications` y queda fuera del PATH, configura `PDF_TOOLKIT_LIBREOFFICE='/Applications/LibreOffice.app/Contents/MacOS/soffice'` en `.env`.

## Arranque con Docker

Con Docker y el complemento Compose ya instalados, ejecuta lo siguiente desde la raíz del proyecto.

```bash
docker compose up --build --wait
```

Abre [PDF Toolkit](http://127.0.0.1:8000). La imagen incluye Ghostscript, LibreOffice y Tesseract con español e inglés. Compose publica el puerto en `127.0.0.1`. Puedes cambiar el puerto del equipo con `PDF_TOOLKIT_PORT=8080` en `.env`. [Publicación de puertos de Docker](https://docs.docker.com/engine/network/port-publishing/)

Usa `docker compose logs -f pdf-toolkit` para ver los registros y `docker compose down` para detener la aplicación. Al detener el contenedor se pierden los trabajos y archivos de su almacenamiento temporal. Guarda las descargas que necesites conservar.

## Configuración y archivos temporales

Usa `.env.example` como plantilla para `.env`. Reinicia el servidor después de modificarlo. Las variables de entorno del proceso tienen prioridad.

| Variable | Valor predeterminado y uso |
| --- | --- |
| `PDF_TOOLKIT_MAX_UPLOAD_BYTES` | `100000000` bytes (100 MB) como límite total de los archivos por trabajo |
| `PDF_TOOLKIT_MAX_FILES` | Hasta `50` archivos por trabajo. Cada herramienta también valida su número de entradas |
| `PDF_TOOLKIT_MAX_WORKERS` | `2` trabajadores en cada grupo de ejecución |
| `PDF_TOOLKIT_MAX_ACTIVE_JOBS` | Hasta `16` trabajos activos, incluidos los pendientes |
| `PDF_TOOLKIT_TTL_SECONDS` | `3600` segundos desde que el trabajo termina |
| `PDF_TOOLKIT_CLEANUP_INTERVAL_SECONDS` | `30` segundos entre limpiezas |
| `PDF_TOOLKIT_TEMP_DIR` | Carpeta `pdf-toolkit` en la raíz temporal del sistema, `.venv/desktop-jobs` con el ejecutable de Windows y `/tmp/pdf-toolkit` en Compose |
| `PDF_TOOLKIT_GHOSTSCRIPT`, `PDF_TOOLKIT_LIBREOFFICE`, `PDF_TOOLKIT_TESSERACT` | Rutas opcionales a los ejecutables en la instalación nativa |
| `PDF_TOOLKIT_GHOSTSCRIPT_TIMEOUT_SECONDS`, `PDF_TOOLKIT_LIBREOFFICE_TIMEOUT_SECONDS`, `PDF_TOOLKIT_TESSERACT_TIMEOUT_SECONDS`, `PDF_TOOLKIT_OCR_TIMEOUT_SECONDS` | Límites de tiempo de `180`, `180`, `120` y `900` segundos, respectivamente |

Los trabajos se gestionan en memoria y los archivos se guardan en carpetas temporales locales. Cuando vence el TTL, el resultado deja de estar disponible y la siguiente limpieza elimina los archivos. Al reiniciar el servidor, el historial de trabajos se pierde y la aplicación limpia los directorios abandonados.

## Pruebas y API

Para una prueba manual, abre [el estado del servidor](http://127.0.0.1:8000/api/health), une dos PDF en la interfaz, descarga el resultado y verifica el orden de las páginas. Para probar la instalación completa, comprime un PDF, convierte un archivo de Office y procesa un PDF escaneado con OCR.

El [esquema OpenAPI](http://127.0.0.1:8000/api/openapi.json) muestra los campos de cada herramienta. Envía a `POST /api/{herramienta}` una petición multipart con un campo `files` por archivo y las opciones de la herramienta. La respuesta incluye un `job_id`. Usa `GET /api/jobs/{id}` para consultar el estado y el progreso. Cuando llegue a `done`, usa `GET /api/jobs/{id}/download` para recibir el resultado.

En Windows, ejecuta estas comprobaciones desde `pdf-toolkit`.

```powershell
Push-Location backend
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe -m ruff check app tests
..\.venv\Scripts\python.exe -m black --check app tests
Pop-Location
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

En Linux o macOS, usa los siguientes comandos desde la raíz.

```bash
cd backend
../.venv/bin/python -m pytest -q
../.venv/bin/python -m ruff check app tests
../.venv/bin/python -m black --check app tests
cd ..
npm --prefix frontend run lint
npm --prefix frontend run build
```

Las pruebas generan los documentos de ejemplo. Las que requieren motores externos comprueban primero si están disponibles. Para revisar el formato del frontend, ejecuta `npx --no-install prettier --check src index.html vite.config.ts eslint.config.js tsconfig.json package.json` desde `frontend`.

## Problemas comunes

| Síntoma | Qué hacer |
| --- | --- |
| El puerto 8000 está ocupado | Usa el argumento de puerto del script de arranque o `PDF_TOOLKIT_PORT` en Compose |
| Falta la compilación de la interfaz | Ejecuta de nuevo el script de instalación del sistema. Si cambiaste el frontend, puedes recompilar con `npm run build` desde `frontend` |
| La instalación de npm rechaza la versión de Node.js | Ejecuta `node --version` en una terminal nueva y selecciona Node.js 24 LTS o una versión compatible |
| No se encuentra un motor externo | Añade el directorio del ejecutable al PATH o su ruta a `.env`. En Windows puedes indicar directamente `gswin64c.exe`, `soffice.com` o `tesseract.exe` |
| Falta un idioma en OCR | Ejecuta `tesseract --list-langs` con el mismo ejecutable configurado en la aplicación e instala los datos de idioma que falten |
| La carga excede el límite | Reduce la cantidad o el tamaño de los archivos, o aumenta `PDF_TOOLKIT_MAX_UPLOAD_BYTES` |
| El PDF está protegido o dañado | Desbloquéalo con su contraseña en un lector de PDF que permita guardar una copia, o vuelve a exportar el documento original |
| La descarga expiró | Vuelve a procesar el archivo y descarga el resultado antes de que expire el nuevo trabajo |
| Una conversión tarda demasiado | Prueba con menos páginas, un DPI menor cuando corresponda o aumenta el límite de tiempo de ese motor |

## Limitaciones conocidas

- PDF a Word y el modo editable de PDF a PowerPoint reconstruyen el documento a partir del contenido disponible. Las fuentes, los saltos de línea y el diseño pueden cambiar. El modo de imagen por diapositiva conserva la apariencia y produce diapositivas en forma de imagen.
- PDF a Excel extrae las tablas que puede detectar y coloca cada una en una hoja. Aplica OCR primero si el PDF contiene páginas escaneadas sin una capa de texto. La detección de tablas y la conversión a Markdown dependen de la estructura del PDF.
- La conversión con LibreOffice puede variar si faltan las fuentes originales. Los documentos con diseños complejos pueden requerir ajustes después de la conversión.
- La compresión puede reducir la resolución de imágenes. En PDF ya optimizados, el tamaño puede cambiar poco. Compara los tamaños que muestra la herramienta.
- El recorte cambia el área visible mediante `CropBox`. El contenido fuera del área puede seguir dentro del archivo. Para eliminar datos sensibles se requiere redacción.
- La precisión de OCR depende del idioma, la resolución y la legibilidad del documento.

## Licencias de los motores

PDF Toolkit utiliza PyMuPDF y PyMuPDF4LLM, disponibles bajo AGPL o licencia comercial. Para una variante con otras dependencias, pypdfium2 puede cubrir el renderizado y pdfplumber la extracción de texto y tablas. Reconstruir un DOCX o un Markdown estructurado requeriría adaptar esas conversiones. [Licencia de PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright) · [PyMuPDF4LLM](https://github.com/pymupdf/PyMuPDF4LLM) · [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) · [pdfplumber](https://github.com/jsvine/pdfplumber)
