"""Tests para el módulo de Visualización (core/visualization.py).

Cubre:
    - Generación exitosa del PNG
    - Resolución correcta (DPI)
    - Creación automática de directorios
    - Manejo de datos vacíos
"""

from pathlib import Path
from typing import Any, Dict

import pandas as pd
import pytest

from src.core.visualization import generate_dashboard


# ---------------------------------------------------------------------------
# Tests de Generación de Dashboard
# ---------------------------------------------------------------------------

class TestGenerateDashboard:
    """Tests para la función generate_dashboard."""

    def test_creates_png_file(
        self, sample_kpis: Dict[str, Any], output_dir: Path
    ) -> None:
        """Debe generar un archivo PNG en el directorio de salida."""
        result = generate_dashboard(sample_kpis, output_dir)

        assert result.exists()
        assert result.suffix == ".png"
        assert result.stat().st_size > 0

    def test_default_filename(
        self, sample_kpis: Dict[str, Any], output_dir: Path
    ) -> None:
        """El nombre por defecto debe ser dashboard_resumen.png."""
        result = generate_dashboard(sample_kpis, output_dir)
        assert result.name == "dashboard_resumen.png"

    def test_custom_filename(
        self, sample_kpis: Dict[str, Any], output_dir: Path
    ) -> None:
        """Debe respetar un nombre de archivo personalizado."""
        result = generate_dashboard(
            sample_kpis, output_dir, filename="mi_dashboard.png"
        )
        assert result.name == "mi_dashboard.png"

    def test_creates_output_dir(
        self, sample_kpis: Dict[str, Any], tmp_path: Path
    ) -> None:
        """Debe crear el directorio de salida si no existe."""
        new_dir = tmp_path / "nuevo" / "subdirectorio"
        assert not new_dir.exists()

        result = generate_dashboard(sample_kpis, new_dir)

        assert new_dir.exists()
        assert result.exists()

    def test_returns_path_object(
        self, sample_kpis: Dict[str, Any], output_dir: Path
    ) -> None:
        """Debe retornar un Path object."""
        result = generate_dashboard(sample_kpis, output_dir)
        assert isinstance(result, Path)

    def test_high_dpi(
        self, sample_kpis: Dict[str, Any], output_dir: Path
    ) -> None:
        """El PNG debe ser de alta resolución (archivo grande por DPI alto)."""
        result = generate_dashboard(sample_kpis, output_dir, dpi=300)

        # Con DPI 300 y figsize 18x12, el archivo debería ser >100KB
        file_size_kb = result.stat().st_size / 1024
        assert file_size_kb > 50  # Mínimo razonable

    def test_handles_empty_kpis(self, output_dir: Path) -> None:
        """Debe generar el dashboard incluso con KPIs vacíos."""
        empty_kpis: Dict[str, Any] = {
            "ventas_por_sede": pd.Series(dtype=float),
            "top_modelos": pd.Series(dtype=float),
            "distribucion_segmento": pd.Series(dtype=float),
            "ventas_por_canal": pd.Series(dtype=float),
            "metricas": {
                "facturacion_total": 0,
                "volumen_total": 0,
                "clientes_unicos": 0,
                "ticket_promedio": 0,
            },
        }

        result = generate_dashboard(empty_kpis, output_dir)
        assert result.exists()

    def test_no_matplotlib_figures_leaked(
        self, sample_kpis: Dict[str, Any], output_dir: Path
    ) -> None:
        """No debe dejar figuras abiertas en Matplotlib (memory leak)."""
        import matplotlib.pyplot as plt

        figs_before = len(plt.get_fignums())
        generate_dashboard(sample_kpis, output_dir)
        figs_after = len(plt.get_fignums())

        assert figs_after == figs_before, (
            f"Se filtraron {figs_after - figs_before} figuras de matplotlib"
        )
