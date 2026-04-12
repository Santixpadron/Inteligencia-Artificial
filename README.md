# 🚗 AutoSales-RPA

**Sistema automatizado de procesamiento de ventas automotrices, generación de dashboards y distribución por WhatsApp.**

![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.0+-green?logo=pandas&logoColor=white)
![Twilio](https://img.shields.io/badge/Twilio-WhatsApp-red?logo=twilio&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-pytest-yellow?logo=pytest&logoColor=white)

## 📋 Descripción

AutoSales-RPA es un pipeline de automatización que:

1. **Extrae** datos de ventas desde archivos Excel (.xlsx) con dos hojas (Ventas + Vehículos)
2. **Analiza** KPIs de negocio: facturación por sede, top modelos, segmentación, canales
3. **Genera** un dashboard visual profesional (PNG) con 4 gráficos
4. **Sube** la imagen a Cloudinary (URL pública HTTPS)
5. **Distribuye** el reporte por WhatsApp vía Twilio a los stakeholders

## 🏗️ Arquitectura

```
AutoSales-RPA/
├── src/
│   ├── core/                    # Lógica de negocio (pura, sin side effects)
│   │   ├── extraction.py        # Carga, validación y merge de datos
│   │   ├── analytics.py         # Cálculo de KPIs
│   │   └── visualization.py     # Generación de dashboard
│   ├── infrastructure/          # Servicios externos (desacoplados)
│   │   ├── uploader.py          # Cliente Cloudinary
│   │   └── notifier.py          # Cliente Twilio WhatsApp
│   └── main.py                  # Orquestador del pipeline
├── tests/                       # Suite completa de tests
├── scripts/                     # Utilidades
│   └── generate_sample_data.py  # Generador de data de ejemplo
├── data/                        # Archivos Excel de entrada
├── output/                      # Dashboard PNG + logs
├── .env.example                 # Plantilla de variables de entorno
└── requirements.txt             # Dependencias
```

> **Principio:** Screaming Architecture — la estructura del proyecto grita su propósito. `core/` contiene lógica de negocio pura; `infrastructure/` contiene clientes de servicios externos. Si mañana cambiás Twilio por Telegram, solo tocás `notifier.py`.

## 🚀 Instalación

### 1. Clonar y crear entorno virtual

```bash
git clone <repo-url>
cd AutoSales-RPA
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Configurar variables de entorno

```bash
copy .env.example .env
# Editar .env con tus credenciales de Twilio y Cloudinary
```

### 4. Generar datos de ejemplo (opcional)

```bash
python scripts/generate_sample_data.py
# → Genera data/reporte_ventas.xlsx con 150 registros
```

## 💻 Uso

### Ejecución básica

```bash
python -m src.main
```

### Con archivo Excel personalizado

```bash
python -m src.main --excel data/ventas_marzo.xlsx
```

### Solo generar dashboard (sin WhatsApp)

Si no configurás las variables de Twilio/Cloudinary en `.env`, el pipeline genera el dashboard localmente y loguea warnings (no crashea).

## 📊 KPIs Calculados

| KPI | Descripción |
|---|---|
| Ventas por Sede | Facturación total agrupada por ubicación |
| Top 5 Modelos | Vehículos más vendidos por volumen |
| Distribución por Segmento | % de ventas por tipo de vehículo |
| Ventas por Canal | Facturación por canal de venta |
| Métricas Escalares | Facturación total, volumen, clientes únicos, ticket promedio |

## 🧪 Tests

```bash
# Ejecutar toda la suite
python -m pytest tests/ -v

# Con cobertura
python -m pytest tests/ -v --cov=src --cov-report=term-missing
```

## 🔐 Seguridad

- **Zero hardcoded secrets**: Todas las credenciales en `.env` (nunca en el código)
- **Validación HTTPS**: URLs verificadas antes del envío a Twilio
- **Graceful degradation**: Si WhatsApp falla, el pipeline continúa sin crash
- **Cross-platform paths**: `pathlib` en todo el proyecto

## 📄 Licencia

MIT License
