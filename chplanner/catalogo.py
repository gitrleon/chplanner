"""Acceso al catálogo de datos de Crestron.

El catálogo está en el fichero datos/catalogo.json, fuera del código, para
poder ampliarlo o modificarlo sin tocar el resto de la aplicación (RNF-03).

En el incremento 1 solo contiene los calibres de cable del paso 1. En cada
incremento se añaden al fichero los equipos de la Tabla 5 y los límites que
necesitan sus reglas, y a esta clase los métodos para consultarlos.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import json

from chplanner.rutas import ruta_recurso


class Catalogo:
    """Envuelve el diccionario del catálogo y ofrece consultas con nombre claro."""

    def __init__(self, datos):
        self.datos = datos

    def calibres_cable(self):
        """Calibres de cable Cresnet disponibles, p. ej. ["18AWG"]."""
        calibres = []
        for cable in self.datos["sistema"]["cables"]:
            calibres.append(cable["calibre"])
        return calibres


def cargar_catalogo(ruta=None):
    """Lee el catálogo desde un fichero JSON.

    Si no se indica la ruta, se usa el catálogo incluido con la aplicación.
    Las pruebas pueden pasar otra ruta para usar un catálogo de prueba.
    """
    if ruta is None:
        ruta = ruta_recurso("datos/catalogo.json")
    with open(ruta, encoding="utf-8") as fichero:
        datos = json.load(fichero)
    return Catalogo(datos)
