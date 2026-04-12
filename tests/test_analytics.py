"""Tests para el módulo de Análisis de KPIs (core/analytics.py).

Cubre:
    - Ventas por sede
    - Top modelos
    - Distribución por segmento
    - Ventas por canal
    - Métricas escalares
    - Edge cases (DataFrame vacío, una fila)
    - Función orquestadora compute_all_kpis
"""

import pandas as pd
import pytest

from src.core.analytics import (
    calculate_sales_by_sede,
    calculate_top_models,
    calculate_segment_distribution,
    calculate_sales_by_channel,
    calculate_scalar_metrics,
    compute_all_kpis,
)


# ---------------------------------------------------------------------------
# Tests de Ventas por Sede
# ---------------------------------------------------------------------------

class TestSalesBySede:
    """Tests para calculate_sales_by_sede."""

    def test_correct_grouping(self, sample_merged_df: pd.DataFrame) -> None:
        """Debe agrupar correctamente por sede."""
        result = calculate_sales_by_sede(sample_merged_df)

        assert isinstance(result, pd.Series)
        assert len(result) > 0
        # Verificar que suma total sea correcta
        assert abs(result.sum() - sample_merged_df["Precio Venta sin IGV"].sum()) < 0.01

    def test_sorted_descending(self, sample_merged_df: pd.DataFrame) -> None:
        """Debe estar ordenado de mayor a menor facturación."""
        result = calculate_sales_by_sede(sample_merged_df)
        values = result.values.tolist()
        assert values == sorted(values, reverse=True)

    def test_all_sedes_present(self, sample_merged_df: pd.DataFrame) -> None:
        """Todas las sedes del DataFrame deben estar en el resultado."""
        result = calculate_sales_by_sede(sample_merged_df)
        expected_sedes = set(sample_merged_df["Sede"].unique())
        assert set(result.index) == expected_sedes


# ---------------------------------------------------------------------------
# Tests de Top Modelos
# ---------------------------------------------------------------------------

class TestTopModels:
    """Tests para calculate_top_models."""

    def test_returns_correct_count(self, sample_merged_df: pd.DataFrame) -> None:
        """Debe retornar máximo N modelos."""
        result = calculate_top_models(sample_merged_df, n=3)
        assert len(result) <= 3

    def test_top5_default(self, sample_merged_df: pd.DataFrame) -> None:
        """Default debe ser top 5."""
        result = calculate_top_models(sample_merged_df)
        assert len(result) <= 5

    def test_sorted_by_volume(self, sample_merged_df: pd.DataFrame) -> None:
        """Debe estar ordenado por volumen descendente."""
        result = calculate_top_models(sample_merged_df)
        values = result.values.tolist()
        assert values == sorted(values, reverse=True)

    def test_counts_are_integers(self, sample_merged_df: pd.DataFrame) -> None:
        """Los conteos deben ser enteros positivos."""
        result = calculate_top_models(sample_merged_df)
        for count in result.values:
            assert count > 0
            assert count == int(count)


# ---------------------------------------------------------------------------
# Tests de Distribución por Segmento
# ---------------------------------------------------------------------------

class TestSegmentDistribution:
    """Tests para calculate_segment_distribution."""

    def test_sums_to_100(self, sample_merged_df: pd.DataFrame) -> None:
        """Los porcentajes deben sumar ~100."""
        result = calculate_segment_distribution(sample_merged_df)
        assert abs(result.sum() - 100.0) < 0.1

    def test_all_positive(self, sample_merged_df: pd.DataFrame) -> None:
        """Todos los porcentajes deben ser positivos."""
        result = calculate_segment_distribution(sample_merged_df)
        assert all(result > 0)

    def test_fallback_to_marca(self) -> None:
        """Debe usar MARCA como fallback si no hay SEGMENTO."""
        df = pd.DataFrame({
            "MARCA": ["Toyota", "Toyota", "Hyundai"],
            "Precio Venta sin IGV": [10000, 20000, 30000],
        })
        result = calculate_segment_distribution(df)
        assert len(result) > 0

    def test_empty_when_no_column(self) -> None:
        """Debe retornar serie vacía si no hay columna de segmentación."""
        df = pd.DataFrame({
            "Precio Venta sin IGV": [10000],
        })
        result = calculate_segment_distribution(df)
        assert result.empty


# ---------------------------------------------------------------------------
# Tests de Ventas por Canal
# ---------------------------------------------------------------------------

class TestSalesByChannel:
    """Tests para calculate_sales_by_channel."""

    def test_correct_grouping(self, sample_merged_df: pd.DataFrame) -> None:
        """Debe agrupar por canal correctamente."""
        result = calculate_sales_by_channel(sample_merged_df)
        assert isinstance(result, pd.Series)
        assert abs(result.sum() - sample_merged_df["Precio Venta sin IGV"].sum()) < 0.01

    def test_empty_when_no_channel_col(self) -> None:
        """Debe retornar serie vacía si no existe columna de canal."""
        df = pd.DataFrame({
            "Sede": ["Lima"],
            "Precio Venta sin IGV": [10000],
        })
        result = calculate_sales_by_channel(df)
        assert result.empty


# ---------------------------------------------------------------------------
# Tests de Métricas Escalares
# ---------------------------------------------------------------------------

class TestScalarMetrics:
    """Tests para calculate_scalar_metrics."""

    def test_returns_all_keys(self, sample_merged_df: pd.DataFrame) -> None:
        """Debe retornar todas las métricas esperadas."""
        result = calculate_scalar_metrics(sample_merged_df)

        expected_keys = {
            "facturacion_total",
            "volumen_total",
            "clientes_unicos",
            "ticket_promedio",
        }
        assert set(result.keys()) == expected_keys

    def test_facturacion_matches_sum(self, sample_merged_df: pd.DataFrame) -> None:
        """Facturación total debe coincidir con la suma de precios."""
        result = calculate_scalar_metrics(sample_merged_df)
        expected = sample_merged_df["Precio Venta sin IGV"].sum()
        assert abs(result["facturacion_total"] - expected) < 0.01

    def test_volumen_matches_rows(self, sample_merged_df: pd.DataFrame) -> None:
        """Volumen debe coincidir con la cantidad de filas."""
        result = calculate_scalar_metrics(sample_merged_df)
        assert result["volumen_total"] == len(sample_merged_df)

    def test_clientes_unicos(self, sample_merged_df: pd.DataFrame) -> None:
        """Clientes únicos debe ser correcto."""
        result = calculate_scalar_metrics(sample_merged_df)
        expected = sample_merged_df["ID_Cliente"].nunique()
        assert result["clientes_unicos"] == expected

    def test_ticket_promedio(self, sample_merged_df: pd.DataFrame) -> None:
        """Ticket promedio = facturación / volumen."""
        result = calculate_scalar_metrics(sample_merged_df)
        expected = result["facturacion_total"] / result["volumen_total"]
        assert abs(result["ticket_promedio"] - round(expected, 2)) < 0.01

    def test_empty_dataframe(self) -> None:
        """Debe manejar DataFrame vacío sin crash."""
        df = pd.DataFrame({
            "Precio Venta sin IGV": pd.Series(dtype=float),
        })
        result = calculate_scalar_metrics(df)
        assert result["facturacion_total"] == 0.0
        assert result["volumen_total"] == 0
        assert result["ticket_promedio"] == 0.0


# ---------------------------------------------------------------------------
# Tests de compute_all_kpis
# ---------------------------------------------------------------------------

class TestComputeAllKpis:
    """Tests para la función orquestadora."""

    def test_returns_all_keys(self, sample_merged_df: pd.DataFrame) -> None:
        """Debe retornar todas las categorías de KPIs."""
        result = compute_all_kpis(sample_merged_df)

        expected_keys = {
            "ventas_por_sede",
            "top_modelos",
            "distribucion_segmento",
            "ventas_por_canal",
            "metricas",
        }
        assert set(result.keys()) == expected_keys

    def test_types(self, sample_merged_df: pd.DataFrame) -> None:
        """Cada KPI debe ser del tipo correcto."""
        result = compute_all_kpis(sample_merged_df)

        assert isinstance(result["ventas_por_sede"], pd.Series)
        assert isinstance(result["top_modelos"], pd.Series)
        assert isinstance(result["distribucion_segmento"], pd.Series)
        assert isinstance(result["ventas_por_canal"], pd.Series)
        assert isinstance(result["metricas"], dict)
