"""Pruebas de guardar y abrir ficheros JSON.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import json

import pytest

from chplanner import persistencia
from chplanner.persistencia import ErrorFichero


def test_nombre_de_fichero_sin_tildes_ni_simbolos():
    assert persistencia.nombre_fichero("Ático 3ºB") == "atico_3ob.json"
    assert persistencia.nombre_fichero("Mi casa.JSON") == "mi_casa.json"
    assert persistencia.nombre_fichero("???") == "proyecto.json"


def test_guardar_y_abrir_da_el_mismo_proyecto(ruta_ejemplo, tmp_path):
    proyecto = persistencia.abrir_proyecto(ruta_ejemplo)
    ruta = tmp_path / "copia.json"
    persistencia.guardar_proyecto(proyecto, ruta)

    assert persistencia.abrir_proyecto(ruta) == proyecto
    assert "Salón" in ruta.read_text(encoding="utf-8")  # se conservan las tildes
    assert not (tmp_path / "copia.tmp").exists()  # no queda el fichero temporal


def test_listar_solo_los_ficheros_de_los_proyectos(tmp_path):
    for fichero in ["casa/casa.json", "casa/casa_configuracion.json", "suelto.json", "atico/atico.json"]:
        (tmp_path / fichero).parent.mkdir(exist_ok=True)
        (tmp_path / fichero).write_text("{}", encoding="utf-8")
    assert persistencia.listar_proyectos(tmp_path) == [tmp_path / "atico/atico.json", tmp_path / "casa/casa.json"]


@pytest.mark.parametrize(
    "nombre, contenido",
    [
        ("no_existe.json", None),
        ("roto.json", "{ esto no es json"),
        ("otro.json", "[1, 2, 3]"),  # es JSON, pero no es un proyecto
    ],
)
def test_ficheros_que_no_se_pueden_abrir(tmp_path, nombre, contenido):
    ruta = tmp_path / nombre
    if contenido is not None:
        ruta.write_text(contenido, encoding="utf-8")
    with pytest.raises(ErrorFichero):
        persistencia.abrir_proyecto(ruta)


def test_guardar_la_configuracion_calculada(servicio_con_proyecto, tmp_path):
    servicio = servicio_con_proyecto
    servicio.anadir_varias_cargas("E01", 10, "iluminacion_no_regulable", "led", 20, "U00")
    configuracion = servicio.calcular_configuracion()
    ruta = persistencia.guardar_configuracion(configuracion, tmp_path / "configuracion.json")

    datos = json.loads(ruta.read_text(encoding="utf-8"))
    assert datos["valida"] is True
    assert datos["cantidades"] == {"MC4-R": 1, "DIN-CENCN-2-POE": 1, "DIN-PWS60": 1, "DIN-8SW8-I": 2}
    assert datos["bridges"][0]["subredes"][0]["modulos"] == ["M01", "M02"]
    assert datos["modulos"][1]["canales"][0]["nombre_carga"] == "Luz on/off 9"
    assert datos["modulos"][0]["nombre_ubicacion"] == "Cuadro principal de domótica"
