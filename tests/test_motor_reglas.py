"""Pruebas del motor de reglas (chplanner/motor_reglas/).

Al menos un caso por regla y los límites de las reglas con umbrales.
Cada prueba indica en su nombre o en su docstring la regla que comprueba.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import pytest

import math

from chplanner.dominio.modelo import Carga, Estancia, Proyecto, Ubicacion
from chplanner.motor_reglas.reglas_modulos import asignar_cargas
from chplanner.motor_reglas.reglas_cresnet import longitud_maxima_m, potencia_util_w


# ----- Funciones auxiliares para las pruebas ------------

def crear_proyecto(cargas):
    """Proyecto con el cuadro principal (U00), un cuadro en el garaje (U01) y las cargas dadas en el Salón."""
    proyecto = Proyecto(nombre="Prueba")
    proyecto.ubicaciones.append(Ubicacion(id="U01", nombre="Cuadro garaje", distancia_m=35))
    proyecto.estancias.append(Estancia(id="E01", nombre="Salón", cargas=cargas))
    return proyecto


def luces_no_regulables(cantidad, potencia=20, ubicacion="U00", primer_numero=1):
    """Lista de luces on/off LED iguales, con ids consecutivos."""
    resultado = []
    for numero in range(primer_numero, primer_numero + cantidad):
        resultado.append(
            Carga(f"C{numero:03d}", f"Luz on/off {numero}", "iluminacion_no_regulable", "led", potencia, ubicacion)
        )
    return resultado


# --- Reglas de módulos (RD) ------------------------------------------------------


def test_las_cargas_llenan_un_modulo_antes_de_usar_otro(catalogo):
    """RD-03 y algoritmo de primer ajuste: 9 luces ocupan un DIN-8SW8-I completo y un canal de otro."""
    modulos, incidencias = asignar_cargas(crear_proyecto(luces_no_regulables(9)), catalogo)
    assert incidencias == []
    assert [(m.id, m.modelo, len(m.canales)) for m in modulos] == [("M01", "DIN-8SW8-I", 8), ("M02", "DIN-8SW8-I", 1)]
    assert [c.canal for c in modulos[0].canales] == [1, 2, 3, 4, 5, 6, 7, 8]
    assert modulos[0].canales[0].nombre_carga == "Luz on/off 1"


def test_cada_ubicacion_y_cada_funcion_tienen_sus_propios_modulos(catalogo):
    """RD-01 y RD-02: las cargas de otra ubicación o de otra función no comparten módulo."""
    cargas = luces_no_regulables(2) + luces_no_regulables(1, ubicacion="U01", primer_numero=3)
    cargas.append(Carga("C004", "Motor 1", "motor", "persiana", None, "U00"))
    modulos, incidencias = asignar_cargas(crear_proyecto(cargas), catalogo)
    assert incidencias == []
    assert [(m.modelo, m.ubicacion, len(m.canales)) for m in modulos] == [
        ("DIN-8SW8-I", "U00", 2),
        ("DIN-2MC2", "U00", 1),
        ("DIN-8SW8-I", "U01", 1),
    ]


@pytest.mark.parametrize(
    "potencia, asignada",
    [
        pytest.param(2300, True, id="justo-en-el-maximo"),
        pytest.param(2301, False, id="un-vatio-por-encima"),
    ],
)
def test_potencia_maxima_por_canal(catalogo, potencia, asignada):
    """RD-04: cada canal del DIN-8SW8-I admite como máximo 2300 W."""
    proyecto = crear_proyecto(luces_no_regulables(1, potencia=potencia))
    modulos, incidencias = asignar_cargas(proyecto, catalogo)
    if asignada:
        assert len(modulos) == 1 and incidencias == []
    else:
        assert modulos == []
        assert [i.regla for i in incidencias] == ["RD-04"]
        assert "Luz on/off 1" in incidencias[0].mensaje and "Salón" in incidencias[0].mensaje


def test_limites_del_modulo_regulable(catalogo):
    """RD-05 y RD-06 con el DIN-1DIMU4 (incremento 3): mínimo por canal y máximo por módulo.

    """
    cargas = [
        Carga("C001", "Luz regulable 1", "iluminacion_regulable", "led", 40, "U00"),  # por debajo de 50 W
        Carga("C002", "Luz regulable 2", "iluminacion_regulable", "incandescente", 1000, "U00"),
        Carga("C003", "Luz regulable 3", "iluminacion_regulable", "incandescente", 1000, "U00"),
        Carga("C004", "Luz regulable 4", "iluminacion_regulable", "incandescente", 1000, "U00"),
    ]
    modulos, incidencias = asignar_cargas(crear_proyecto(cargas), catalogo)
    assert [i.regla for i in incidencias] == ["RD-05"]
    # 1000 + 1000 = 2000 W caben en un módulo de 2300 W; la tercera ya no, y va a otro módulo
    assert [[c.id_carga for c in m.canales] for m in modulos] == [["C002", "C003"], ["C004"]]


# --- Red Cresnet (RC) ---------------------------------------------------------------

@pytest.mark.parametrize(
    "calibre, esperada_m",
    [
        pytest.param("18AWG", 70.56, id="18AWG"),
        pytest.param("12AWG", 264.58, id="12AWG"),
    ],
)
def test_longitud_maxima_de_una_subred(catalogo, calibre, esperada_m):
    """RC-05: 12 dispositivos de 2,4 W (28,8 W). Con cable más grueso (menor R), la subred puede ser más larga."""
    resistencia = catalogo.resistencia_cable(calibre)
    longitud = longitud_maxima_m(28.8, resistencia, catalogo.parametros_cresnet())
    assert longitud == pytest.approx(esperada_m, abs=0.01)


def test_una_subred_sin_consumo_no_tiene_limite_de_longitud(catalogo):
    assert longitud_maxima_m(0, 6, catalogo.parametros_cresnet()) == math.inf


def test_potencia_util_de_la_fuente(catalogo):
    """RC-03: la DIN-PWS60 de 60 W se usa como máximo hasta 54 W (margen del 10 %)."""
    assert potencia_util_w(catalogo.fuente()) == 54