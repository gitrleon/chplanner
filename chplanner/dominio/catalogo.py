"""Acceso al catálogo de datos de Crestron.

El catálogo está en el fichero datos/catalogo.json, fuera del código, para
poder ampliarlo o modificarlo sin tocar el resto de la aplicación (RNF-03).

La clase Catalogo envuelve los datos del fichero y ofrece un método para cada
consulta, de modo que el resto de la aplicación no depende de cómo está
organizado el JSON. Al cargarlo se comprueba su estructura con
datos/esquema_catalogo.json.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import json

from chplanner.rutas import ruta_recurso
from chplanner.validacion.esquema import validar_estructura_catalogo


class Catalogo:
    """Gestiona el diccionario del catálogo y proporciona métodos para consultar sus datos."""

    def __init__(self, datos):
        self.datos = datos

    # ---- Sistema / tipos de cables  ----------------------
    def calibres_cable(self):
        """Calibres de cable Cresnet disponibles, p. ej. ["18AWG"]."""
        calibres = []
        for cable in self.datos["sistema"]["cables"]:
            calibres.append(cable["calibre"])
        return calibres

    # ----- Funciones y tipos de carga  --------------------
    def funciones(self):
        """Identificadores de las funciones, en el orden del fichero."""
        return list(self.datos["funciones"].keys())

    def existe_funcion(self, funcion):
        """True si la función está en el catálogo."""
        return funcion in self.datos["funciones"]

    def nombre_funcion(self, funcion):
        """Nombre para mostrar en pantalla, p. ej. "Iluminación no regulable"."""
        return self.datos["funciones"][funcion]["nombre"]

    def tipos(self, funcion):
        """Tipos de carga de una función: {identificador: nombre para mostrar}."""
        return self.datos["funciones"][funcion]["tipos"]

    def existe_tipo(self, funcion, tipo):
        """True si la función existe y admite ese tipo de carga."""
        return self.existe_funcion(funcion) and tipo in self.tipos(funcion)

    def tipo_por_defecto(self, funcion):
        """El primer tipo de la función: el que aparece seleccionado al añadir una carga."""
        return list(self.tipos(funcion).keys())[0]

    def requiere_potencia(self, funcion):
        """True si las cargas de la función necesitan la potencia (iluminación); False en los motores."""
        return self.datos["funciones"][funcion]["requiere_potencia"]

    def prefijo_nombre(self, funcion):
        """Inicio del nombre automático de las cargas: "Luz on/off" da "Luz on/off 1", "Luz on/off 2"..."""
        return self.datos["funciones"][funcion]["prefijo_nombre"]

    def computo_en_procesador(self, funcion):
        """Categoría del procesador en la que cuentan las cargas de la función, p. ej. "cargas_iluminacion"."""
        return self.datos["funciones"][funcion]["computo_en_procesador"]

    # --- Procesadores y módulos ----------------------------------------------

    def categorias_procesador(self):
        """Categorías que limitan al procesador: {"estancias": "Estancias", ...}."""
        return self.datos["procesadores"]["categorias"]

    def modulos(self):
        """Lista de módulos del catálogo, cada uno con su modelo, función, canales y límites."""
        return self.datos["modulos"]

    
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