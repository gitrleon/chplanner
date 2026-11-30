"""Guardar y abrir proyectos en ficheros JSON.

Antes de guardar y después de abrir, se comprueba que el contenido cumple el
esquema 1.0 (datos/esquema_requisitos.json). Así la aplicación nunca escribe
un fichero con una estructura incorrecta ni trabaja con uno que la tenga.

También guarda la configuración calculada por el motor de reglas, que será la
entrada de los generadores del listado de materiales y del documento de
conexionado.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import json
import os
import re
import unicodedata
from pathlib import Path

from chplanner.dominio.modelo import Proyecto
from chplanner.validacion.esquema import validar_estructura_requisitos


class ErrorFichero(Exception):
    """El fichero no se puede leer o no tiene la estructura del esquema.

    El atributo 'errores' contiene la lista de mensajes.
    """

    def __init__(self, errores):
        super().__init__("\n".join(errores))
        self.errores = errores


def nombre_fichero(nombre):
    """Convierte un nombre (del proyecto o escrito por el usuario) en un nombre de fichero seguro.

    Ejemplos: "Ático 3ºB" -> "atico_3ob.json"; "mi casa.json" -> "mi_casa.json"
    """
    # Si el usuario ya ha escrito la extensión, se quita para no duplicarla
    if nombre.lower().endswith(".json"):
        nombre = nombre[: -len(".json")]
    # Quita tildes y símbolos raros: "Á" -> "A", "º" -> "o"
    texto = unicodedata.normalize("NFKD", nombre)
    texto = texto.encode("ascii", "ignore").decode("ascii").lower()
    # Todo lo que no sea letra o número se convierte en "_"
    texto = re.sub(r"[^a-z0-9]+", "_", texto).strip("_")
    if texto == "":
        texto = "proyecto"
    return texto + ".json"


def guardar_proyecto(proyecto, ruta):
    """Guarda el proyecto en un fichero JSON.

    Primero se comprueba que los datos cumplen el esquema. Después se escribe
    un fichero temporal y se renombra: así, si algo falla a mitad (por
    ejemplo, el disco está lleno), el fichero anterior no se queda a medias.
    """
    datos = proyecto.a_diccionario()
    errores = validar_estructura_requisitos(datos)
    if errores:
        # No debería ocurrir nunca, porque el servicio solo admite datos válidos.
        # Si ocurre, es un fallo del programa y es mejor no escribir el fichero.
        raise ErrorFichero(["El proyecto no cumple el esquema 1.0 y no se ha guardado."] + errores)

    _escribir_json(datos, ruta)


def guardar_configuracion(configuracion, ruta):
    return _escribir_json(configuracion.a_diccionario(), ruta)


def _escribir_json(datos, ruta):
    """Escribe un fichero temporal y lo renombra: si algo falla a mitad, el fichero anterior no se queda a medias."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta_temporal = ruta.with_suffix(".tmp")
    texto = json.dumps(datos, ensure_ascii=False, indent=2)
    ruta_temporal.write_text(texto + "\n", encoding="utf-8")
    os.replace(ruta_temporal, ruta)
    return ruta


def abrir_proyecto(ruta):
    """Lee un fichero JSON y devuelve el proyecto.

    Se comprueba en dos pasos: que el fichero sea un JSON válido y que tenga
    la estructura del esquema 1.0. Que el contenido tenga sentido (nombres
    repetidos, ubicaciones que no existen...) lo comprueba después
    datos_entrada.validar_proyecto().
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise ErrorFichero([f"No se encuentra el fichero {ruta}."])
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ErrorFichero([f"El fichero {ruta.name} no es un JSON válido ({error})."]) from error

    errores = validar_estructura_requisitos(datos)
    if errores:
        raise ErrorFichero([f"El fichero {ruta.name} no tiene la estructura de un proyecto de CHPlanner:"] + errores)

    return Proyecto.desde_diccionario(datos)


def abrir_configuracion(ruta):
    """Lee la configuración exportada (el JSON que genera guardar_configuracion) y devuelve el diccionario."""
    ruta = Path(ruta)
    if not ruta.is_file():
        raise ErrorFichero([f"No se encuentra el fichero {ruta}."])
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ErrorFichero([f"El fichero {ruta.name} no es un JSON válido ({error})."]) from error


def listar_proyectos(carpeta):
    """Ficheros de los proyectos guardados en la carpeta de proyectos, ordenados por nombre.

    Cada proyecto está en su propia carpeta, y su fichero se llama como ella:
    casa_lopez/casa_lopez.json. Los demás ficheros de la carpeta (la
    configuración exportada, los documentos) no se listan
    """
    proyectos = []
    for ruta in sorted(Path(carpeta).glob("*/*.json")):
        if ruta.stem == ruta.parent.name:
            proyectos.append(ruta)
    return proyectos
