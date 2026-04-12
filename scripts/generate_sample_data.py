"""Script para generar un archivo Excel de ejemplo con datos de ventas.

Crea un archivo .xlsx con dos hojas (Ventas y Vehículos) con datos
realistas de ventas automotrices en el mercado peruano.

Uso:
    python scripts/generate_sample_data.py
    python scripts/generate_sample_data.py --output data/mi_reporte.xlsx --rows 200
"""

import argparse
import random
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Catálogos de datos
# ---------------------------------------------------------------------------

MARCAS_MODELOS = {
    "Toyota": ["Corolla", "Yaris", "RAV4", "Hilux", "Fortuner", "Rush"],
    "Hyundai": ["Accent", "Tucson", "Creta", "Santa Fe", "Venue"],
    "Kia": ["Sportage", "Seltos", "Picanto", "Cerato", "Sorento"],
    "Nissan": ["Sentra", "Versa", "Kicks", "X-Trail", "Frontier"],
    "Chevrolet": ["Onix", "Tracker", "Sail", "Groove", "N400"],
    "BMW": ["X1", "X3", "Serie 3", "Serie 5"],
    "Mercedes-Benz": ["GLA", "GLC", "Clase C", "Clase A"],
    "Suzuki": ["Swift", "Vitara", "S-Cross", "Ertiga"],
}

SEGMENTOS = {
    "Toyota": "Mainstream",
    "Hyundai": "Mainstream",
    "Kia": "Mainstream",
    "Nissan": "Mainstream",
    "Chevrolet": "Económico",
    "BMW": "Premium",
    "Mercedes-Benz": "Premium",
    "Suzuki": "Económico",
}

SEDES = [
    "Lima Centro", "Lima Norte", "Lima Sur", "Lima Este",
    "Arequipa", "Cusco", "Trujillo", "Chiclayo", "Piura",
]

CANALES = ["Presencial", "Digital", "Referidos", "Corporativo"]

PRECIOS_BASE = {
    "Económico": (35000, 65000),
    "Mainstream": (55000, 120000),
    "Premium": (150000, 350000),
}


def generate_sample_data(n_rows: int = 150, seed: int = 42) -> tuple:
    """Genera DataFrames de ejemplo para ventas y vehículos.

    Args:
        n_rows: Cantidad de registros de ventas a generar.
        seed: Semilla para reproducibilidad.

    Returns:
        Tupla (df_ventas, df_vehiculos).
    """
    random.seed(seed)
    np.random.seed(seed)

    # --- Generar catálogo de vehículos ---
    vehiculos = []
    vid = 1
    for marca, modelos in MARCAS_MODELOS.items():
        for modelo in modelos:
            vehiculos.append({
                "ID_Vehículo": f"V{vid:04d}",
                "MARCA": marca,
                "MODELO": modelo,
                "SEGMENTO": SEGMENTOS[marca],
                "Año": random.choice([2023, 2024, 2025]),
                "Cilindrada": random.choice([1.0, 1.3, 1.5, 1.6, 2.0, 2.5, 3.0]),
            })
            vid += 1

    df_vehiculos = pd.DataFrame(vehiculos)

    # --- Generar ventas ---
    ventas = []
    for i in range(n_rows):
        vehiculo = random.choice(vehiculos)
        segmento = vehiculo["SEGMENTO"]
        precio_min, precio_max = PRECIOS_BASE[segmento]

        ventas.append({
            "ID_Venta": f"VTA{i + 1:05d}",
            "ID_Vehículo": vehiculo["ID_Vehículo"],
            "Fecha": pd.Timestamp("2024-01-01") + pd.Timedelta(
                days=random.randint(0, 364)
            ),
            "Precio Venta sin IGV": round(
                random.uniform(precio_min, precio_max), 2
            ),
            "Sede": random.choice(SEDES),
            "Canal": random.choices(
                CANALES, weights=[40, 30, 15, 15]
            )[0],
            "ID_Cliente": f"CLI{random.randint(1, int(n_rows * 0.7)):05d}",
            "Vendedor": f"Vendedor_{random.randint(1, 20):02d}",
        })

    df_ventas = pd.DataFrame(ventas)

    return df_ventas, df_vehiculos


def save_to_excel(
    df_ventas: pd.DataFrame,
    df_vehiculos: pd.DataFrame,
    output_path: Path,
) -> Path:
    """Guarda los DataFrames como un archivo Excel con dos hojas.

    Args:
        df_ventas: DataFrame de ventas.
        df_vehiculos: DataFrame de vehículos.
        output_path: Ruta de salida para el .xlsx.

    Returns:
        Path al archivo creado.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df_ventas.to_excel(writer, sheet_name="Ventas", index=False)
        df_vehiculos.to_excel(writer, sheet_name="Vehículos", index=False)

    print(f"[OK] Archivo generado: {output_path}")
    print(f"     Ventas: {len(df_ventas)} registros")
    print(f"     Vehiculos: {len(df_vehiculos)} registros")

    return output_path


def main() -> None:
    """Entry point del script."""
    parser = argparse.ArgumentParser(
        description="Generador de datos de ejemplo para AutoSales-RPA"
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=Path("data/reporte_ventas.xlsx"),
        help="Ruta del archivo de salida (default: data/reporte_ventas.xlsx)",
    )
    parser.add_argument(
        "--rows", "-n",
        type=int,
        default=150,
        help="Cantidad de registros de ventas (default: 150)",
    )
    parser.add_argument(
        "--seed", "-s",
        type=int,
        default=42,
        help="Semilla para reproducibilidad (default: 42)",
    )

    args = parser.parse_args()

    df_ventas, df_vehiculos = generate_sample_data(
        n_rows=args.rows, seed=args.seed
    )
    save_to_excel(df_ventas, df_vehiculos, args.output)


if __name__ == "__main__":
    main()
