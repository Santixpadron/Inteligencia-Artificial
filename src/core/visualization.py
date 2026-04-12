"""Módulo de Visualización — Generación de Dashboard Profesional.

Genera un dashboard visual de 2×2 subplots con los KPIs de ventas
automotrices, usando Matplotlib y Seaborn para un acabado profesional.

Typical usage:
    from src.core.visualization import generate_dashboard
    from pathlib import Path

    dashboard_path = generate_dashboard(kpis, Path("output"))
"""

import logging
from pathlib import Path
from typing import Any, Dict, Optional

import matplotlib
matplotlib.use("Agg")  # Backend sin GUI — seguro para servers/scripts

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import pandas as pd

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuración de Estilo
# ---------------------------------------------------------------------------

# Paleta corporativa premium
COLORS = {
    "primary": "#1E3A5F",      # Azul corporativo oscuro
    "secondary": "#4A90D9",    # Azul medio
    "accent": "#F5A623",       # Dorado/ámbar
    "success": "#27AE60",      # Verde éxito
    "danger": "#E74C3C",       # Rojo alerta
    "background": "#F8F9FA",   # Gris muy claro
    "text": "#2C3E50",         # Gris oscuro texto
    "grid": "#E0E0E0",        # Gris grid
}

# Paleta para gráficos de barras (degradado corporativo)
BAR_PALETTE = [
    "#1E3A5F", "#2E5A8F", "#4A90D9", "#6BB3E0",
    "#8ECAE6", "#A8D8EA", "#B5E2F0", "#C3ECF8",
]

# Paleta para pie chart (diversa y distinguible)
PIE_PALETTE = [
    "#1E3A5F", "#4A90D9", "#F5A623", "#27AE60",
    "#E74C3C", "#9B59B6", "#1ABC9C", "#E67E22",
    "#2ECC71", "#3498DB",
]


def _format_currency(value: float) -> str:
    """Formatea un valor numérico como moneda peruana (Soles).

    Args:
        value: Valor numérico a formatear.

    Returns:
        String formateado, ej: "S/ 1,234,567".
    """
    if value >= 1_000_000:
        return f"S/ {value / 1_000_000:.1f}M"
    elif value >= 1_000:
        return f"S/ {value / 1_000:.0f}K"
    return f"S/ {value:,.0f}"


def _apply_global_style() -> None:
    """Aplica la configuración global de estilo a Matplotlib/Seaborn."""
    sns.set_theme(style="whitegrid", font_scale=1.0)
    plt.rcParams.update({
        "figure.facecolor": COLORS["background"],
        "axes.facecolor": "#FFFFFF",
        "axes.edgecolor": COLORS["grid"],
        "axes.labelcolor": COLORS["text"],
        "xtick.color": COLORS["text"],
        "ytick.color": COLORS["text"],
        "text.color": COLORS["text"],
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "Arial", "Helvetica", "DejaVu Sans"],
        "axes.grid": True,
        "grid.alpha": 0.3,
        "grid.color": COLORS["grid"],
    })


# ---------------------------------------------------------------------------
# Subplots individuales
# ---------------------------------------------------------------------------

def _plot_sales_by_sede(
    ax: plt.Axes,
    data: pd.Series,
) -> None:
    """Dibuja gráfico de barras verticales para ventas por sede.

    Args:
        ax: Eje de Matplotlib donde dibujar.
        data: Serie con sedes (index) y facturación (values).
    """
    if data.empty:
        ax.text(0.5, 0.5, "Sin datos de sedes", ha="center", va="center",
                transform=ax.transAxes, fontsize=12, color="#999")
        ax.set_title("Ventas por Sede", fontweight="bold", fontsize=13)
        return

    colors = BAR_PALETTE[:len(data)]
    bars = ax.bar(range(len(data)), data.values, color=colors, edgecolor="white",
                  linewidth=0.5, width=0.7)

    # Etiquetas de valor sobre las barras
    for bar, val in zip(bars, data.values):
        ax.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height(),
            _format_currency(val),
            ha="center", va="bottom", fontsize=8, fontweight="bold",
            color=COLORS["primary"],
        )

    ax.set_xticks(range(len(data)))
    ax.set_xticklabels(data.index, rotation=30, ha="right", fontsize=9)
    ax.set_title("Ventas por Sede", fontweight="bold", fontsize=13, pad=12)
    ax.set_ylabel("Facturación (S/)", fontsize=10)
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: _format_currency(x))
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def _plot_top_models(
    ax: plt.Axes,
    data: pd.Series,
) -> None:
    """Dibuja gráfico de barras horizontales para top modelos.

    Args:
        ax: Eje de Matplotlib donde dibujar.
        data: Serie con modelos (index) y cantidad vendida (values).
    """
    if data.empty:
        ax.text(0.5, 0.5, "Sin datos de modelos", ha="center", va="center",
                transform=ax.transAxes, fontsize=12, color="#999")
        ax.set_title("Top 5 Modelos", fontweight="bold", fontsize=13)
        return

    # Invertir para que el #1 quede arriba
    data_sorted = data.sort_values(ascending=True)
    colors = list(reversed(BAR_PALETTE[:len(data_sorted)]))

    bars = ax.barh(range(len(data_sorted)), data_sorted.values, color=colors,
                   edgecolor="white", linewidth=0.5, height=0.6)

    # Etiquetas de valor
    for bar, val in zip(bars, data_sorted.values):
        ax.text(
            bar.get_width() + 0.3, bar.get_y() + bar.get_height() / 2,
            f"{int(val)} uds", ha="left", va="center",
            fontsize=9, fontweight="bold", color=COLORS["primary"],
        )

    ax.set_yticks(range(len(data_sorted)))
    ax.set_yticklabels(data_sorted.index, fontsize=9)
    ax.set_title("Top 5 Modelos Mas Vendidos", fontweight="bold",
                 fontsize=13, pad=12)
    ax.set_xlabel("Unidades Vendidas", fontsize=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def _plot_segment_distribution(
    ax: plt.Axes,
    data: pd.Series,
) -> None:
    """Dibuja gráfico de torta para distribución por segmento.

    Args:
        ax: Eje de Matplotlib donde dibujar.
        data: Serie con segmentos (index) y porcentajes (values).
    """
    if data.empty:
        ax.text(0.5, 0.5, "Sin datos de segmentos", ha="center", va="center",
                transform=ax.transAxes, fontsize=12, color="#999")
        ax.set_title("Distribución por Segmento", fontweight="bold", fontsize=13)
        return

    colors = PIE_PALETTE[:len(data)]
    explode = [0.03] * len(data)  # Ligera separación entre segmentos

    wedges, texts, autotexts = ax.pie(
        data.values,
        labels=data.index,
        colors=colors,
        autopct="%1.1f%%",
        startangle=140,
        explode=explode,
        pctdistance=0.75,
        textprops={"fontsize": 8},
    )

    # Estilizar porcentajes
    for autotext in autotexts:
        autotext.set_fontweight("bold")
        autotext.set_fontsize(8)
        autotext.set_color("white")

    ax.set_title("Distribucion por Segmento", fontweight="bold",
                 fontsize=13, pad=12)


def _plot_sales_by_channel(
    ax: plt.Axes,
    data: pd.Series,
) -> None:
    """Dibuja gráfico de barras verticales para ventas por canal.

    Args:
        ax: Eje de Matplotlib donde dibujar.
        data: Serie con canales (index) y facturación (values).
    """
    if data.empty:
        ax.text(0.5, 0.5, "Sin datos de canales", ha="center", va="center",
                transform=ax.transAxes, fontsize=12, color="#999")
        ax.set_title("Ventas por Canal", fontweight="bold", fontsize=13)
        return

    colors = [COLORS["secondary"], COLORS["accent"], COLORS["success"],
              COLORS["danger"], COLORS["primary"]][:len(data)]

    bars = ax.bar(range(len(data)), data.values, color=colors, edgecolor="white",
                  linewidth=0.5, width=0.6)

    for bar, val in zip(bars, data.values):
        ax.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height(),
            _format_currency(val),
            ha="center", va="bottom", fontsize=8, fontweight="bold",
            color=COLORS["primary"],
        )

    ax.set_xticks(range(len(data)))
    ax.set_xticklabels(data.index, rotation=15, ha="right", fontsize=9)
    ax.set_title("Ventas por Canal", fontweight="bold", fontsize=13, pad=12)
    ax.set_ylabel("Facturación (S/)", fontsize=10)
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: _format_currency(x))
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


# ---------------------------------------------------------------------------
# Dashboard Principal
# ---------------------------------------------------------------------------

def generate_dashboard(
    kpis: Dict[str, Any],
    output_dir: Path,
    filename: str = "dashboard_resumen.png",
    dpi: int = 300,
    figsize: tuple = (18, 12),
) -> Path:
    """Genera el dashboard completo de 2×2 subplots y lo guarda como PNG.

    Args:
        kpis: Diccionario de KPIs (output de ``compute_all_kpis``).
        output_dir: Directorio donde guardar el PNG.
        filename: Nombre del archivo de salida.
        dpi: Resolución en puntos por pulgada.
        figsize: Tamaño de la figura en pulgadas (ancho, alto).

    Returns:
        Path al archivo PNG generado.

    Raises:
        OSError: Si no se puede crear el directorio o escribir el archivo.
    """
    _apply_global_style()

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / filename

    logger.info("Generando dashboard (%dx%d px, %d DPI)...",
                figsize[0] * dpi, figsize[1] * dpi, dpi)

    fig, axes = plt.subplots(2, 2, figsize=figsize)

    # --- Header con métricas escalares ---
    metricas = kpis.get("metricas", {})
    header_text = (
        f"REPORTE DE VENTAS AUTOMOTRICES  |  "
        f"Facturación Total: {_format_currency(metricas.get('facturacion_total', 0))}  |  "
        f"Volumen: {metricas.get('volumen_total', 0):,} uds  |  "
        f"Clientes: {metricas.get('clientes_unicos', 0):,}  |  "
        f"Ticket Promedio: {_format_currency(metricas.get('ticket_promedio', 0))}"
    )
    fig.suptitle(
        header_text,
        fontsize=12, fontweight="bold", color=COLORS["primary"],
        y=0.98,
    )

    # --- Subplots ---
    _plot_sales_by_sede(axes[0, 0], kpis.get("ventas_por_sede", pd.Series()))
    _plot_top_models(axes[0, 1], kpis.get("top_modelos", pd.Series()))
    _plot_segment_distribution(axes[1, 0], kpis.get("distribucion_segmento", pd.Series()))
    _plot_sales_by_channel(axes[1, 1], kpis.get("ventas_por_canal", pd.Series()))

    # --- Layout y guardado ---
    plt.tight_layout(rect=[0, 0, 1, 0.95])

    fig.savefig(
        output_path,
        dpi=dpi,
        bbox_inches="tight",
        facecolor=fig.get_facecolor(),
        edgecolor="none",
    )
    plt.close(fig)  # Liberar memoria

    file_size_kb = output_path.stat().st_size / 1024
    logger.info(
        "Dashboard guardado: %s (%.1f KB)",
        output_path, file_size_kb
    )
    return output_path
