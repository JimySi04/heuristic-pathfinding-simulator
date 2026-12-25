@echo off
setlocal
chcp 65001 >nul
title RobotSmart AI - Iniciando aplicación

cd /d "%~dp0"

echo ============================================================
echo   RobotSmart AI - Iniciando simulador de navegación autónoma
echo ============================================================
echo.

if not exist ".venv\Scripts\python.exe" goto :no_venv
if not exist ".venv\Scripts\activate.bat" goto :no_venv

echo [1/3] Activando entorno virtual...
call ".venv\Scripts\activate.bat"
if errorlevel 1 (
    echo [ERROR] No se pudo activar el entorno virtual .venv.
    echo Intenta ejecutar nuevamente instalar.bat.
    echo.
    pause
    exit /b 1
)

echo [2/3] Comprobando dependencias clave...
".venv\Scripts\python.exe" -c "import streamlit, plotly, numpy, pandas" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Faltan dependencias necesarias ^(streamlit, plotly, numpy, pandas^).
    echo Por favor, ejecuta primero instalar.bat para instalarlas correctamente.
    echo.
    pause
    exit /b 1
)

if not exist "app.py" (
    echo [ERROR] No se encontró el archivo principal app.py en la carpeta del proyecto.
    echo.
    pause
    exit /b 1
)

echo [3/3] Iniciando Streamlit...
echo Si el navegador no se abre automáticamente, ingresa a http://localhost:8501
echo.
".venv\Scripts\python.exe" -m streamlit run app.py
if errorlevel 1 (
    echo.
    echo [ERROR] La aplicación terminó con un error.
    echo Verifica los mensajes anteriores o vuelve a ejecutar instalar.bat.
    echo.
    pause
    exit /b 1
)

exit /b 0

:no_venv
echo [ERROR] No se encontró el entorno virtual ^(.venv^).
echo.
echo Debes ejecutar primero:
echo   instalar.bat
echo.
echo Una vez finalizada la instalación, vuelve a abrir iniciar.bat.
echo.
pause
exit /b 1
