"""Módulo de Subida de Imágenes — Cliente Cloudinary.

Maneja la subida de archivos de imagen a Cloudinary para obtener
URLs públicas HTTPS, necesarias para el envío por WhatsApp vía Twilio.

Typical usage:
    from src.infrastructure.uploader import upload_image
    from pathlib import Path

    url = upload_image(Path("output/dashboard_resumen.png"))
"""

import logging
import os
from pathlib import Path
from typing import Optional

import cloudinary
import cloudinary.uploader

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------

class UploadError(Exception):
    """Error durante la subida de archivos a Cloudinary."""
    pass


class CloudinaryConfigError(UploadError):
    """Error de configuración de Cloudinary (credenciales faltantes)."""
    pass


# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------

def configure_cloudinary(
    cloud_name: Optional[str] = None,
    api_key: Optional[str] = None,
    api_secret: Optional[str] = None,
) -> None:
    """Configura las credenciales de Cloudinary desde env vars o parámetros.

    Args:
        cloud_name: Nombre del cloud (override de env var).
        api_key: API Key (override de env var).
        api_secret: API Secret (override de env var).

    Raises:
        CloudinaryConfigError: Si alguna credencial está ausente.
    """
    config = {
        "cloud_name": cloud_name or os.getenv("CLOUDINARY_CLOUD_NAME"),
        "api_key": api_key or os.getenv("CLOUDINARY_API_KEY"),
        "api_secret": api_secret or os.getenv("CLOUDINARY_API_SECRET"),
    }

    missing = [k for k, v in config.items() if not v]
    if missing:
        raise CloudinaryConfigError(
            f"Configuración de Cloudinary incompleta. "
            f"Variables faltantes: {', '.join(missing)}. "
            f"Verificá tu archivo .env"
        )

    cloudinary.config(
        cloud_name=config["cloud_name"],
        api_key=config["api_key"],
        api_secret=config["api_secret"],
        secure=True,  # Forzar HTTPS
    )
    logger.info("Cloudinary configurado correctamente (cloud: %s).",
                config["cloud_name"])


# ---------------------------------------------------------------------------
# Funciones Públicas
# ---------------------------------------------------------------------------

def upload_image(
    file_path: Path,
    folder: str = "autosales-rpa",
    public_id: Optional[str] = None,
    auto_configure: bool = True,
) -> str:
    """Sube una imagen a Cloudinary y retorna la URL pública HTTPS.

    Args:
        file_path: Ruta local al archivo de imagen.
        folder: Carpeta destino en Cloudinary.
        public_id: ID público personalizado. Si es None, Cloudinary genera uno.
        auto_configure: Si True, configura Cloudinary automáticamente
            desde env vars antes de subir.

    Returns:
        URL pública HTTPS de la imagen subida.

    Raises:
        FileNotFoundError: Si el archivo local no existe.
        UploadError: Si ocurre un error durante la subida.
        CloudinaryConfigError: Si las credenciales son inválidas.
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Archivo no encontrado para subir: {file_path.resolve()}"
        )

    if auto_configure:
        configure_cloudinary()

    file_size_kb = file_path.stat().st_size / 1024
    logger.info(
        "Subiendo imagen a Cloudinary: %s (%.1f KB)...",
        file_path.name, file_size_kb
    )

    try:
        upload_params = {
            "folder": folder,
            "resource_type": "image",
            "overwrite": True,
        }
        if public_id:
            upload_params["public_id"] = public_id

        result = cloudinary.uploader.upload(
            str(file_path),
            **upload_params,
        )
    except Exception as exc:
        raise UploadError(
            f"Error al subir imagen a Cloudinary: {exc}"
        ) from exc

    # Validar que obtuvimos una URL HTTPS
    secure_url: str = result.get("secure_url", "")
    if not secure_url or not secure_url.startswith("https://"):
        raise UploadError(
            f"Cloudinary no retornó una URL HTTPS válida. "
            f"Respuesta: {result}"
        )

    logger.info("Imagen subida exitosamente: %s", secure_url)
    return secure_url
