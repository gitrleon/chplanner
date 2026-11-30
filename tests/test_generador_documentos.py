"""Pruebas de los generadores de documentos (incrementos 5 y 6).

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import json

import pytest
from reportlab.lib.units import mm

from chplanner.generador_documentos import estilo_pdf, listado_materiales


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
    detalle = listado_materiales.detalle_por_cuadro(configuracion, catalogo)
    assert [(ubicacion["nombre"], [(m, u) for m, _, u in filas]) for ubicacion, filas in detalle] == [
        ("Cuadro principal de domótica", [("MC4-R", 1), ("DIN-CENCN-2-POE", 1), ("DIN-PWS60", 1), ("DIN-8SW8-I", 2)]),
        ("Cuadro garaje", [("DIN-8SW8-I", 1)]),
    ]


@pytest.fixture
def ruta_configuracion(configuracion, tmp_path):
    """Fichero JSON con la configuración, como el que exporta el servicio."""
    ruta = tmp_path / "vivienda_prueba_configuracion.json"
    ruta.write_text(json.dumps(configuracion), encoding="utf-8")
    return ruta


def test_generar_el_pdf_del_listado(ruta_configuracion, catalogo, tmp_path):
    ruta_pdf = tmp_path / "documentacion" / "vivienda_prueba_listado_materiales.pdf"
    resultado = listado_materiales.generar_listado(ruta_configuracion, ruta_pdf, catalogo)
    assert resultado == ruta_pdf
    assert ruta_pdf.read_bytes().startswith(b"%PDF")


def test_no_se_genera_el_listado_de_una_configuracion_no_valida(configuracion, catalogo, tmp_path):
    """Con una configuración no válida no se genera el PDF, para no hacer un pedido de material incorrecto."""
    configuracion["valida"] = False
    ruta_configuracion = tmp_path / "configuracion.json"
    ruta_configuracion.write_text(json.dumps(configuracion), encoding="utf-8")
    ruta_pdf = tmp_path / "listado.pdf"
    with pytest.raises(listado_materiales.ErrorDocumento):
        listado_materiales.generar_listado(ruta_configuracion, ruta_pdf, catalogo)
    assert not ruta_pdf.exists()


# --- Estilo común de los PDF ---------------------------------------------------------


def test_generar_un_pdf_con_el_estilo_comun(tmp_path):
    """Un texto del usuario con < o & no rompe el PDF: sin escaparlo, reportlab lo tomaría como una marca de formato."""
    elementos = estilo_pdf.cabecera("Listado de materiales", [("Proyecto", "Casa <b>López & García")])
    elementos.append(estilo_pdf.tabla(["Modelo", "Unidades"], [("MC4-R", 1)], [50 * mm, 30 * mm], centradas=(1,)))
    ruta = estilo_pdf.generar_pdf(tmp_path / "documentacion" / "prueba.pdf", "Prueba", elementos, "CHPlanner")
    assert ruta.read_bytes().startswith(b"%PDF")
