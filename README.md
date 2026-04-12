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

## 💻 Guía de Uso Extensa

### 1. Preparación de los Datos
Para que el sistema procese tu información real (millones de dólares en ventas), debes colocar tu archivo de ventas original dentro de la carpeta `data/`.

**Requisitos del Excel:**
- El sistema cuenta con **Normalización Inteligente**, lo que significa que procesará tus columnas y pestañas sin importar si están en mayúsculas, minúsculas, con o sin tildes, o con espacios adicionales (ej: `VENTAS` y `Ventas` funcionan igual).
- El archivo debe contener al menos estas dos hojas:
  - Una hoja con las Ventas conteniendo las columnas (o similar): `ID_Vehículo`, `Fecha`, `Precio Venta sin IGV`, `Sede`, `Canal`, `Cliente`.
  - Una hoja con los Vehículos conteniendo las columnas (o similar): `ID_Vehículo`, `MARCA`, `MODELO`, `Segmento`.

Guárdalo como `data/reporte_ventas.xlsx` para una ejecución automática o pasale la ruta del tuyo.

### 2. Configurar Integraciones Externas (WhatsApp & Nubes)
El proyecto utiliza un sistema sofisticado de degradación elegante (*Graceful Degradation*). Esto significa que el procesamiento de datos y la generación de gráficos funcionales locales NO se romperán si hay fallas de red o faltan claves externas.

Para activar el full behavior:
1. Accede al archivo `.env` en la raíz (si no existe, abre el bloc de notas y crea uno tomando como base `.env.example`).
2. Agrega las credenciales de **Twilio** y el número de tu celular (formato `whatsapp:+TuE164`).
3. (Opcional) Introduce tus claves de **Cloudinary** si deseas _adjuntar_ el Dashboard gráfico en los mensajes de WhatsApp. **Importante:** Si el Cloudinary falla o no configuras claves, el resumen detallado en texto (*S/ Ventas, Top Modelos*) **SÍ se enviará a tu WhatsApp** como respaldo. (La imagen es 100% opcional).

### 3. Ejecución del Pipeline

**Ejecución estándar silenciosa (Toma el default en data/):**
```bash
python -m src.main
```

**Ejecución apuntando a un archivo custom de otro mes:**
```bash
python -m src.main --excel "data/historico_2024_completo.xlsx"
```

### 4. Resultados y Auditoría
1. **Archivo de Registro**: En la consola se volcará el log detallado paso a paso. Todo quedará grabado de forma permanente en `output/rpa_sales.log` para auditoría técnica.
2. **Dashboard Gráfico**: Visualiza visualmente si se creó `output/dashboard_resumen.png` a nivel local (resolución 5400x3600px en 300 PPI).
3. **Notificación Directa**: Abre tu app de WhatsApp, ¡tendrás tu *Executive Summary* corporativo en tiempo real!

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
