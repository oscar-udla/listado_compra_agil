# Mercado Público - Scraper Compra Ágil (Valparaíso)

Este proyecto automatiza la extracción y procesamiento de oportunidades de "Compra Ágil" de Mercado Público, enfocándose en la **Región de Valparaíso** y capturando el número exacto de cotizaciones recibidas para las ofertas que cierran hoy.

## 📁 Estructura del Proyecto

- **`/app`**: Scripts de ejecución.
  - `download_excel.py`: Descarga la base de datos completa de Mercado Público filtrada por región.
  - `scraper_compra_agil_final.py`: Procesa cada ID, entra al detalle y extrae el contador de cotizaciones.
- **`/resultados`**: Carpeta de salida de datos.
  - Reportes finales con formato `CompraAgil_Valparaiso_YYYY-MM-DD_HH-MM_vN.csv/xlsx`.
  - `compra_agil_results.xlsx`: Base de datos cruda de respaldo.
- **`/documentacion`**: Guías y manuales de referencia.
  - `manual_usuario.md`: Manual detallado de arquitectura, instalación y uso.
- **`requirements.txt`**: Lista de dependencias necesarias.

## 🛠️ Instalación y Configuración

1. **Entorno Virtual (Recomendado):**
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```

2. **Instalar Dependencias:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configurar Playwright:**
   ```powershell
   playwright install chromium
   ```

## 🚀 Modo de Uso

El proceso se realiza en dos pasos:

### Paso 1: Obtener la base de datos
Ejecuta el script de descarga para obtener las ofertas vigentes de Valparaíso:
```powershell
python app/download_excel.py
```
*Este paso genera `resultados/compra_agil_results.xlsx`.*

### Paso 2: Extraer detalles de cotizaciones
Ejecuta el scraper para procesar las ofertas que cierran hoy y capturar el texto *"Se han recibido X cotizaciones"*:
```powershell
python app/scraper_compra_agil_final.py
```
*Este paso genera los reportes finales en la carpeta `/resultados`.*

## ✨ Características Principales
- **Resiliencia:** Sistema de reintentos automático (5 intentos), esperas extendidas y manejo de aplicaciones de página única (SPA/React) para combatir la inestabilidad del sitio.
- **Estabilidad:** Procesamiento secuencial (1 por 1) para garantizar que Mercado Público no bloquee la conexión ni genere errores de timeout.
- **Claridad:** Separación automática de fecha y hora de cierre.
- **Datos Geográficos:** Extracción automática de la 'Comuna' a partir de la dirección de entrega de cada cotización.
- **Precisión:** Captura exacta de los selectores de la nueva interfaz de Mercado Público.
