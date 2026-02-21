@echo off
setlocal
chcp 65001 >nul

echo =======================================================
echo     INICIANDO EXTRACTOR DE COMPRA AGIL - VALPARAISO
echo =======================================================
echo.
echo Abriendo la interfaz grafica...
echo Por favor, no cierres esta ventana negra mientras usas la aplicacion.
echo.

:: Obtener la ruta donde esta este archivo .bat
set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

:: Ejecutar el script principal usando el Python global (donde están instaladas las librerías)
python app\gui_scraper.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ADVERTENCIA] La aplicacion se cerro con un error.
    echo Revisa los mensajes arriba para entender que paso.
    pause
)
