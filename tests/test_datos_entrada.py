"""Pruebas de la validación del contenido de las entradas (RF-06).

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import pytest

from chplanner.dominio.modelo import Estancia, Proyecto
from chplanner.validacion import datos_entrada


def crear_proyecto():
    proyecto = Proyecto(nombre="Casa")
    proyecto.estancias.append(Estancia(id="E01", nombre="Salón"))
    return proyecto


# --- Nombres (la misma regla para proyecto, estancias, ubicaciones y cargas) --------


@pytest.mark.parametrize(
    "nombre, causa",
    [
        ("   ", "está vacío"),
        ("x" * 81, "más de 80 caracteres"),
        (".Casa", "empezar por una letra o un número"),
        ("_Casa", "empezar por una letra o un número"),
    ],
)
def test_nombres_no_validos(catalogo, nombre, causa):
    errores = datos_entrada.validar_datos_proyecto(nombre, "18AWG", catalogo)
    assert causa in errores[0]


def test_nombres_validos(catalogo):
    """Las tildes y la ñ cuentan como letras, y los símbolos se admiten después del primer carácter."""
    for nombre in ["Ático 3ºB", "ñandú", "1ª planta", "Salón-comedor"]:
        assert datos_entrada.validar_datos_proyecto(nombre, "18AWG", catalogo) == []


def test_calibre_de_cable(catalogo):
    assert datos_entrada.validar_datos_proyecto("Casa", "12AWG", catalogo) == []
    assert "22AWG" in datos_entrada.validar_datos_proyecto("Casa", "22AWG", catalogo)[0]


# --- Estancias y ubicaciones ------------------------------------------------------


def test_estancia_repetida():
    proyecto = crear_proyecto()
    assert "ya existe" in datos_entrada.validar_estancia(" salón ", proyecto)[0]  # sin distinguir mayúsculas
    assert datos_entrada.validar_estancia("Salón", proyecto, id_estancia="E01") == []  # renombrar con su mismo nombre


@pytest.mark.parametrize("distancia", [None, 0, -1, 1001])
def test_distancias_no_validas(distancia):
    assert datos_entrada.validar_ubicacion("Cuadro garaje", distancia, crear_proyecto())


def test_ubicacion_correcta_y_repetida():
    proyecto = crear_proyecto()
    assert datos_entrada.validar_ubicacion("Cuadro garaje", 120.5, proyecto) == []
    assert "ya existe" in datos_entrada.validar_ubicacion("cuadro principal de domótica", 10, proyecto)[0]


# --- Proyecto completo ------------------------------------------------------------


def test_proyecto_con_varios_errores_los_muestra_todos(catalogo):
    proyecto = crear_proyecto()
    proyecto.estancias.append(Estancia(id="E01", nombre="Cocina"))  # id repetido
    proyecto.estancias.append(Estancia(id="E03", nombre=""))  # nombre vacío
    assert len(datos_entrada.validar_proyecto(proyecto, catalogo)) == 2
