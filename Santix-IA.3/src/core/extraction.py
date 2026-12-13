"""Módulo de Extracción y Limpieza de Datos.

Responsable de cargar los reportes de ventas automotrices desde archivos
Excel (.xlsx), realizar la fusión (LEFT JOIN) entre las hojas de datos
y validar la integridad de las columnas críticas.

Typical usage:
    from src.core.extraction import load_and_merge_sales_data
    from pathlib import Path

    df = load_and_merge_sales_data(Path("data/reporte_ventas.xlsx"))
"""

import logging
import unicodedata
from pathlib import Path
from typing import List, Optional

import pandas as pd

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------

class DataExtractionError(Exception):
    """Error genérico durante la extracción de datos."""
    pass


class MissingColumnsError(DataExtractionError):
    """Se levanta cuando faltan columnas críticas en el DataFrame."""

    def __init__(self, missing: List[str], sheet: str) -> None:
        self.missing = missing
        self.sheet = sheet
        super().__init__(
            f"Columnas faltantes en hoja '{sheet}': {', '.join(missing)}"
        )


class SheetNotFoundError(DataExtractionError):
    """Se levanta cuando una hoja requerida no existe en el Excel."""

    def __init__(self, sheet_name: str, available: List[str]) -> None:
        self.sheet_name = sheet_name
        self.available = available
        super().__init__(
            f"Hoja '{sheet_name}' no encontrada. "
            f"Hojas disponibles: {', '.join(available)}"
        )


# ---------------------------------------------------------------------------
# Columnas Requeridas
# ---------------------------------------------------------------------------

VENTAS_REQUIRED_COLS: List[str] = [
    "ID_Vehículo",
    "Fecha",
    "Precio Venta sin IGV",
    "Sede",
]

VEHICULOS_REQUIRED_COLS: List[str] = [
    "ID_Vehículo",
    "MARCA",
    "MODELO",
]


# ---------------------------------------------------------------------------
# Funciones Públicas
# ---------------------------------------------------------------------------

def normalize_name(s: str) -> str:
    """Normaliza quitando acentos, espacios extra y pasando a mayúsculas."""
    if pd.isna(s):
        return ""
    s = str(s).strip().upper()
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode("utf-8")


ALL_EXPECTED_COLS = (
    VENTAS_REQUIRED_COLS + VEHICULOS_REQUIRED_COLS + ["Canal", "Cliente", "Segmento"]
)
STANDARD_COLS_MAP = {normalize_name(c): c for c in ALL_EXPECTED_COLS}


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Renombra las columnas del DataFrame usando el mapeo estándar."""
    mapper = {}
    for col in df.columns:
        norm = normalize_name(col)
        mapper[col] = STANDARD_COLS_MAP.get(norm, col)
    return df.rename(columns=mapper)


def validate_columns(
    df: pd.DataFrame,
    required: List[str],
    sheet_name: str,
) -> None:
    """Valida que el DataFrame contenga las columnas requeridas.

    Args:
        df: DataFrame a validar.
        required: Lista de nombres de columnas que deben existir.
        sheet_name: Nombre de la hoja (para mensajes de error).

    Raises:
        MissingColumnsError: Si faltan una o más columnas requeridas.
    """
    existing = set(df.columns)
    missing = [col for col in required if col not in existing]
    if missing:
        raise MissingColumnsError(missing=missing, sheet=sheet_name)


def load_and_merge_sales_data(
    file_path: Path,
    ventas_sheet: str = "Ventas",
    vehiculos_sheet: str = "Vehículos",
    join_key: str = "ID_Vehículo",
    extra_ventas_cols: Optional[List[str]] = None,
    extra_vehiculos_cols: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Carga y fusiona los datos de ventas y vehículos desde un archivo Excel.

    Lee las hojas ``Ventas`` y ``Vehículos``, valida columnas críticas y
    realiza un LEFT JOIN en la columna ``ID_Vehículo``.

    Args:
        file_path: Ruta al archivo Excel (.xlsx).
        ventas_sheet: Nombre de la hoja de ventas.
        vehiculos_sheet: Nombre de la hoja de vehículos.
        join_key: Columna utilizada para el merge.
        extra_ventas_cols: Columnas adicionales a validar en Ventas.
        extra_vehiculos_cols: Columnas adicionales a validar en Vehículos.

    Returns:
        DataFrame fusionado con los datos de ambas hojas.

    Raises:
        FileNotFoundError: Si el archivo no existe.
        DataExtractionError: Si hay errores de lectura o validación.
        MissingColumnsError: Si faltan columnas críticas.
        SheetNotFoundError: Si una hoja requerida no existe.
    """
    file_path = Path(file_path)

    # --- Validar existencia del archivo ---
    if not file_path.exists():
        raise FileNotFoundError(
            f"Archivo no encontrado: {file_path.resolve()}"
        )

    if not file_path.suffix.lower() in (".xlsx", ".xls"):
        raise DataExtractionError(
            f"Formato de archivo no soportado: {file_path.suffix}. "
            f"Se esperaba .xlsx o .xls"
        )

    logger.info("Cargando archivo Excel: %s", file_path.name)

    try:
        excel_file = pd.ExcelFile(file_path, engine="openpyxl")
    except Exception as exc:
        raise DataExtractionError(
            f"Error al abrir el archivo Excel: {exc}"
        ) from exc

    # --- Validar existencia de hojas ---
    available_sheets = excel_file.sheet_names
    avail_norm = {normalize_name(s): s for s in available_sheets}

    ventas_norm = normalize_name(ventas_sheet)
    if ventas_norm not in avail_norm:
        raise SheetNotFoundError(ventas_sheet, available_sheets)
    actual_ventas_sheet = avail_norm[ventas_norm]

    vehiculos_norm = normalize_name(vehiculos_sheet)
    if vehiculos_norm not in avail_norm:
        raise SheetNotFoundError(vehiculos_sheet, available_sheets)
    actual_vehiculos_sheet = avail_norm[vehiculos_norm]

    # --- Leer hojas ---
    logger.info("Leyendo hoja '%s'...", actual_ventas_sheet)
    df_ventas: pd.DataFrame = pd.read_excel(
        excel_file, sheet_name=actual_ventas_sheet
    )
    df_ventas = standardize_columns(df_ventas)
    logger.info(
        "  -> %d filas, %d columnas cargadas.",
        len(df_ventas), len(df_ventas.columns)
    )

    logger.info("Leyendo hoja '%s'...", actual_vehiculos_sheet)
    df_vehiculos: pd.DataFrame = pd.read_excel(
        excel_file, sheet_name=actual_vehiculos_sheet
    )
    df_vehiculos = standardize_columns(df_vehiculos)
    logger.info(
        "  -> %d filas, %d columnas cargadas.",
        len(df_vehiculos), len(df_vehiculos.columns)
    )

    # --- Validar columnas críticas ---
    ventas_req = list(VENTAS_REQUIRED_COLS)
    if extra_ventas_cols:
        ventas_req.extend(extra_ventas_cols)
    validate_columns(df_ventas, ventas_req, ventas_sheet)

    vehiculos_req = list(VEHICULOS_REQUIRED_COLS)
    if extra_vehiculos_cols:
        vehiculos_req.extend(extra_vehiculos_cols)
    validate_columns(df_vehiculos, vehiculos_req, vehiculos_sheet)

    # --- LEFT JOIN ---
    logger.info("Realizando LEFT JOIN en columna '%s'...", join_key)
    df_merged: pd.DataFrame = pd.merge(
        df_ventas,
        df_vehiculos,
        on=join_key,
        how="left",
        suffixes=("", "_vehiculo"),
    )

    # --- Limpieza básica ---
    rows_before = len(df_merged)
    df_merged = df_merged.dropna(subset=[join_key])
    rows_after = len(df_merged)

    if rows_before != rows_after:
        logger.warning(
            "Se eliminaron %d filas con '%s' nulo.",
            rows_before - rows_after, join_key
        )

    logger.info(
        "Merge completado: %d filas, %d columnas.",
        len(df_merged), len(df_merged.columns)
    )

    return df_merged
