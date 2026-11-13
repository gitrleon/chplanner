"""Rutas de recursos y carpetas de trabajo.

Cuando la aplicación se empaqueta con PyInstaller (nicegui-pack), los ficheros
de datos se descomprimen en una carpeta temporal indicada por ``sys._MEIPASS``.
Estas funciones ocultan esa diferencia al resto del código.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import sys
from pathlib import Path

NOMBRE_CARPETA_USUARIO = "CHPlanner"


def ruta_base():
    """Carpeta raíz de la aplicación, tanto en desarrollo como empaquetada."""
    empaquetada = getattr(sys, "_MEIPASS", None)
    if empaquetada:
        return Path(empaquetada)
    return Path(__file__).resolve().parent.parent


def ruta_recurso(relativa):
    """Ruta absoluta de un recurso incluido con la aplicación (p. ej. datos/catalogo.json)."""
    return ruta_base() / relativa


def carpeta_proyectos():
    """Carpeta del usuario donde se guardan los proyectos. Se crea si no existe."""
    carpeta = Path.home() / NOMBRE_CARPETA_USUARIO / "proyectos"
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta
