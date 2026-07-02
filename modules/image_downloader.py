"""
modules/image_downloader.py
Descarga imágenes de productos desde una URL y las guarda en la carpeta
'downloads/', nombrándolas según el modelo del producto.
"""

import os
import re
import requests

VALID_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp")


def _safe_filename(text):
    """Convierte un texto (ej. el modelo) en un nombre de archivo seguro."""
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9_-]+", "_", text)
    return text.strip("_") or "producto"


def _guess_extension(url, content_type=""):
    lower_url = url.lower()
    for ext in VALID_EXTENSIONS:
        if lower_url.endswith(ext):
            return ext

    if "png" in content_type:
        return ".png"
    if "webp" in content_type:
        return ".webp"
    if "gif" in content_type:
        return ".gif"
    if "bmp" in content_type:
        return ".bmp"
    return ".jpg"  # por defecto (cubre image/jpeg)


def download_image(url, modelo, downloads_folder="downloads", timeout=15):
    """
    Descarga una sola imagen desde `url` y la guarda en `downloads_folder`
    con un nombre basado en `modelo`. Devuelve la ruta local del archivo,
    o None si falló.
    """
    if not url:
        return None

    os.makedirs(downloads_folder, exist_ok=True)

    try:
        response = requests.get(url, timeout=timeout, stream=True)
        response.raise_for_status()
    except requests.RequestException:
        return None

    content_type = response.headers.get("Content-Type", "")
    extension = _guess_extension(url, content_type)
    filename = f"{_safe_filename(modelo)}{extension}"
    local_path = os.path.join(downloads_folder, filename)

    try:
        with open(local_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
    except OSError:
        return None

    return local_path


def download_all_images(productos, downloads_folder="downloads", progress_callback=None):
    """
    Descarga las imágenes de una lista de productos (cada uno es un dict o
    Row con 'modelo' e 'imagen_url').

    progress_callback(current, total, producto) se llama después de cada
    intento (haya tenido éxito o no), útil para actualizar una barra de progreso.

    Devuelve una lista de tuplas: (producto_id, ruta_local_o_None)
    """
    resultados = []
    total = len(productos)

    for i, producto in enumerate(productos, start=1):
        modelo = producto["modelo"]
        url = producto["imagen_url"]
        producto_id = producto["id"]

        local_path = download_image(url, modelo, downloads_folder=downloads_folder)
        resultados.append((producto_id, local_path))

        if progress_callback:
            progress_callback(i, total, producto)

    return resultados
