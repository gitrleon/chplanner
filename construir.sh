#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Genera el ejecutable en macOS o Linux (dist/CHPlanner).
#
# Uso:  ./construir.sh           -> aplicación sin consola
#       ./construir.sh consola   -> con consola (para ver errores)
#
# Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
# Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
# ---------------------------------------------------------------------------
set -euo pipefail
cd "$(dirname "$0")"

[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip > /dev/null
pip install -r requirements-dev.txt
python -m pytest -q

VENTANA="--windowed"
[ "${1:-}" = "consola" ] && VENTANA=""

nicegui-pack --onefile $VENTANA --noconfirm --clean --name "CHPlanner" --add-data "datos:datos" app.py
echo "Listo: dist/CHPlanner"
