"""Pruebas de la lectura del catálogo.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import copy
import json

import pytest

from chplanner.dominio.catalogo import ErrorCatalogo, cargar_catalogo


def test_calibres_de_cable(catalogo):
    assert catalogo.calibres_cable() == ["18AWG", "12AWG"]


@pytest.mark.parametrize(
    "estropear, causa",
    [
        (lambda d: d["sistema"]["cables"][0].pop("resistencia_ohm"), "resistencia_ohm"),
        (lambda d: d["procesadores"].pop("categorias"), "categorias"),
        (lambda d: d["fuente"].update(potencia_w="60"), "fuente.potencia_w"),
        (lambda d: d["modulos"][0]["limites_canal"]["led"].update(potencia_maxim_w=1), "potencia_maxim_w"),
    ],
)
def test_un_catalogo_con_errores_no_se_carga(catalogo, tmp_path, estropear, causa):
    datos = copy.deepcopy(catalogo.datos)  # se estropea una copia, no el catálogo de las demás pruebas
    estropear(datos)
    ruta = tmp_path / "catalogo.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    with pytest.raises(ErrorCatalogo) as error:
        cargar_catalogo(ruta)
    assert causa in str(error.value)


def test_un_catalogo_que_no_es_json(tmp_path):
    ruta = tmp_path / "catalogo.json"
    ruta.write_text("{ no es json", encoding="utf-8")
    with pytest.raises(ErrorCatalogo) as error:
        cargar_catalogo(ruta)
    assert "no es un JSON válido" in str(error.value)


# --- Consultas -----------------------------------------------------------------
def test_la_lista_de_funciones_sigue_el_orden_del_fichero(catalogo):
    assert catalogo.funciones() == ["iluminacion_no_regulable", "iluminacion_regulable", "motor"]


def test_cada_consulta_lee_su_campo_de_la_funcion(catalogo):
    funcion = "iluminacion_no_regulable"
    assert catalogo.nombre_funcion(funcion) == "Iluminación no regulable"
    assert catalogo.tipos(funcion) == {"led": "LED", "incandescente": "Incandescente"}
    assert catalogo.tipo_por_defecto(funcion) == "led"
    assert catalogo.requiere_potencia(funcion) is True
    assert catalogo.prefijo_nombre(funcion) == "Luz on/off"
    assert catalogo.computo_en_procesador(funcion) == "cargas_iluminacion"


def test_los_motores_no_requieren_potencia(catalogo):
    assert catalogo.requiere_potencia("motor") is False


@pytest.mark.parametrize(
    "funcion, tipo, esperado",
    [
        pytest.param("iluminacion_no_regulable", "led", True, id="tipo-correcto"),
        pytest.param("iluminacion_no_regulable", "persiana", False, id="tipo-de-otra-funcion"),
        pytest.param("toldo", "led", False, id="funcion-que-no-existe"),
    ],
)
def test_existe_tipo(catalogo, funcion, tipo, esperado):
    assert catalogo.existe_tipo(funcion, tipo) is esperado


def test_descripcion_de_cualquier_equipo(catalogo):
    assert catalogo.descripcion_equipo("MC4-R") == "Procesador Crestron Home 4-Series de pared"
    assert catalogo.descripcion_equipo("DIN-PWS60") == "Fuente de alimentación Cresnet para carril DIN"
    with pytest.raises(KeyError):
        catalogo.descripcion_equipo("XYZ-1")


def test_modulos_para_una_funcion(catalogo):
    assert [m["modelo"] for m in catalogo.modulos_para("iluminacion_no_regulable")] == ["DIN-8SW8-I"]
    assert catalogo.modulos_para("toldo") == []


@pytest.mark.parametrize(
    "funcion, tipo, minima",
    [
        pytest.param("iluminacion_regulable", "led", 50, id="led-regulable"),
        pytest.param("iluminacion_regulable", "incandescente", 15, id="incandescente-regulable"),
        pytest.param("iluminacion_no_regulable", "led", 0, id="sin-minimo"),
    ],
)
def test_potencia_minima_por_canal(catalogo, funcion, tipo, minima):
    """RD-05: el DIN-1DIMU4 exige un mínimo por canal; el DIN-8SW8-I no tiene mínimo."""
    assert catalogo.potencia_minima_canal(funcion, tipo) == minima


# ----- Pruebas de Referencias entre secciones ------------------------------------------------
def test_las_referencias_del_catalogo_son_correctas(catalogo):
    assert catalogo.comprobar_referencias() == []


# Cada función cambia un nombre por otro que no existe en la sección a la que se refiere.


def _categoria_mal_escrita(datos):
    datos["funciones"]["motor"]["computo_en_procesador"] = "persiana_cortina"


def _limite_de_una_categoria_que_no_existe(datos):
    datos["procesadores"]["modelos"][0]["limites"]["toldos"] = 10


def _modulo_de_una_funcion_que_no_existe(datos):
    datos["modulos"][0]["funcion"] = "toldo"


def _limite_de_un_tipo_que_no_existe(datos):
    datos["modulos"][0]["limites_canal"]["halogena"] = {"potencia_maxima_w": 1}


@pytest.mark.parametrize(
    "estropear, causa",
    [
        pytest.param(_categoria_mal_escrita, "persiana_cortina", id="categoria-mal-escrita"),
        pytest.param(_limite_de_una_categoria_que_no_existe, "MC4-R", id="limite-categoria-no-existe"),
        pytest.param(_modulo_de_una_funcion_que_no_existe, "toldo", id="funcion-que-no-existe"),
        pytest.param(_limite_de_un_tipo_que_no_existe, "halogena", id="tipo-que-no-existe"),
    ],
)
def test_una_referencia_mal_escrita_no_se_carga(catalogo, tmp_path, estropear, causa):
    datos = copy.deepcopy(catalogo.datos)
    estropear(datos)
    ruta = tmp_path / "catalogo.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    with pytest.raises(ErrorCatalogo) as error:
        cargar_catalogo(ruta)
    assert causa in str(error.value)
