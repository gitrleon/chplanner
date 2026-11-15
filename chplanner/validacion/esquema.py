"""Validación de la estructura del fichero de requisitos con su JSON Schema.

El esquema está en datos/esquema_requisitos.json y describe la forma que
debe tener el fichero: qué campos existen, de qué tipo son, qué valores
admiten y cómo se escriben los identificadores (E01, U01, C001...).

La validación se hace en dos niveles:

1. Estructura (este módulo): el fichero tiene la forma del esquema 1.0. Se
   comprueba con la biblioteca jsonschema al abrir y al guardar un fichero.
2. Contenido (datos_entrada.py): reglas que un esquema no puede expresar, como
   que no haya dos estancias con el mismo nombre o que una carga use una
   ubicación que existe.

La biblioteca jsonschema escribe sus mensajes en inglés. No se traducen,
porque estos errores solo aparecen al abrir un fichero que no ha creado la
aplicación o que se ha editado a mano (flujo alternativo A2): el uso normal
se valida antes en pantalla con datos_entrada.py. A cada mensaje se le añade en
español la posición del problema, por ejemplo:
    En «estancias[1].nombre»: '' should be non-empty

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import json

from jsonschema import Draft202012Validator

from chplanner.rutas import ruta_recurso

_validador = None  # se crea la primera vez que se usa y se reutiliza


def cargar_esquema(ruta=None):
    """Lee el esquema desde un fichero JSON (por defecto, el incluido con la aplicación)."""
    if ruta is None:
        ruta = ruta_recurso("datos/esquema_requisitos.json")
    with open(ruta, encoding="utf-8") as fichero:
        return json.load(fichero)


def _obtener_validador():
    global _validador
    if _validador is None:
        _validador = Draft202012Validator(cargar_esquema())
    return _validador


def validar_estructura(datos):
    """Comprueba que unos datos tienen la estructura del esquema.

    Devuelve una lista de mensajes de error, vacía si todo es correcto. Cada
    mensaje indica dónde está el problema. Se ordenan según su posición en el fichero.
    """
    errores = list(_obtener_validador().iter_errors(datos))
    errores.sort(key=lambda error: [str(parte) for parte in error.absolute_path])
    mensajes = []
    for error in errores:
        mensaje = f"En «{describir_ruta(error.absolute_path)}»: {error.message}"
        if mensaje not in mensajes:
            mensajes.append(mensaje)
    return mensajes


def describir_ruta(ruta):
    """Convierte la posición de un error en texto: ["estancias", 0, "nombre"] -> "estancias[1].nombre".

    Las posiciones de las listas se muestran contando desde 1, como las
    contaría una persona.
    """
    texto = ""
    for parte in ruta:
        if isinstance(parte, int):
            texto += f"[{parte + 1}]"
        elif texto == "":
            texto = parte
        else:
            texto += "." + parte
    return texto or "el fichero"
