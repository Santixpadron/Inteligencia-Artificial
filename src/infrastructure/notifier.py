"""Módulo de Notificaciones — Cliente Twilio WhatsApp.

Maneja el envío de reportes de ventas formateados por WhatsApp
usando la API de Twilio. Requiere una URL pública HTTPS de la imagen
(obtenida desde Cloudinary).

Typical usage:
    from src.infrastructure.notifier import send_whatsapp_report

    success = send_whatsapp_report(
        metrics=kpis["metricas"],
        image_url="https://res.cloudinary.com/.../dashboard.png",
    )
"""

import logging
import os
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------

class NotificationError(Exception):
    """Error durante el envío de notificaciones."""
    pass


class TwilioConfigError(NotificationError):
    """Error de configuración de Twilio (credenciales faltantes)."""
    pass


class InvalidURLError(NotificationError):
    """URL de imagen no válida o no HTTPS."""
    pass


# ---------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------

def validate_image_url(url: str) -> bool:
    """Valida que una URL sea HTTPS y tenga un formato válido.

    Args:
        url: URL a validar.

    Returns:
        True si la URL es válida y usa HTTPS.

    Raises:
        InvalidURLError: Si la URL no es válida o no usa HTTPS.
    """
    if not url:
        raise InvalidURLError("La URL de imagen está vacía.")

    parsed = urlparse(url)

    if parsed.scheme != "https":
        raise InvalidURLError(
            f"La URL debe usar HTTPS. Esquema recibido: '{parsed.scheme}'. "
            f"URL: {url}"
        )

    if not parsed.netloc:
        raise InvalidURLError(
            f"La URL no tiene un dominio válido: {url}"
        )

    # Validar que parece una URL de imagen
    valid_extensions = (".png", ".jpg", ".jpeg", ".gif", ".webp")
    path_lower = parsed.path.lower()
    has_valid_ext = any(path_lower.endswith(ext) for ext in valid_extensions)

    # Cloudinary y algunos CDNs no siempre incluyen extensión
    if not has_valid_ext and "cloudinary" not in parsed.netloc:
        logger.warning(
            "URL no parece contener una extensión de imagen válida: %s", url
        )

    return True


def _format_whatsapp_message(metrics: Dict[str, Any]) -> str:
    """Formatea el mensaje de WhatsApp con negritas y métricas.

    Args:
        metrics: Diccionario con métricas escalares del reporte.

    Returns:
        Mensaje formateado para WhatsApp con negritas (*texto*).
    """
    facturacion = metrics.get("facturacion_total", 0)
    volumen = metrics.get("volumen_total", 0)
    clientes = metrics.get("clientes_unicos", 0)
    ticket = metrics.get("ticket_promedio", 0)

    # Formato de moneda
    if facturacion >= 1_000_000:
        fact_str = f"S/ {facturacion / 1_000_000:.2f}M"
    else:
        fact_str = f"S/ {facturacion:,.2f}"

    message = (
        "📊 *REPORTE AUTOSALES - RESUMEN EJECUTIVO*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "\n"
        f"💰 *Facturación Total:* {fact_str}\n"
        f"🚗 *Volumen de Ventas:* {volumen:,} unidades\n"
        f"👥 *Clientes Únicos:* {clientes:,}\n"
        f"🎫 *Ticket Promedio:* S/ {ticket:,.2f}\n"
        "\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "📎 _Dashboard adjunto con detalle por sede,_\n"
        "_modelos, segmentos y canales._\n"
        "\n"
        "🤖 _Generado automáticamente por AutoSales-RPA_"
    )
    return message


# ---------------------------------------------------------------------------
# Funciones Públicas
# ---------------------------------------------------------------------------

def _get_twilio_config() -> Dict[str, Any]:
    """Obtiene la configuración de Twilio desde variables de entorno.

    Returns:
        Diccionario con account_sid, auth_token, from_number y to_numbers.

    Raises:
        TwilioConfigError: Si faltan variables de entorno críticas.
    """
    config = {
        "account_sid": os.getenv("TWILIO_ACCOUNT_SID"),
        "auth_token": os.getenv("TWILIO_AUTH_TOKEN"),
        "from_number": os.getenv("TWILIO_WHATSAPP_FROM"),
        "to_numbers_raw": os.getenv("TWILIO_WHATSAPP_TO"),
    }

    missing = [
        k for k in ["account_sid", "auth_token", "from_number", "to_numbers_raw"]
        if not config[k]
    ]
    if missing:
        raise TwilioConfigError(
            f"Configuración de Twilio incompleta. "
            f"Variables faltantes: {', '.join(missing)}. "
            f"Verificá tu archivo .env"
        )

    # Parsear múltiples destinatarios (separados por coma)
    to_numbers: List[str] = [
        num.strip()
        for num in config["to_numbers_raw"].split(",")
        if num.strip()
    ]

    if not to_numbers:
        raise TwilioConfigError(
            "No se configuraron números de destino en TWILIO_WHATSAPP_TO."
        )

    return {
        "account_sid": config["account_sid"],
        "auth_token": config["auth_token"],
        "from_number": config["from_number"],
        "to_numbers": to_numbers,
    }


def send_whatsapp_report(
    metrics: Dict[str, Any],
    image_url: Optional[str] = None,
    custom_message: Optional[str] = None,
) -> bool:
    """Envía el reporte de ventas por WhatsApp usando Twilio.

    Envía un mensaje formateado con las métricas escalares y adjunta
    la imagen del dashboard via URL pública HTTPS.

    Args:
        metrics: Diccionario con métricas escalares (output de
            ``calculate_scalar_metrics``).
        image_url: URL HTTPS pública de la imagen del dashboard (Opcional).
        custom_message: Mensaje personalizado (override del formato default).

    Returns:
        True si al menos un mensaje fue enviado exitosamente.

    Raises:
        NotificationError: Si hay errores de configuración graves.
    """
    # --- Validar URL ---
    if image_url:
        validate_image_url(image_url)

    # --- Configuración ---
    config = _get_twilio_config()

    # --- Preparar mensaje ---
    body = custom_message or _format_whatsapp_message(metrics)

    # --- Crear cliente Twilio ---
    client = Client(config["account_sid"], config["auth_token"])

    # --- Enviar a todos los destinatarios ---
    success_count = 0
    total = len(config["to_numbers"])

    for to_number in config["to_numbers"]:
        try:
            logger.info("Enviando WhatsApp a %s...", to_number)

            kwargs = {
                "body": body,
                "from_": config["from_number"],
                "to": to_number,
            }
            if image_url:
                kwargs["media_url"] = [image_url]

            message = client.messages.create(**kwargs)

            logger.info(
                "Mensaje enviado exitosamente a %s (SID: %s, Status: %s)",
                to_number, message.sid, message.status
            )
            success_count += 1

        except TwilioRestException as exc:
            logger.error(
                "Error de Twilio al enviar a %s: [%d] %s",
                to_number, exc.code, exc.msg
            )
        except Exception as exc:
            logger.error(
                "Error inesperado al enviar a %s: %s",
                to_number, str(exc)
            )

    logger.info(
        "Envío completado: %d/%d mensajes exitosos.",
        success_count, total
    )
    return success_count > 0
