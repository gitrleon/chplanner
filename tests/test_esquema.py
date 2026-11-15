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
from chplanner.validacion.esquema import cargar_esquema, validar_estructura


def test_el_esquema_es_un_json_schema_correcto():
    Draft202012Validator.check_schema(cargar_esquema())


def test_ficheros_correctos(ruta_ejemplo, datos_vivienda):
    """El ejemplo, un fichero con las tres funciones y lo que genera la aplicación cumplen el esquema."""
    proyecto = Proyecto(nombre="Casa")
    proyecto.ubicaciones.append(Ubicacion(id="U01", nombre="Cuadro garaje", distancia_m=35))
    assert validar_estructura(json.loads(ruta_ejemplo.read_text(encoding="utf-8"))) == []
    assert validar_estructura(datos_vivienda) == []
    assert validar_estructura(proyecto.a_diccionario()) == []


# Cada caso: (qué se estropea, posición que debe indicar el mensaje)
CASOS_NO_VALIDOS = [
    (lambda d: d["proyecto"].pop("calibre_cable"), "En «proyecto»:"),
    (lambda d: d["estancias"][0]["cargas"][0].update(potencia_w=0), "En «estancias[1].cargas[1].potencia_w»:"),
    (lambda d: d["ubicaciones"].pop(0), "En «ubicaciones»:"),
]


@pytest.mark.parametrize("cambio, posicion", CASOS_NO_VALIDOS)
def test_cada_error_indica_donde_esta(datos_vivienda, cambio, posicion):
    cambio(datos_vivienda)  # se estropea la copia de esta prueba
    errores = validar_estructura(datos_vivienda)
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
