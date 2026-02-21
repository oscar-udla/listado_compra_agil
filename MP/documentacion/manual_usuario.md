# Manual Técnico y de Usuario: Scraper de Compra Ágil

Este manual proporciona una guía detallada sobre el funcionamiento, mantenimiento y arquitectura del sistema de extracción de datos para Mercado Público.

## 1. Arquitectura del Sistema

El proyecto está dividido en tres áreas principales:

- **`/app`**: El motor del sistema. Contiene scripts modulares que separan la adquisición de datos de la extracción de detalles.
- **`/resultados`**: El almacenamiento de datos. Utiliza un sistema de versionamiento (`v1`, `v2`, etc.) para evitar la pérdida de información histórica.
- **`/documentacion`**: Guías y manuales de referencia.

## 2. Guía de Instalación

### Requisitos Previos
- Python 3.8 o superior.
- Conexión a internet estable (el sitio de Mercado Público es sensible a la latencia).

### Procedimiento
1. **Clonar o copiar** los archivos en una carpeta local.
2. **Crear entorno virtual**:
   ```powershell
   python -m venv .venv
   ```
3. **Activar entorno**:
   - Windows: `.venv\Scripts\activate`
4. **Instalar librerías**:
   ```powershell
   pip install -r requirements.txt
   ```
5. **Instalar motores de navegación**:
   ```powershell
   playwright install chromium
   ```

## 3. Flujo de Trabajo

### Paso 1: `download_excel.py` (Adquisición)
Este script navega a la página principal de Mercado Público, aplica filtros de región (Valparaíso) y descarga el Excel oficial.
- **¿Por qué?**: Es más rápido y seguro obtener la lista base desde el Excel oficial que scrapear miles de registros manualmente.
- **Salida**: `resultados/compra_agil_results.xlsx`.

### Paso 0: Auto-Sincronización (Integrado)
El scraper ahora ejecuta automáticamente `download_excel.py` al inicio. Esto asegura que siempre trabajes con la base de datos de Mercado Público más reciente antes de procesar.

### Paso 1: Filtrado en Tiempo Real (Integrado)
El sistema ahora detecta la hora actual y **solo procesa registros que aún no han cerrado**. 
- **¿Por qué?**: Esto evita gastar tiempo y recursos en ofertas que ya cerraron mientras el script estaba en ejecución o desde la última descarga.

### Paso 2: `scraper_compra_agil_final.py` (Extracción de Detalles)
- Procesa solo los registros "vivos" (pendientes de cierre).
- **Extracción Inteligente**: Entra al detalle y suma una columna adicional llamada `Comuna`, obtenida de manera automatizada analizando la "Dirección de entrega".
- **Resiliencia Adaptada**: Navega sobre las aplicaciones React (Single-Page Applications) de Mercado Público dentro de la misma pestaña para prevenir errores de carga.
- **Tolerancia a Fallas**: Si el sitio falla o no rinde lo suficientemente rápido, el script espera y reintenta hasta 5 veces por cada ID.

## 4. Gestión de Resultados

Los resultados se guardan con el formato:
`CompraAgil_Valparaiso_YYYY-MM-DD_HH-MM_vN.xlsx`

- **Timestamp**: Incluir la hora (`HH-MM`) permite tener múltiples ejecuciones en un mismo día sin sobrescribir datos.
- **Versiones**: Si se ejecuta el script en el mismo minuto, se incrementará la versión (`v1`, `v2`).

## 5. Resolución de Problemas (Troubleshooting)

- **Errores de Timeout**: Mercado Público a veces bloquea conexiones concurrentes o es considerablemente lento en renderizar su vista basada en React. Para mitigar esto, por defecto el script opera con una concurrencia de 1 (`MAX_CONCURRENT_PAGES = 1`) y tiempos de espera extendidos de hasta 90 segundos.
- **"No encontrado en búsqueda"**: Ocurre cuando un ID del Excel ya no está disponible en el buscador público o el sitio está bajo mantenimiento.
- **Cambios en el diseño**: Si Mercado Público cambia su interfaz, es posible que el selector `h1:has-text('cotizaciones')` deba ser actualizado en `scraper_compra_agil_final.py`.

---
*Desarrollado para automatización de Compra Ágil - 2026*
