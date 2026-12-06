"""Pruebas de los generadores de documentos (incrementos 5 y 6).

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import json

import pytest
from reportlab.lib.units import mm

from chplanner.generador_documentos import conexionado, datos_comunes, estilo_pdf, listado_materiales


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


def test_detalle_del_listado_por_cuadro(configuracion, catalogo):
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
    with pytest.raises(datos_comunes.ErrorDocumento):
        listado_materiales.generar_listado(ruta_configuracion, ruta_pdf, catalogo)
    assert not ruta_pdf.exists()


def test_la_cabecera_indica_cuando_se_calculo_la_configuracion(configuracion):
    """Los dos documentos de un mismo cálculo llevan la misma fecha y hora en la cabecera."""
    datos = dict(datos_comunes.datos_cabecera(configuracion, "vivienda_prueba_configuracion.json"))
    assert datos["Configuración"].startswith("vivienda_prueba_configuracion.json · calculada el ")


# --- Estilo común de los PDF ---------------------------------------------------------


def test_generar_un_pdf_con_el_estilo_comun(tmp_path):
    """Un texto del usuario con < o & no rompe el PDF: sin escaparlo, reportlab lo tomaría como una marca de formato."""
    elementos = estilo_pdf.cabecera("Listado de materiales", [("Proyecto", "Casa <b>López & García")])
    elementos.append(estilo_pdf.tabla(["Modelo", "Unidades"], [("MC4-R", 1)], [50 * mm, 30 * mm], centradas=(1,)))
    ruta = estilo_pdf.generar_pdf(tmp_path / "documentacion" / "prueba.pdf", "Prueba", elementos, "CHPlanner")
    assert ruta.read_bytes().startswith(b"%PDF")


# --- Conexionado ---------------------------------------------------------------------


def test_filas_de_una_subred_cresnet(configuracion):
    """El cable de la subred llega a los dos cuadros: cada uno con su distancia al bridge, sus módulos y su consumo."""
    subred = configuracion["bridges"][0]["subredes"][0]
    assert conexionado.filas_subred(subred) == [
        ("Cuadro principal de domótica", "0 m", "M01, M02", "10,8 W"),
        ("Cuadro garaje", "35 m", "M03", "5,4 W"),
    ]


def test_limites_de_una_subred_que_comparte_fuente():
    """Si la fuente alimenta las dos subredes, la distancia máxima se da con el consumo de las dos, y se indica."""
    subred = {
        "distancia_maxima_m": 0,
        "longitud_maxima_m": 120.9,
        "consumo_w": 0.6,
        "consumo_calculo_longitud_w": 17.4,
        "fuente": "F01",
        "longitud_agregada_m": 0,
    }
    linea_distancia = conexionado.limites_subred(subred, "18AWG", 457)[0]
    assert "120,9 m con 17,4 W de las dos subredes, que comparten la fuente F01, y cable 18AWG" in linea_distancia


def test_filas_de_las_fuentes(configuracion):
    assert conexionado.filas_fuentes(configuracion) == [
        ("F01", "DIN-PWS60", "Cuadro principal de domótica", "B01, subred 1", "16,2 W de 60 W"),
    ]


def test_limites_de_una_subred_cresnet(configuracion):
    """El garaje está a 35 m: con 16,2 W y cable 18AWG el máximo es 125,4 m; los 35 m de cable son el 8 % de 457 m."""
    subred = configuracion["bridges"][0]["subredes"][0]
    assert conexionado.limites_subred(subred, "18AWG", 457) == [
        "Dispositivo más alejado: a 35 m del bridge. "
        "Distancia máxima permitida de 125,4 m con 16,2 W y cable 18AWG (28 %)",
        "Longitud agregada (suma de los tramos): 35 m de 457 m permitidos (8 %)",
    ]


def test_modulos_por_cuadro(configuracion):
    resultado = conexionado.modulos_por_cuadro(configuracion)
    assert [(ubicacion["nombre"], [modulo["id"] for modulo in modulos]) for ubicacion, modulos in resultado] == [
        ("Cuadro principal de domótica", ["M01", "M02"]),
        ("Cuadro garaje", ["M03"]),
    ]


def test_canales_de_un_modulo_con_canales_libres(configuracion, catalogo):
    """El módulo del garaje tiene 3 cargas: salen sus 8 canales, y los 5 sin carga como libres."""
    filas = conexionado.filas_canales(configuracion["modulos"][2], catalogo)
    assert len(filas) == 8
    assert filas[0] == (1, "C011 · Luz on/off 11", "Salón", "LED", "20 W")
    assert filas[3] == (4, conexionado.TEXTO_LIBRE, "", "", "")
    assert filas[7] == (8, conexionado.TEXTO_LIBRE, "", "", "")


def test_canales_de_un_modulo_de_motores(servicio_con_proyecto, catalogo):
    """Los motores no llevan potencia: en su columna sale «—» y no «— W»."""
    servicio = servicio_con_proyecto
    servicio.anadir_varias_cargas("E01", 1, "motor", "persiana", None, "U00")
    configuracion = servicio.calcular_configuracion().a_diccionario()
    filas = conexionado.filas_canales(configuracion["modulos"][0], catalogo)
    assert filas == [(1, "C001 · Motor 1", "Salón", "Persiana", "—"), (2, conexionado.TEXTO_LIBRE, "", "", "")]


def test_indice_de_cargas_por_estancia(servicio_con_proyecto):
    """Las estancias salen en el orden de su primera carga (no por orden alfabético) y cada carga dice dónde está."""
    servicio = servicio_con_proyecto
    servicio.anadir_estancia("Cocina")
    servicio.anadir_varias_cargas("E01", 1, "iluminacion_no_regulable", "led", 20, "U00")
    servicio.anadir_varias_cargas("E02", 2, "iluminacion_no_regulable", "led", 20, "U00")
    servicio.anadir_varias_cargas("E01", 1, "iluminacion_no_regulable", "led", 20, "U00")
    configuracion = servicio.calcular_configuracion().a_diccionario()

    indice = conexionado.indice_por_estancia(configuracion)
    assert [(estancia, [fila[0][:4] for fila in filas]) for estancia, filas in indice] == [
        ("Salón", ["C001", "C004"]),
        ("Cocina", ["C002", "C003"]),
    ]
    # El motor coloca juntas las cargas de cada estancia: C001 y C004 en los canales 1 y 2, y C002 en el 3
    assert indice[1][1][0] == ("C002 · Luz on/off 1", "Cuadro principal de domótica", "M01", 3)


def test_generar_el_pdf_del_conexionado(ruta_configuracion, catalogo, tmp_path):
    ruta_pdf = tmp_path / "documentacion" / "vivienda_prueba_conexionado.pdf"
    resultado = conexionado.generar_conexionado(ruta_configuracion, ruta_pdf, catalogo)
    assert resultado == ruta_pdf
    assert ruta_pdf.read_bytes().startswith(b"%PDF")


def test_no_se_genera_el_conexionado_de_una_configuracion_no_valida(configuracion, catalogo, tmp_path):
    configuracion["valida"] = False
    ruta_configuracion = tmp_path / "configuracion.json"
    ruta_configuracion.write_text(json.dumps(configuracion), encoding="utf-8")
    ruta_pdf = tmp_path / "conexionado.pdf"
    with pytest.raises(datos_comunes.ErrorDocumento, match="antes de generar el conexionado"):
        conexionado.generar_conexionado(ruta_configuracion, ruta_pdf, catalogo)
    assert not ruta_pdf.exists()
