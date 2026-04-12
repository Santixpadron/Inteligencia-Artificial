"""AutoSales-RPA — Orquestador Principal.

Pipeline completo de procesamiento de ventas automotrices:
    1. Cargar variables de entorno
    2. Configurar logging dual (consola + archivo)
    3. Extraer y fusionar datos del Excel
    4. Calcular KPIs de negocio
    5. Generar dashboard visual (PNG)
    6. Subir imagen a Cloudinary (URL pública)
    7. Enviar reporte por WhatsApp (Twilio)

Uso:
    python -m src.main
    python -m src.main --excel data/mi_reporte.xlsx
"""

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Paths del proyecto (pathlib para cross-platform)
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"
LOG_FILE = OUTPUT_DIR / "rpa_sales.log"
DEFAULT_EXCEL = DATA_DIR / "reporte_ventas.xlsx"


# ---------------------------------------------------------------------------
# Logging Setup
# ---------------------------------------------------------------------------

def setup_logging(log_file: Path = LOG_FILE) -> logging.Logger:
    """Configura el sistema de logging dual (consola + archivo).

    Args:
        log_file: Ruta al archivo de log.

    Returns:
        Logger raíz configurado.
    """
    log_file.parent.mkdir(parents=True, exist_ok=True)

    # Formatter con timestamp, nivel y módulo
    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Handler: Archivo (append mode)
    file_handler = logging.FileHandler(
        log_file, mode="a", encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(fmt)

    # Handler: Consola (colores via nivel)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(fmt)

    # Configurar logger raíz
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # Evitar duplicados si se llama múltiples veces
    if not root_logger.handlers:
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)

    return root_logger


# ---------------------------------------------------------------------------
# Pipeline Principal
# ---------------------------------------------------------------------------

def run_pipeline(excel_path: Optional[Path] = None) -> int:
    """Ejecuta el pipeline completo de AutoSales-RPA.

    Cada paso está envuelto en try-except para garantizar
    graceful degradation: si un paso falla, loguea el error
    y continúa (o termina limpiamente) sin hacer crash.

    Args:
        excel_path: Ruta al archivo Excel. Si es None, usa el default.

    Returns:
        Código de salida (0=éxito, 1=error parcial, 2=error crítico).
    """
    # ===== PASO 0: Entorno y Logging =====
    load_dotenv(PROJECT_ROOT / ".env")
    logger = setup_logging()

    logger.info("=" * 70)
    logger.info(">> AutoSales-RPA -- Inicio de ejecucion")
    logger.info("   Timestamp: %s", datetime.now().isoformat())
    logger.info("   Project Root: %s", PROJECT_ROOT)
    logger.info("=" * 70)

    excel_file = excel_path or DEFAULT_EXCEL
    exit_code = 0

    # ===== PASO 1: Extracción de Datos =====
    try:
        logger.info("--- PASO 1/5: Extraccion de Datos ---")
        from src.core.extraction import load_and_merge_sales_data

        df = load_and_merge_sales_data(excel_file)
        logger.info("Datos cargados: %d filas × %d columnas", *df.shape)

    except FileNotFoundError as exc:
        logger.critical("Archivo Excel no encontrado: %s", exc)
        logger.info("Tip: Colocá tu archivo .xlsx en '%s'", DATA_DIR)
        return 2

    except Exception as exc:
        logger.critical("Error crítico en extracción: %s", exc, exc_info=True)
        return 2

    # ===== PASO 2: Análisis de KPIs =====
    try:
        logger.info("--- PASO 2/5: Calculo de KPIs ---")
        from src.core.analytics import compute_all_kpis

        kpis = compute_all_kpis(df)
        metricas = kpis["metricas"]

        logger.info(
            "KPIs calculados — Facturación: S/%.2f | Volumen: %d",
            metricas["facturacion_total"],
            metricas["volumen_total"],
        )

    except Exception as exc:
        logger.critical("Error crítico en análisis: %s", exc, exc_info=True)
        return 2

    # ===== PASO 3: Generación de Dashboard =====
    dashboard_path: Optional[Path] = None
    try:
        logger.info("--- PASO 3/5: Generacion de Dashboard ---")
        from src.core.visualization import generate_dashboard

        dashboard_path = generate_dashboard(kpis, OUTPUT_DIR)
        logger.info("Dashboard generado: %s", dashboard_path)

    except Exception as exc:
        logger.error("Error al generar dashboard: %s", exc, exc_info=True)
        exit_code = 1

    # ===== PASO 4: Subida a Cloudinary =====
    image_url: Optional[str] = None
    if dashboard_path and dashboard_path.exists():
        try:
            logger.info("--- PASO 4/5: Subida a Cloudinary ---")
            from src.infrastructure.uploader import upload_image

            image_url = upload_image(dashboard_path)
            logger.info("Imagen subida — URL: %s", image_url)

        except Exception as exc:
            logger.warning(
                "No se pudo subir la imagen a Cloudinary: %s. "
                "El dashboard fue generado localmente en: %s",
                exc, dashboard_path
            )
            exit_code = 1
    else:
        logger.warning(
            "PASO 4 omitido: No hay dashboard para subir."
        )
        exit_code = 1

    # ===== PASO 5: Envío por WhatsApp =====
    if image_url:
        try:
            logger.info("--- PASO 5/5: Envio por WhatsApp ---")
            from src.infrastructure.notifier import send_whatsapp_report

            success = send_whatsapp_report(
                metrics=metricas,
                image_url=image_url,
            )

            if success:
                logger.info("[OK] Reporte enviado exitosamente por WhatsApp.")
            else:
                logger.warning("[WARN] No se pudo enviar a ningun destinatario.")
                exit_code = 1

        except Exception as exc:
            logger.warning(
                "Error al enviar WhatsApp: %s. "
                "El dashboard está disponible localmente y en Cloudinary.",
                exc
            )
            exit_code = 1
    else:
        logger.warning(
            "PASO 5 omitido: No hay URL de imagen para enviar."
        )
        exit_code = 1

    # ===== Resumen Final =====
    logger.info("=" * 70)
    if exit_code == 0:
        logger.info("[OK] Pipeline completado exitosamente (todos los pasos OK).")
    elif exit_code == 1:
        logger.info(
            "[WARN] Pipeline completado con advertencias. "
            "Algunos pasos opcionales fallaron."
        )
    else:
        logger.info("[ERROR] Pipeline terminado con errores criticos.")

    logger.info("   Log guardado en: %s", LOG_FILE)
    logger.info("=" * 70)

    return exit_code


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------

def main() -> None:
    """Entry point con soporte de argumentos CLI."""
    parser = argparse.ArgumentParser(
        description="AutoSales-RPA — Sistema de Reporte Automatizado de Ventas",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Ejemplos:\n"
            "  python -m src.main\n"
            "  python -m src.main --excel data/ventas_marzo.xlsx\n"
        ),
    )
    parser.add_argument(
        "--excel",
        type=Path,
        default=None,
        help="Ruta al archivo Excel de ventas (default: data/reporte_ventas.xlsx)",
    )

    args = parser.parse_args()
    exit_code = run_pipeline(excel_path=args.excel)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
