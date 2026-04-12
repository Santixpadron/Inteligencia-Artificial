"""Tests para los módulos de Infraestructura (infrastructure/).

Cubre:
    - Uploader: Validación de archivos, mock de Cloudinary
    - Notifier: Validación de URLs, formato de mensajes, mock de Twilio
"""

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.infrastructure.uploader import (
    CloudinaryConfigError,
    UploadError,
    configure_cloudinary,
    upload_image,
)
from src.infrastructure.notifier import (
    InvalidURLError,
    TwilioConfigError,
    validate_image_url,
    send_whatsapp_report,
    _format_whatsapp_message,
)


# ===========================================================================
# Tests de Uploader (Cloudinary)
# ===========================================================================

class TestConfigureCloudinary:
    """Tests para la configuración de Cloudinary."""

    def test_missing_credentials_raises(self) -> None:
        """Debe lanzar CloudinaryConfigError sin credenciales."""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(CloudinaryConfigError, match="incompleta"):
                configure_cloudinary()

    @patch.dict(os.environ, {
        "CLOUDINARY_CLOUD_NAME": "test_cloud",
        "CLOUDINARY_API_KEY": "test_key",
        "CLOUDINARY_API_SECRET": "test_secret",
    })
    @patch("src.infrastructure.uploader.cloudinary.config")
    def test_valid_config(self, mock_config: MagicMock) -> None:
        """Debe configurar Cloudinary con credenciales válidas."""
        configure_cloudinary()
        mock_config.assert_called_once_with(
            cloud_name="test_cloud",
            api_key="test_key",
            api_secret="test_secret",
            secure=True,
        )

    @patch("src.infrastructure.uploader.cloudinary.config")
    def test_explicit_params_override_env(
        self, mock_config: MagicMock
    ) -> None:
        """Parámetros explícitos deben tener prioridad sobre env vars."""
        configure_cloudinary(
            cloud_name="explicit", api_key="key", api_secret="secret"
        )
        mock_config.assert_called_once_with(
            cloud_name="explicit",
            api_key="key",
            api_secret="secret",
            secure=True,
        )


class TestUploadImage:
    """Tests para la función upload_image."""

    def test_file_not_found(self, tmp_path: Path) -> None:
        """Debe lanzar FileNotFoundError con archivo inexistente."""
        with pytest.raises(FileNotFoundError):
            upload_image(tmp_path / "no_existe.png", auto_configure=False)

    @patch("src.infrastructure.uploader.configure_cloudinary")
    @patch("src.infrastructure.uploader.cloudinary.uploader.upload")
    def test_successful_upload(
        self,
        mock_upload: MagicMock,
        mock_config: MagicMock,
        tmp_path: Path,
    ) -> None:
        """Debe retornar URL HTTPS en upload exitoso."""
        # Crear archivo dummy
        test_file = tmp_path / "test.png"
        test_file.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)

        mock_upload.return_value = {
            "secure_url": "https://res.cloudinary.com/test/image.png",
            "public_id": "test/image",
        }

        result = upload_image(test_file)

        assert result == "https://res.cloudinary.com/test/image.png"
        mock_upload.assert_called_once()

    @patch("src.infrastructure.uploader.configure_cloudinary")
    @patch("src.infrastructure.uploader.cloudinary.uploader.upload")
    def test_upload_failure(
        self,
        mock_upload: MagicMock,
        mock_config: MagicMock,
        tmp_path: Path,
    ) -> None:
        """Debe lanzar UploadError cuando Cloudinary falla."""
        test_file = tmp_path / "test.png"
        test_file.write_bytes(b"\x89PNG\r\n\x1a\n")

        mock_upload.side_effect = Exception("Network error")

        with pytest.raises(UploadError, match="Network error"):
            upload_image(test_file)


# ===========================================================================
# Tests de Notifier (Twilio WhatsApp)
# ===========================================================================

class TestValidateImageUrl:
    """Tests para la validación de URLs."""

    def test_valid_https_url(self) -> None:
        """Debe aceptar URLs HTTPS válidas."""
        assert validate_image_url(
            "https://res.cloudinary.com/test/image.png"
        ) is True

    def test_http_rejected(self) -> None:
        """Debe rechazar URLs HTTP (no seguras)."""
        with pytest.raises(InvalidURLError, match="HTTPS"):
            validate_image_url("http://example.com/image.png")

    def test_empty_url_rejected(self) -> None:
        """Debe rechazar URLs vacías."""
        with pytest.raises(InvalidURLError, match="vacía"):
            validate_image_url("")

    def test_no_domain_rejected(self) -> None:
        """Debe rechazar URLs sin dominio."""
        with pytest.raises(InvalidURLError, match="dominio"):
            validate_image_url("https://")

    def test_local_path_rejected(self) -> None:
        """Debe rechazar rutas locales."""
        with pytest.raises(InvalidURLError):
            validate_image_url("C:/Users/user/image.png")


class TestFormatWhatsappMessage:
    """Tests para el formato del mensaje de WhatsApp."""

    def test_contains_metrics(self) -> None:
        """El mensaje debe contener todas las métricas."""
        metrics = {
            "facturacion_total": 1500000.0,
            "volumen_total": 150,
            "clientes_unicos": 120,
            "ticket_promedio": 10000.0,
        }
        message = _format_whatsapp_message(metrics)

        assert "1.50M" in message or "1,500,000" in message
        assert "150" in message
        assert "120" in message
        assert "10,000" in message or "10000" in message

    def test_contains_bold_markers(self) -> None:
        """El mensaje debe usar negritas de WhatsApp (*texto*)."""
        metrics = {
            "facturacion_total": 100.0,
            "volumen_total": 1,
            "clientes_unicos": 1,
            "ticket_promedio": 100.0,
        }
        message = _format_whatsapp_message(metrics)
        assert "*" in message  # WhatsApp bold markers

    def test_contains_emojis(self) -> None:
        """El mensaje debe incluir emojis para legibilidad."""
        metrics = {
            "facturacion_total": 0, "volumen_total": 0,
            "clientes_unicos": 0, "ticket_promedio": 0,
        }
        message = _format_whatsapp_message(metrics)
        assert "📊" in message


class TestSendWhatsappReport:
    """Tests para el envío de reportes por WhatsApp."""

    def test_invalid_url_raises(self) -> None:
        """Debe rechazar URLs no HTTPS antes de intentar enviar."""
        with pytest.raises(InvalidURLError):
            send_whatsapp_report(
                metrics={"facturacion_total": 0, "volumen_total": 0,
                         "clientes_unicos": 0, "ticket_promedio": 0},
                image_url="http://not-secure.com/image.png",
            )

    def test_missing_twilio_config(self) -> None:
        """Debe lanzar TwilioConfigError sin credenciales."""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(TwilioConfigError, match="incompleta"):
                send_whatsapp_report(
                    metrics={"facturacion_total": 0, "volumen_total": 0,
                             "clientes_unicos": 0, "ticket_promedio": 0},
                    image_url="https://example.com/image.png",
                )

    @patch.dict(os.environ, {
        "TWILIO_ACCOUNT_SID": "ACtest",
        "TWILIO_AUTH_TOKEN": "test_token",
        "TWILIO_WHATSAPP_FROM": "whatsapp:+14155238886",
        "TWILIO_WHATSAPP_TO": "whatsapp:+51999999999",
    })
    @patch("src.infrastructure.notifier.Client")
    def test_successful_send(self, mock_client_cls: MagicMock) -> None:
        """Debe enviar correctamente con config válida."""
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_message = MagicMock()
        mock_message.sid = "SM123"
        mock_message.status = "queued"
        mock_client.messages.create.return_value = mock_message

        result = send_whatsapp_report(
            metrics={
                "facturacion_total": 50000.0,
                "volumen_total": 10,
                "clientes_unicos": 8,
                "ticket_promedio": 5000.0,
            },
            image_url="https://res.cloudinary.com/test/dashboard.png",
        )

        assert result is True
        mock_client.messages.create.assert_called_once()

    @patch.dict(os.environ, {
        "TWILIO_ACCOUNT_SID": "ACtest",
        "TWILIO_AUTH_TOKEN": "test_token",
        "TWILIO_WHATSAPP_FROM": "whatsapp:+14155238886",
        "TWILIO_WHATSAPP_TO": "whatsapp:+51111111111,whatsapp:+51222222222",
    })
    @patch("src.infrastructure.notifier.Client")
    def test_multiple_recipients(self, mock_client_cls: MagicMock) -> None:
        """Debe enviar a múltiples destinatarios."""
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_message = MagicMock(sid="SM123", status="queued")
        mock_client.messages.create.return_value = mock_message

        result = send_whatsapp_report(
            metrics={
                "facturacion_total": 0, "volumen_total": 0,
                "clientes_unicos": 0, "ticket_promedio": 0,
            },
            image_url="https://example.com/img.png",
        )

        assert result is True
        assert mock_client.messages.create.call_count == 2
