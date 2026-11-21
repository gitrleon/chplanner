"""Pruebas de la validación de la estructura con el JSON Schema (datos/esquema_requisitos.json).

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import json

import pytest
from jsonschema import Draft202012Validator

from chplanner import persistencia
from chplanner.dominio.modelo import Proyecto, Ubicacion
from chplanner.persistencia import ErrorFichero
from chplanner.rutas import ruta_recurso
from chplanner.validacion.esquema import (
    ESQUEMA_REQUISITOS,
    ESQUEMA_CATALOGO,
    cargar_esquema,
    validar_estructura_catalogo,
    validar_estructura_requisitos,
)


# ---- Pruebas esquemas ------------------------------------
def test_el_esquema_de_requisitos_es_un_json_schema_correcto():
    Draft202012Validator.check_schema(cargar_esquema(ruta_recurso(ESQUEMA_REQUISITOS)))

def test_el_esquema_del_catalogo_es_un_json_schema_correcto():
    Draft202012Validator.check_schema(cargar_esquema(ruta_recurso(ESQUEMA_CATALOGO)))


def test_el_catalogo_cumple_su_esquema(catalogo):
    assert validar_estructura_catalogo(catalogo.datos) == []


def test_calibres_iguales_en_catalogo_y_esquema(catalogo):
    """Los calibres están en el catálogo y en el JSON Schema de requisitos: deben coincidir."""
    esquema = cargar_esquema()
    calibres_esquema = esquema["properties"]["proyecto"]["properties"]["calibre_cable"]["enum"]
    assert catalogo.calibres_cable() == calibres_esquema
    

def test_funciones_y_tipos_iguales_en_catalogo_y_esquema(catalogo):
    """Las funciones y los tipos están en el catálogo y en el JSON Schema de requisitos: deben coincidir."""
    carga = cargar_esquema()["$defs"]["carga"]["properties"]
    assert sorted(catalogo.funciones()) == sorted(carga["funcion"]["enum"])
    for funcion in ("iluminacion_no_regulable", "iluminacion_regulable"):
        assert sorted(catalogo.tipos(funcion)) == sorted(carga["tipo_luminaria"]["enum"])
    assert sorted(catalogo.tipos("motor")) == sorted(carga["tipo_motor"]["enum"])


# ---- Pruebas de los ficheros del proyecto ------------------------------------
def test_los_proyectos_correctos_cumplen_su_esquema(ruta_ejemplo, datos_vivienda):
    """Comprobar los 3 caminos por los que puede llegar el fichero:
      - Ruta fichero ejemplo
      - Fichero escrito a man
      - Fichero que genera la aplicación al guardar"""
    proyecto = Proyecto(nombre="Casa")
    proyecto.ubicaciones.append(Ubicacion(id="U01", nombre="Cuadro garaje", distancia_m=35))
    assert validar_estructura_requisitos(json.loads(ruta_ejemplo.read_text(encoding="utf-8"))) == []
    assert validar_estructura_requisitos(datos_vivienda) == []
    assert validar_estructura_requisitos(proyecto.a_diccionario()) == []


# Cada caso: (qué se estropea, posición que debe indicar el mensaje)
CASOS_NO_VALIDOS = [
    (lambda d: d["proyecto"].pop("calibre_cable"), "En «proyecto»:"),
    (lambda d: d["estancias"][0]["cargas"][0].update(potencia_w=0), "En «estancias[1].cargas[1].potencia_w»:"),
    (lambda d: d["ubicaciones"].pop(0), "En «ubicaciones»:"),
]


@pytest.mark.parametrize("cambio, posicion", CASOS_NO_VALIDOS)
def test_cada_error_indica_donde_esta(datos_vivienda, cambio, posicion):
    cambio(datos_vivienda)  # se estropea la copia de esta prueba
    errores = validar_estructura_requisitos(datos_vivienda)
    assert len(errores) == 1
    assert errores[0].startswith(posicion)


def test_no_se_guarda_ni_se_abre_un_fichero_que_no_cumple_el_esquema(tmp_path, datos_vivienda):
    proyecto = Proyecto(nombre="Casa")
    proyecto.calibre_cable = "22AWG"  # se salta el servicio a propósito
    with pytest.raises(ErrorFichero):
        persistencia.guardar_proyecto(proyecto, tmp_path / "casa.json")
    assert not (tmp_path / "casa.json").exists()

    ruta = tmp_path / "malo.json"
    datos_vivienda["proyecto"]["version_esquema"] = "2.0"
    ruta.write_text(json.dumps(datos_vivienda), encoding="utf-8")
    with pytest.raises(ErrorFichero) as error:
        persistencia.abrir_proyecto(ruta)
    assert "En «proyecto.version_esquema»" in " ".join(error.value.errores)
