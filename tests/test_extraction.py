"""Tests para el módulo de Extracción de Datos (core/extraction.py).

Cubre:
    - Carga exitosa de Excel con hojas válidas
    - LEFT JOIN correcto entre Ventas y Vehículos
    - Validación de columnas faltantes
    - Archivo inexistente
    - Hojas faltantes
"""

from pathlib import Path

import pandas as pd
import pytest

from src.core.extraction import (
    DataExtractionError,
    MissingColumnsError,
    SheetNotFoundError,
    load_and_merge_sales_data,
    validate_columns,
)


# ---------------------------------------------------------------------------
# Tests de validate_columns
# ---------------------------------------------------------------------------

class TestValidateColumns:
    """Tests para la función validate_columns."""

    def test_valid_columns_pass(self, sample_ventas_df: pd.DataFrame) -> None:
        """No debe lanzar excepción cuando todas las columnas existen."""
        validate_columns(
            sample_ventas_df,
            ["ID_Vehículo", "Fecha", "Precio Venta sin IGV"],
            "Ventas"
        )

    def test_missing_columns_raises(self, sample_ventas_df: pd.DataFrame) -> None:
        """Debe lanzar MissingColumnsError con las columnas faltantes."""
        with pytest.raises(MissingColumnsError) as exc_info:
            validate_columns(
                sample_ventas_df,
                ["ID_Vehículo", "Columna_Inexistente", "Otra_Columna"],
                "Ventas"
            )

        assert "Columna_Inexistente" in str(exc_info.value)
        assert "Otra_Columna" in str(exc_info.value)
        assert exc_info.value.sheet == "Ventas"

    def test_missing_columns_list(self, sample_ventas_df: pd.DataFrame) -> None:
        """Debe reportar exactamente las columnas faltantes."""
        with pytest.raises(MissingColumnsError) as exc_info:
            validate_columns(
                sample_ventas_df,
                ["ID_Vehículo", "XYZ"],
                "Test"
            )
        assert exc_info.value.missing == ["XYZ"]


# ---------------------------------------------------------------------------
# Tests de load_and_merge_sales_data
# ---------------------------------------------------------------------------

class TestLoadAndMerge:
    """Tests para la función principal de extracción."""

    def test_successful_load(self, sample_excel_path: Path) -> None:
        """Debe cargar y fusionar correctamente un Excel válido."""
        df = load_and_merge_sales_data(sample_excel_path)

        assert isinstance(df, pd.DataFrame)
        assert len(df) == 10  # 10 ventas en el fixture
        assert "MARCA" in df.columns  # Columna del JOIN
        assert "MODELO" in df.columns

    def test_left_join_preserves_all_sales(
        self, sample_excel_path: Path
    ) -> None:
        """El LEFT JOIN debe preservar todas las filas de ventas."""
        df = load_and_merge_sales_data(sample_excel_path)
        assert len(df) == 10

    def test_left_join_adds_vehicle_info(
        self, sample_excel_path: Path
    ) -> None:
        """El JOIN debe agregar info de vehículos a las ventas."""
        df = load_and_merge_sales_data(sample_excel_path)

        # V001 = Toyota Corolla
        v001_rows = df[df["ID_Vehículo"] == "V001"]
        assert all(v001_rows["MARCA"] == "Toyota")
        assert all(v001_rows["MODELO"] == "Corolla")

    def test_file_not_found(self, tmp_path: Path) -> None:
        """Debe lanzar FileNotFoundError con archivo inexistente."""
        fake_path = tmp_path / "no_existe.xlsx"
        with pytest.raises(FileNotFoundError):
            load_and_merge_sales_data(fake_path)

    def test_missing_columns_in_ventas(
        self, excel_missing_columns: Path
    ) -> None:
        """Debe lanzar MissingColumnsError si faltan columnas en Ventas."""
        with pytest.raises(MissingColumnsError) as exc_info:
            load_and_merge_sales_data(excel_missing_columns)

        assert exc_info.value.sheet == "Ventas"

    def test_missing_sheet(self, excel_missing_sheet: Path) -> None:
        """Debe lanzar SheetNotFoundError si falta una hoja."""
        with pytest.raises(SheetNotFoundError) as exc_info:
            load_and_merge_sales_data(excel_missing_sheet)

        assert "Ventas" in str(exc_info.value)

    def test_invalid_extension(self, tmp_path: Path) -> None:
        """Debe rechazar archivos que no sean .xlsx/.xls."""
        bad_file = tmp_path / "data.csv"
        bad_file.write_text("a,b,c\n1,2,3")

        with pytest.raises(DataExtractionError, match="no soportado"):
            load_and_merge_sales_data(bad_file)

    def test_merged_columns_include_both_sheets(
        self, sample_excel_path: Path
    ) -> None:
        """El DataFrame resultante debe tener columnas de ambas hojas."""
        df = load_and_merge_sales_data(sample_excel_path)

        # Columnas de Ventas
        assert "Precio Venta sin IGV" in df.columns
        assert "Sede" in df.columns

        # Columnas de Vehículos
        assert "MARCA" in df.columns
        assert "SEGMENTO" in df.columns
