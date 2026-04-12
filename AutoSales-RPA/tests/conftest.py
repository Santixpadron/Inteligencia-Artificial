"""Fixtures compartidos para la suite de tests de AutoSales-RPA.

Provee DataFrames de ejemplo, directorios temporales y configuraciones
reutilizables por todos los módulos de test.
"""

import tempfile
from pathlib import Path
from typing import Dict, Any

import pandas as pd
import pytest


# ---------------------------------------------------------------------------
# Sample DataFrames
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_ventas_df() -> pd.DataFrame:
    """DataFrame de ejemplo simulando la hoja 'Ventas'."""
    return pd.DataFrame({
        "ID_Vehículo": ["V001", "V002", "V003", "V004", "V005",
                        "V001", "V003", "V002", "V005", "V004"],
        "Fecha": pd.date_range("2024-01-01", periods=10, freq="D"),
        "Precio Venta sin IGV": [
            45000.0, 32000.0, 28000.0, 55000.0, 120000.0,
            47000.0, 29000.0, 33000.0, 115000.0, 58000.0,
        ],
        "Sede": [
            "Lima Norte", "Lima Sur", "Arequipa", "Lima Norte", "Cusco",
            "Lima Norte", "Arequipa", "Lima Sur", "Cusco", "Lima Norte",
        ],
        "Canal": [
            "Presencial", "Digital", "Presencial", "Digital", "Presencial",
            "Digital", "Presencial", "Digital", "Presencial", "Digital",
        ],
        "ID_Cliente": [
            "C001", "C002", "C003", "C004", "C005",
            "C001", "C006", "C002", "C007", "C004",
        ],
    })


@pytest.fixture
def sample_vehiculos_df() -> pd.DataFrame:
    """DataFrame de ejemplo simulando la hoja 'Vehículos'."""
    return pd.DataFrame({
        "ID_Vehículo": ["V001", "V002", "V003", "V004", "V005"],
        "MARCA": ["Toyota", "Hyundai", "Kia", "BMW", "Mercedes"],
        "MODELO": ["Corolla", "Accent", "Sportage", "X3", "GLC"],
        "SEGMENTO": ["Sedán", "Sedán", "SUV", "SUV Premium", "SUV Premium"],
        "Año": [2024, 2024, 2024, 2024, 2024],
    })


@pytest.fixture
def sample_merged_df(
    sample_ventas_df: pd.DataFrame,
    sample_vehiculos_df: pd.DataFrame,
) -> pd.DataFrame:
    """DataFrame fusionado (LEFT JOIN) listo para análisis."""
    return pd.merge(
        sample_ventas_df,
        sample_vehiculos_df,
        on="ID_Vehículo",
        how="left",
    )


@pytest.fixture
def sample_kpis(sample_merged_df: pd.DataFrame) -> Dict[str, Any]:
    """KPIs pre-calculados para tests de visualización."""
    from src.core.analytics import compute_all_kpis
    return compute_all_kpis(sample_merged_df)


# ---------------------------------------------------------------------------
# Excel de Ejemplo
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_excel_path(
    sample_ventas_df: pd.DataFrame,
    sample_vehiculos_df: pd.DataFrame,
    tmp_path: Path,
) -> Path:
    """Genera un archivo Excel temporal con hojas Ventas y Vehículos."""
    excel_path = tmp_path / "test_ventas.xlsx"

    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        sample_ventas_df.to_excel(writer, sheet_name="Ventas", index=False)
        sample_vehiculos_df.to_excel(writer, sheet_name="Vehículos", index=False)

    return excel_path


@pytest.fixture
def excel_missing_columns(tmp_path: Path) -> Path:
    """Excel con columnas faltantes para test de validación."""
    excel_path = tmp_path / "bad_ventas.xlsx"

    df_ventas = pd.DataFrame({
        "ID_Vehículo": ["V001"],
        # Falta: "Fecha", "Precio Venta sin IGV", "Sede"
    })
    df_vehiculos = pd.DataFrame({
        "ID_Vehículo": ["V001"],
        "MARCA": ["Toyota"],
        # Falta: "MODELO"
    })

    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        df_ventas.to_excel(writer, sheet_name="Ventas", index=False)
        df_vehiculos.to_excel(writer, sheet_name="Vehículos", index=False)

    return excel_path


@pytest.fixture
def excel_missing_sheet(tmp_path: Path) -> Path:
    """Excel con hoja faltante para test de validación."""
    excel_path = tmp_path / "missing_sheet.xlsx"

    df = pd.DataFrame({"A": [1, 2, 3]})
    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="OtraHoja", index=False)

    return excel_path


# ---------------------------------------------------------------------------
# Directorios Temporales
# ---------------------------------------------------------------------------

@pytest.fixture
def output_dir(tmp_path: Path) -> Path:
    """Directorio temporal para output de tests."""
    out = tmp_path / "output"
    out.mkdir()
    return out
