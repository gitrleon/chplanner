"""Pruebas de los generadores de documentos (incrementos 5 y 6).

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import pytest

from chplanner.generador_documentos import listado_materiales


@pytest.fixture
def configuracion(servicio_con_proyecto):
    """Diccionario de la configuración de un proyecto con 10 luces en el cuadro principal y 3 en un garaje a 35 m."""
    servicio = servicio_con_proyecto
    servicio.anadir_ubicacion("Cuadro garaje", 35)
    servicio.anadir_varias_cargas("E01", 10, "iluminacion_no_regulable", "led", 20, "U00")
    servicio.anadir_varias_cargas("E01", 3, "iluminacion_no_regulable", "led", 20, "U01")
    return servicio.calcular_configuracion().a_diccionario()


# --- Listado de materiales -----------------------------------------------------------


def test_resumen_del_listado(configuracion, catalogo):
    filas = listado_materiales.resumen(configuracion, catalogo)
    assert [(modelo, unidades) for modelo, _, unidades in filas] == [
        ("MC4-R", 1),
        ("DIN-CENCN-2-POE", 1),
        ("DIN-PWS60", 1),
        ("DIN-8SW8-I", 3),
    ]
    assert filas[0][1] == "Procesador Crestron Home 4-Series de pared"


def test_desglose_del_listado_por_cuadro(configuracion, catalogo):
    """El procesador, el bridge y la fuente van en el cuadro principal; cada módulo, en su cuadro."""
    desglose = listado_materiales.desglose_por_cuadro(configuracion, catalogo)
    assert [(ubicacion["nombre"], [(m, u) for m, _, u in filas]) for ubicacion, filas in desglose] == [
        ("Cuadro principal de domótica", [("MC4-R", 1), ("DIN-CENCN-2-POE", 1), ("DIN-PWS60", 1), ("DIN-8SW8-I", 2)]),
        ("Cuadro garaje", [("DIN-8SW8-I", 1)]),
    ]
