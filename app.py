"""Punto de entrada de la aplicación.

Uso:
    python app.py              -> abre la aplicación en su propia ventana (modo escritorio)
    python app.py --navegador  -> abre la aplicación en el navegador (útil si el modo
                                  escritorio da problemas)

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import argparse
from multiprocessing import freeze_support

from nicegui import app, native, ui

from chplanner.dominio.catalogo import cargar_catalogo
from chplanner.interfaz.ventana import TITULO, registrar_paginas
from chplanner.rutas import carpeta_proyectos
from chplanner.servicio_proyecto import ServicioProyecto


def leer_argumentos():
    parser = argparse.ArgumentParser(description=TITULO)
    parser.add_argument(
        "--navegador", action="store_true", help="abrir en el navegador en lugar de en una ventana propia"
    )
    return parser.parse_args()


# Se preparan las piezas de la aplicación y se unen entre sí:
# catálogo -> servicio del proyecto -> interfaz
catalogo = cargar_catalogo()
servicio = ServicioProyecto(catalogo, carpeta_proyectos())
registrar_paginas(servicio)

if __name__ == "__main__":
    freeze_support()  # necesario para que funcione el ejecutable creado con PyInstaller
    argumentos = leer_argumentos()
    if argumentos.navegador:
        ui.run(title=TITULO, reload=False, language="es", port=native.find_open_port(), show=True)
    else:
        # La ventana se abre maximizada para que se vean todos los controles sin redimensionarla.
        # window_size es el tamaño que toma si el usuario la restaura, y min_size el mínimo
        # por debajo del cual las pantallas dejan de verse bien.
        app.native.window_args["maximized"] = False
        app.native.window_args["min_size"] = (1200, 800)
        ui.run(
            title=TITULO,
            reload=False,
            language="es",
            port=native.find_open_port(),
            native=True,
            window_size=(1440, 980),
        )
