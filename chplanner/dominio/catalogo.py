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

    def resistencia_cable(self, calibre):
        """Valor R (ohmios) de la fórmula de longitud de una subred para un calibre (regla RC-05)."""
        for cable in self.datos["sistema"]["cables"]:
            if cable["calibre"] == calibre:
                return cable["resistencia_ohm"]
        raise KeyError(f"El calibre {calibre} no está en el catálogo.")

    def parametros_cresnet(self):
        """Constantes de la red Cresnet: fórmula de longitud, longitud agregada máxima y umbral de aviso."""
        return self.datos["cresnet"]

    def fuente(self):
        """Fuente de alimentación Cresnet: modelo, potencia y margen de seguridad."""
        return self.datos["fuente"]

    def bridge(self):
        """Bridge Ethernet-Cresnet: modelo, número de subredes y dispositivos por subred."""
        return self.datos["bridge"]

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

    @staticmethod
    def _capacidad_procesador(procesador):
        """Suma de los límites de un procesador: sirve para ordenarlos de menor a mayor."""
        return sum(procesador["limites"].values())

    def procesadores(self):
        """Procesadores ordenados de menor a mayor capacidad (regla RS-02).

        La capacidad es la suma de sus límites. Se ordenan aquí, en lugar de
        confiar en el orden del fichero, para que reordenar el catálogo no
        cambie el procesador elegido.
        """
        return sorted(self.datos["procesadores"]["modelos"], key=self._capacidad_procesador)

    def categorias_procesador(self):
        """Categorías que limitan al procesador: {"estancias": "Estancias", ...}."""
        return self.datos["procesadores"]["categorias"]

    def nombre_categoria(self, categoria):
        """Nombre para mostrar de una categoría del procesador, p. ej. "Bridges cableados"."""
        return self.categorias_procesador()[categoria]

    def modulos(self):
        """Lista de módulos del catálogo, cada uno con su modelo, función, canales y límites."""
        return self.datos["modulos"]

    def modulos_para(self, funcion):
        """Módulos del catálogo que pueden controlar una función."""
        resultado = []
        for modulo in self.modulos():
            if modulo["funcion"] == funcion:
                resultado.append(modulo)
        return resultado

    def potencia_minima_canal(self, funcion, tipo):
        """Potencia mínima que admite un canal para ese tipo de carga (regla RD-05), o 0 si no hay mínimo.

        Si varios módulos controlan la función, se toma el mínimo más bajo: el
        del módulo que admite cargas más pequeñas.
        """
        minimos = []
        for modulo in self.modulos_para(funcion):
            limites = modulo.get("limites_canal", {}).get(tipo, {})
            minimos.append(limites.get("potencia_minima_w", 0))
        if not minimos:
            return 0
        return min(minimos)

    def descripcion_equipo(self, modelo):
        """Descripción de cualquier equipo del catálogo a partir de su modelo, para mostrarla junto a él."""
        equipos = self.procesadores() + [self.bridge(), self.fuente()] + self.modulos()
        for equipo in equipos:
            if equipo["modelo"] == modelo:
                return equipo["descripcion"]
        raise KeyError(f"El modelo {modelo} no está en el catálogo")

    # --- Comprobación de referencias -----------------------------------------
    def comprobar_referencias(self):
        """Comprueba que las referencias entre las distintas secciones del catálogo son válidas.

        El esquema comprueba la forma de cada sección por separado, pero no si
        un nombre escrito en una sección existe en otra. Se comprueba que:
        - la categoría en la que computa cada función está en procesadores.categorias.
        - cada procesador tiene un límite para cada categoría, y ninguno más.
        - la función de cada módulo existe en funciones;
        - los tipos de los límites de canal de un módulo existen en su función.

        Devuelve la lista de errores (vacía si todo es correcto). Se llama después
        de validar la estructura, así que da por hecho que todos los campos existen.
        """
        errores = []
        categorias = self.categorias_procesador()

        for funcion in self.funciones():
            categoria = self.computo_en_procesador(funcion)
            if categoria not in categorias:
                errores.append(
                    f"La función «{funcion}» computa en «{categoria}», que no está en procesadores.categorias."
                )

        for procesador in self.datos["procesadores"]["modelos"]:
            if set(procesador["limites"]) != set(categorias):
                errores.append(
                    f"Los límites del procesador {procesador['modelo']} no coinciden con procesadores.categorias."
                )

        for modulo in self.modulos():
            funcion = modulo["funcion"]
            if not self.existe_funcion(funcion):
                errores.append(f"El módulo {modulo['modelo']} es para la función «{funcion}», que no existe.")
                continue  # sin función no se pueden comprobar sus tipos
            for tipo in modulo.get("limites_canal", {}):
                if not self.existe_tipo(funcion, tipo):
                    errores.append(f"El módulo {modulo['modelo']} tiene límites para el tipo «{tipo}», que no existe.")

        return errores


class ErrorCatalogo(Exception):
    """El catálogo no se puede usar: no es JSON válido, no cumple su esquema o tiene referencias que no existen."""

    def __init__(self, errores):
        super().__init__("El catálogo no es válido:\n" + "\n".join(errores))
        self.errores = errores


def cargar_catalogo(ruta=None):
    """Lee el catálogo desde un fichero JSON y lo valida antes de usarlo.

    La validación tiene dos niveles:
    1. Estructura: el fichero cumple datos/esquema_catalogo.json.
    2. Referencias: los nombres que unas secciones usan para referirse a otras
       existen (Catalogo.comprobar_referencias). Solo se comprueban si la
       estructura es correcta, porque dan por hecho que los campos existen.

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
    catalogo = Catalogo(datos)
    errores = catalogo.comprobar_referencias()
    if errores:
        raise ErrorCatalogo(errores)
    return catalogo
