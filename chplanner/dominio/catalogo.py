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
from chplanner.validacion.esquema import validar_estructura_catalogo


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


class ErrorCatalogo(Exception):
    """El catálogo no se puede usar: no es JSON válido o no cumple su esquema."""

    def __init__(self, errores):
        super().__init__("El catálogo no es válido:\n" + "\n".join(errores))
        self.errores = errores


def cargar_catalogo(ruta=None):
    """Lee el catálogo desde un fichero JSON y comprueba su estructura con datos/esquema_catalogo.json
     

    Si hay errores, lanza ErrorCatalogo con todos ellos. Si no se indica la
    ruta, se usa el catálogo incluido con la aplicación; las pruebas pueden
    pasar otra ruta para usar un catálogo de prueba.
    """
    if ruta is None:
        ruta = ruta_recurso("datos/catalogo.json")
    try:
        with open(ruta, encoding="utf-8") as fichero:
            datos = json.load(fichero)
    except json.JSONDecodeError as error:
        raise ErrorCatalogo([f"El fichero no es un JSON válido (línea {error.lineno}): {error.msg}"]) from error
    errores = validar_estructura_catalogo(datos)
    if errores:
        raise ErrorCatalogo(errores)
    return Catalogo(datos)