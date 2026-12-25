@echo off
setlocal
chcp 65001 >nul
title RobotSmart AI - Instalador

cd /d "%~dp0"

echo ============================================================
echo   RobotSmart AI - Instalador de entorno y dependencias
echo ============================================================
echo.

echo [1/6] Comprobando instalación de Python...
set "PYTHON_CMD="
python -c "import sys" >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=python"
) else (
    py -3 -c "import sys" >nul 2>&1
    if not errorlevel 1 (
        set "PYTHON_CMD=py -3"
    )
)

if not defined PYTHON_CMD (
    echo [ERROR] No se encontró Python en el sistema.
    echo.
    echo Por favor, descarga e instala Python 3.11 o 3.12 desde:
    echo   https://www.python.org/downloads/
    echo.
    echo IMPORTANTE: Durante la instalación, marca la casilla:
    echo   [X] Add Python to PATH
    echo.
    echo Una vez instalado Python, vuelve a ejecutar este archivo.
    echo.
    pause
    exit /b 1
)

echo [2/6] Verificando versión de Python detectada...
%PYTHON_CMD% --version
if errorlevel 1 (
    echo [ERROR] No se pudo verificar la versión de Python.
    echo.
    pause
    exit /b 1
)
echo.

echo [3/6] Preparando entorno virtual ^(.venv^)...
if not exist ".venv\Scripts\python.exe" (
    echo Creando entorno virtual en .venv...
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] No se pudo crear el entorno virtual .venv.
        echo Verifica que tu instalación de Python incluya el módulo venv.
        echo.
        pause
        exit /b 1
    )
) else (
    echo Entorno virtual .venv ya existe. Se reutilizará.
)
echo.

echo [4/6] Activando entorno virtual...
if not exist ".venv\Scripts\activate.bat" (
    echo [ERROR] No se encontró .venv\Scripts\activate.bat.
    echo Elimina la carpeta .venv y vuelve a ejecutar instalar.bat.
    echo.
    pause
    exit /b 1
)
call ".venv\Scripts\activate.bat"
if errorlevel 1 (
    echo [ERROR] No se pudo activar el entorno virtual.
    echo.
    pause
    exit /b 1
)
echo.

echo [5/6] Actualizando pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 (
    echo [ERROR] Falló al actualizar pip. Revisa tu conexión a Internet.
    echo.
    pause
    exit /b 1
)
echo.

echo [6/6] Instalando dependencias desde requirements.txt...
if not exist "requirements.txt" (
    echo [ERROR] No se encontró el archivo requirements.txt en el proyecto.
    echo.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Ocurrió un problema al instalar las dependencias.
    echo Revisa tu conexión a Internet e inténtalo de nuevo.
    echo.
    pause
    exit /b 1
)
echo.

echo ============================================================
echo   Instalación completada correctamente.
echo ============================================================
echo.
echo Para iniciar RobotSmart AI, haz doble clic en:
echo   iniciar.bat
echo.
pause
exit /b 0
