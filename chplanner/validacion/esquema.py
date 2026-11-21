"""Validación de la estructura de los ficheros JSON con su JSON Schema.

- Requisitos de un proyecto: datos/esquema_requisitos.json (esquema 1.0).
  Se comprueba al abrir y al guardar (validar_estructura_requisitos).
- Catálogo de dispositivos: datos/esquema_catalogo.json (esquema 2).
  Se comprueba al cargarlo (validar_estructura_catalogo).

Aquí solo se valida la forma del fichero. Las reglas que un esquema no puede
expresar se comprueban en datos_entrada.py (requisitos) y en catalogo.py
(catálogo).

Los mensajes de jsonschema están en inglés; se les añade en español la
posición del problema, por ejemplo:
    En «estancias[1].nombre»: '' should be non-empty

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import json

from jsonschema import Draft202012Validator

from chplanner.rutas import ruta_recurso

ESQUEMA_REQUISITOS = "datos/esquema_requisitos.json"
ESQUEMA_CATALOGO = "datos/esquema_catalogo.json"

_validadores = {}  # cada validador se crea la primera vez que se usa y luego se reutiliza


def cargar_esquema(ruta=None):
    """Lee el esquema desde un fichero JSON (por defecto, el incluido con la aplicación)."""
    if ruta is None:
        ruta = ruta_recurso(ESQUEMA_REQUISITOS)
    with open(ruta, encoding="utf-8") as fichero:
        return json.load(fichero)


def _obtener_validador(ruta_esquema):
    if ruta_esquema not in _validadores:
        _validadores[ruta_esquema] = Draft202012Validator(cargar_esquema(ruta_recurso(ruta_esquema)))
    return _validadores[ruta_esquema]


def validar_estructura_requisitos(datos):
    """Comprueba que los datos de requisitos tienen la estructura del esquema. Devuelve una lista de errores."""
    return _mensajes_de_error(_obtener_validador(ESQUEMA_REQUISITOS), datos)


def validar_estructura_catalogo(datos):
    """Comprueba que un catálogo tiene la estructura de su esquema. Devuelve la lista de errores."""
    return _mensajes_de_error(_obtener_validador(ESQUEMA_CATALOGO), datos)


def _mensajes_de_error(validador, datos):
    """Valida los datos con un validador y convierte cada error en un mensaje con su posición."""
    errores = list(validador.iter_errors(datos))
    errores.sort(key=_posicion_en_el_fichero)
    mensajes = []
    for error in errores:
        mensaje = f"En «{describir_ruta(error.absolute_path)}»: {error.message}"
        if mensaje not in mensajes:
            mensajes.append(mensaje)
    return mensajes


def _posicion_en_el_fichero(error):
    """Ruta del error como lista de textos, para ordenar los mensajes: ["estancias", "0", "nombre"].

    Se pasa todo a texto porque la ruta mezcla nombres de campos y posiciones
    de listas, y Python no puede comparar un texto con un número.
    """
    partes = []
    for parte in error.absolute_path:
        partes.append(str(parte))
    return partes


def describir_ruta(ruta):
    """Convierte la posición de un error en texto: ["estancias", 0, "nombre"] -> "estancias[1].nombre".

    Las posiciones de las listas se muestran contando desde 1, como las contaría una persona. """
    texto = ""
    for parte in ruta:
        if isinstance(parte, int):
            texto += f"[{parte + 1}]"
        elif texto == "":
            texto = parte
        else:
            texto += "." + parte
    return texto or "el fichero"
