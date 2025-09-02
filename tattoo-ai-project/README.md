# AI Tattoo Generator & Virtual Try-On

Este proyecto es una aplicación web completa que permite a los usuarios generar diseños de tatuajes mediante IA, verlos en una galería y probarlos virtualmente en una foto de su propio cuerpo.

La aplicación consta de tres componentes principales que deben ejecutarse simultáneamente:
1.  **Plugin de WordPress:** El frontend y la interfaz de usuario principal.
2.  **Backend de Python (Flask):** Un servidor que gestiona la lógica, se comunica con la IA y gestiona la base de datos.
3.  **Servidor ComfyUI:** El motor de IA que genera y procesa las imágenes.

## Estructura del Proyecto

- `/backend`: Contiene el servidor Flask, la base de datos SQLite y los scripts de Python.
- `/wordpress-plugin/tattoo-ai-generator`: Contiene el plugin de WordPress listo para ser instalado.

## Requisitos Previos

Antes de empezar, asegúrate de tener todo lo siguiente instalado y funcionando:

1.  **Un sitio de WordPress local:** Debes tener un entorno de WordPress funcional (por ejemplo, usando LocalWP, XAMPP, etc.).
2.  **Python 3.8+:** Para ejecutar el servidor de backend.
3.  **ComfyUI:** Una instalación funcional de ComfyUI. Asegúrate de que puedes iniciarla y generar imágenes manualmente.

## Modelos de IA Requeridos

Para que el proyecto funcione por completo, debes descargar los siguientes modelos y colocarlos en las carpetas correspondientes dentro de tu directorio `ComfyUI/models/`:

1.  **Checkpoint Básico (en `checkpoints`):**
    - **Nombre:** `v1-5-pruned-emaonly.safetensors`
    - **Uso:** Generación básica de imágenes.
    - **Descarga:** [Hugging Face (oficial)](https://huggingface.co/runwayml/stable-diffusion-v1-5/blob/main/v1-5-pruned-emaonly.safetensors)

2.  **Checkpoint de Inpainting (en `checkpoints`):**
    - **Nombre:** `v1-5-pruned-inpainting.safetensors` (o cualquier otro modelo de inpainting, como `epicrealism_pureEvolutionV5_inpainting.safetensors`). **Importante:** Si usas un nombre de archivo diferente, deberás cambiarlo en `backend/app.py`.
    - **Uso:** Para la función de prueba virtual.
    - **Descarga:** [Hugging Face (oficial)](https://huggingface.co/runwayml/stable-diffusion-v1-5/blob/main/v1-5-inpainting.safetensors)

3.  **Modelo de ControlNet (en `controlnet`):**
    - **Nombre:** `control_v11p_sd15_canny.pth`
    - **Uso:** Para guiar la forma del tatuaje en la prueba virtual.
    - **Descarga:** [Hugging Face (oficial)](https://huggingface.co/lllyasviel/ControlNet-v1-1/blob/main/control_v11p_sd15_canny.pth)

## Instalación y Uso

Sigue estos pasos en orden:

### 1. Iniciar ComfyUI

Abre una terminal, navega a tu directorio de ComfyUI y ejecuta el servidor con el flag `--listen`. Esto es crucial para que la API sea accesible.

```bash
# Ejemplo para Windows
cd C:\path\to\your\ComfyUI_windows_portable
.\python_embeded\python.exe main.py --listen

# Ejemplo para Linux/Mac
cd /path/to/your/ComfyUI
python3 main.py --listen
```

Mantén esta terminal abierta.

### 2. Iniciar el Backend de Python

Abre **una nueva terminal**, navega a la carpeta `backend` de este proyecto e instala las dependencias y ejecuta el servidor.

```bash
cd /path/to/your/tattoo-ai-project/backend
pip install -r requirements.txt
python app.py
```

El servidor se ejecutará en `http://localhost:5000`. Mantén esta terminal abierta.

### 3. Instalar y Activar el Plugin de WordPress

1.  Copia la carpeta `wordpress-plugin/tattoo-ai-generator` completa.
2.  Pégala en el directorio `wp-content/plugins/` de tu instalación de WordPress.
3.  Ve al panel de administración de WordPress -> "Plugins".
4.  Busca "AI Tattoo Generator" en la lista y haz clic en "Activar".

### 4. Usar el Plugin

1.  Crea una nueva página en WordPress (o edita una existente).
2.  Para mostrar el formulario de generación de tatuajes, añade el siguiente shortcode al contenido de la página:
    ```
    [tattoo_generator_form]
    ```
3.  Para mostrar la galería de tatuajes generados, crea otra página (o úsalo en la misma) y añade el siguiente shortcode:
    ```
    [tattoo_gallery]
    ```
4.  ¡Publica la página y listo! Ya puedes generar tu primer tatuaje y probarlo.
