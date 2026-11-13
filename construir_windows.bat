@echo off
REM ---------------------------------------------------------------------------
REM Genera el ejecutable de Windows en dist\CHPlanner.exe
REM
REM Uso:  construir_windows.bat            -> ejecutable sin consola
REM       construir_windows.bat consola    -> ejecutable con consola (para ver errores)
REM
REM Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
REM Ingenieria Informatica de la Universidad Internacional de La Rioja (UNIR).
REM ---------------------------------------------------------------------------
setlocal
cd /d "%~dp0"

if not exist .venv (
    echo Creando entorno virtual...
    python -m venv .venv || goto :error
)
call .venv\Scripts\activate.bat || goto :error

echo Instalando dependencias...
python -m pip install --upgrade pip >nul
pip install -r requirements-dev.txt || goto :error

echo Ejecutando pruebas...
python -m pytest -q || goto :error

set VENTANA=--windowed
if /i "%1"=="consola" set VENTANA=

echo Generando ejecutable...
nicegui-pack --onefile %VENTANA% --noconfirm --clean --name "CHPlanner" --add-data "datos;datos" app.py || goto :error

echo.
echo Listo: dist\CHPlanner.exe
exit /b 0

:error
echo.
echo Se ha producido un error. Revisa los mensajes anteriores.
exit /b 1
