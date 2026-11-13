"""Pruebas de guardar y abrir ficheros JSON.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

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
    assert persistencia.listar_proyectos(tmp_path) == [ruta]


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
