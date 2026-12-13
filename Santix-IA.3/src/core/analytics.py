"""Módulo de Análisis de Negocio y Cálculo de KPIs.

Contiene funciones puras (sin side effects) para calcular los indicadores
clave de rendimiento (KPIs) a partir del DataFrame de ventas fusionado.

Typical usage:
    from src.core.analytics import compute_all_kpis

    kpis = compute_all_kpis(df_merged)
"""

import logging
from typing import Any, Dict

import pandas as pd

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# KPIs Individuales
# ---------------------------------------------------------------------------

def calculate_sales_by_sede(df: pd.DataFrame) -> pd.Series:
    """Calcula la facturación total agrupada por sede.

    Args:
        df: DataFrame con al menos columnas 'Sede' y 'Precio Venta sin IGV'.

    Returns:
        Serie indexada por sede con la suma de facturación,
        ordenada de mayor a menor.
    """
    result: pd.Series = (
        df.groupby("Sede")["Precio Venta sin IGV"]
        .sum()
        .sort_values(ascending=False)
    )
    logger.debug("Ventas por sede calculadas (%d sedes).", len(result))
    return result


def calculate_top_models(df: pd.DataFrame, n: int = 5) -> pd.Series:
    """Calcula los N modelos más vendidos por volumen de unidades.

    Args:
        df: DataFrame con al menos la columna 'MODELO'.
        n: Cantidad de modelos a retornar (default: 5).

    Returns:
        Serie indexada por modelo con el conteo de ventas,
        limitada a los top N.
    """
    result: pd.Series = (
        df["MODELO"]
        .value_counts()
        .head(n)
    )
    logger.debug("Top %d modelos calculados.", n)
    return result


def calculate_segment_distribution(
    df: pd.DataFrame,
    segment_col: str = "SEGMENTO",
) -> pd.Series:
    """Calcula la distribución porcentual de ventas por segmento.

    Si la columna de segmento no existe, intenta usar 'Tipo_Cliente'
    como fallback. Si tampoco existe, usa 'MARCA' como proxy.

    Args:
        df: DataFrame fuente.
        segment_col: Nombre de la columna de segmentación.

    Returns:
        Serie con porcentajes por segmento (suman ~100).
    """
    # Fallback columns si la principal no existe
    fallback_cols = [segment_col, "Tipo_Cliente", "MARCA"]

    col_to_use = None
    for col in fallback_cols:
        if col in df.columns:
            col_to_use = col
            break

    if col_to_use is None:
        logger.warning(
            "No se encontró columna de segmentación. "
            "Columnas intentadas: %s. Retornando serie vacía.",
            fallback_cols
        )
        return pd.Series(dtype=float)

    if col_to_use != segment_col:
        logger.info(
            "Usando '%s' como proxy de segmentación (columna '%s' no encontrada).",
            col_to_use, segment_col
        )

    result: pd.Series = (
        df[col_to_use]
        .value_counts(normalize=True)
        .mul(100)
        .round(2)
    )
    logger.debug("Distribución por segmento calculada (%d categorías).", len(result))
    return result


def calculate_sales_by_channel(
    df: pd.DataFrame,
    channel_col: str = "Canal",
) -> pd.Series:
    """Calcula la facturación total agrupada por canal de venta.

    Si la columna de canal no existe, intenta usar 'Tipo_Venta' o
    'Canal_Venta' como fallback.

    Args:
        df: DataFrame fuente.
        channel_col: Nombre de la columna de canal.

    Returns:
        Serie indexada por canal con facturación total.
    """
    fallback_cols = [channel_col, "Tipo_Venta", "Canal_Venta"]

    col_to_use = None
    for col in fallback_cols:
        if col in df.columns:
            col_to_use = col
            break

    if col_to_use is None:
        logger.warning(
            "No se encontró columna de canal de venta. "
            "Columnas intentadas: %s. Retornando serie vacía.",
            fallback_cols
        )
        return pd.Series(dtype=float)

    if col_to_use != channel_col:
        logger.info(
            "Usando '%s' como proxy de canal (columna '%s' no encontrada).",
            col_to_use, channel_col
        )

    result: pd.Series = (
        df.groupby(col_to_use)["Precio Venta sin IGV"]
        .sum()
        .sort_values(ascending=False)
    )
    logger.debug("Ventas por canal calculadas (%d canales).", len(result))
    return result


def calculate_scalar_metrics(df: pd.DataFrame) -> Dict[str, Any]:
    """Calcula métricas escalares globales del reporte.

    Args:
        df: DataFrame fusionado de ventas.

    Returns:
        Diccionario con:
            - facturacion_total: Suma total de 'Precio Venta sin IGV'.
            - volumen_total: Cantidad total de unidades vendidas.
            - clientes_unicos: Cantidad de clientes/IDs únicos.
            - ticket_promedio: Facturación promedio por venta.
    """
    facturacion: float = float(df["Precio Venta sin IGV"].sum())
    volumen: int = len(df)

    # Intentar diferentes columnas para clientes
    client_col = None
    for col in ["ID_Cliente", "Cliente", "RUC", "DNI"]:
        if col in df.columns:
            client_col = col
            break

    clientes: int = int(df[client_col].nunique()) if client_col else volumen
    ticket_promedio: float = facturacion / volumen if volumen > 0 else 0.0

    metrics: Dict[str, Any] = {
        "facturacion_total": facturacion,
        "volumen_total": volumen,
        "clientes_unicos": clientes,
        "ticket_promedio": round(ticket_promedio, 2),
    }

    logger.info(
        "Métricas escalares: Facturación=S/%.2f | Volumen=%d | Clientes=%d",
        facturacion, volumen, clientes
    )
    return metrics


# ---------------------------------------------------------------------------
# Orquestador de KPIs
# ---------------------------------------------------------------------------

def compute_all_kpis(df: pd.DataFrame) -> Dict[str, Any]:
    """Calcula todos los KPIs del reporte de ventas.

    Función conveniente que ejecuta todos los cálculos individuales
    y retorna un diccionario consolidado.

    Args:
        df: DataFrame fusionado con datos de ventas y vehículos.

    Returns:
        Diccionario con todas las métricas y series calculadas:
            - ventas_por_sede (pd.Series)
            - top_modelos (pd.Series)
            - distribucion_segmento (pd.Series)
            - ventas_por_canal (pd.Series)
            - metricas (dict con escalares)
    """
    logger.info("Iniciando cálculo de KPIs...")

    kpis: Dict[str, Any] = {
        "ventas_por_sede": calculate_sales_by_sede(df),
        "top_modelos": calculate_top_models(df, n=5),
        "distribucion_segmento": calculate_segment_distribution(df),
        "ventas_por_canal": calculate_sales_by_channel(df),
        "metricas": calculate_scalar_metrics(df),
    }

    logger.info("Cálculo de KPIs completado exitosamente.")
    return kpis
