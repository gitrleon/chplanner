"""Pruebas de la validación del contenido de las entradas (RF-06).

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import pytest

from chplanner.dominio.modelo import Carga, Estancia, Proyecto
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


@pytest.mark.parametrize("distancia", [None, 0, -1, float("nan"), float("inf")])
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


# --- Cargas ----------------------------------------------------------------------
def crear_proyecto_con_carga():
    """Proyecto con la estancia Salón (E01) y una luz on/off (C001) en el cuadro principal."""
    proyecto = crear_proyecto()
    proyecto.estancias[0].cargas.append(
        Carga(id="C001", nombre="Luz on/off 1", funcion="iluminacion_no_regulable", tipo="led", potencia_w=60)
    )
    return proyecto


def validar(
    proyecto,
    catalogo,
    nombre="Luz on/off 2",
    funcion="iluminacion_no_regulable",
    tipo="led",
    potencia_w=60,
    ubicacion="U00",
    id_carga=None,
):
    """Valida una carga del Salón. Cada prueba cambia solo el dato que quiere comprobar."""
    estancia = proyecto.estancias[0]
    return datos_entrada.validar_carga(
        nombre, funcion, tipo, potencia_w, ubicacion, estancia, proyecto, catalogo, id_carga
    )


def test_cargas_correctas(catalogo):
    proyecto = crear_proyecto_con_carga()
    assert validar(proyecto, catalogo) == []
    assert validar(proyecto, catalogo, funcion="motor", tipo="persiana", potencia_w=None) == []


@pytest.mark.parametrize(
    "cambios, causa",
    [
        pytest.param({"nombre": "  "}, "está vacío", id="nombre-vacio"),
        pytest.param({"nombre": "luz ON/OFF 1"}, "ya hay otra carga con ese nombre", id="nombre-repetido"),
        pytest.param({"funcion": "toldo"}, "no existe en el catálogo", id="funcion-que-no-existe"),
        pytest.param({"tipo": "persiana"}, "no es válido", id="tipo-de-otra-funcion"),
        pytest.param({"potencia_w": None}, "falta la potencia", id="luz-sin-potencia"),
        pytest.param({"potencia_w": 0}, "mayor que 0 W", id="potencia-cero"),
        pytest.param({"potencia_w": float("nan")}, "falta la potencia", id="potencia-nan"),
        pytest.param({"potencia_w": float("inf")}, "falta la potencia", id="potencia-infinita"),
        pytest.param(
            {"funcion": "motor", "tipo": "persiana", "potencia_w": 60}, "no llevan potencia", id="motor-con-potencia"
        ),
        pytest.param({"ubicacion": "U07"}, "no existe", id="ubicacion-que-no-existe"),
    ],
)
def test_cargas_no_validas(catalogo, cambios, causa):
    errores = validar(crear_proyecto_con_carga(), catalogo, **cambios)
    assert len(errores) == 1
    assert causa in errores[0]


def test_el_nombre_de_una_carga_se_puede_repetir_en_otra_estancia(catalogo):
    proyecto = crear_proyecto_con_carga()
    proyecto.estancias.append(Estancia(id="E02", nombre="Cocina"))
    cocina = proyecto.estancias[1]
    errores = datos_entrada.validar_carga(
        "Luz on/off 1", "iluminacion_no_regulable", "led", 60, "U00", cocina, proyecto, catalogo
    )
    assert errores == []


def test_modificar_una_carga_sin_cambiar_su_nombre(catalogo):
    """Al modificar, la carga no se compara consigo misma."""
    proyecto = crear_proyecto_con_carga()
    assert validar(proyecto, catalogo, nombre="Luz on/off 1", id_carga="C001") == []


@pytest.mark.parametrize("cantidad", [1, 20, 500])
def test_cantidades_validas(cantidad):
    assert datos_entrada.validar_cantidad(cantidad) == []


@pytest.mark.parametrize("cantidad", [0, -1, 2.5, "3", None, True])
def test_cantidades_no_validas(cantidad):
    assert datos_entrada.validar_cantidad(cantidad)


def test_un_proyecto_con_cargas_no_validas_muestra_sus_errores(catalogo):
    proyecto = crear_proyecto_con_carga()
    salon = proyecto.estancias[0]
    salon.cargas.append(
        Carga(id="C001", nombre="Luz on/off 2", funcion="iluminacion_no_regulable", tipo="led", potencia_w=60)
    )  # id repetido
    salon.cargas.append(
        Carga(id="C003", nombre="Luz on/off 3", funcion="iluminacion_no_regulable", tipo="led", potencia_w=0)
    )  # potencia 0
    errores = datos_entrada.validar_proyecto(proyecto, catalogo)
    assert len(errores) == 2
    assert "«C001» está repetido" in errores[0]
    assert "mayor que 0 W" in errores[1]


def test_un_proyecto_sin_estancias_no_da_errores(catalogo):
    """Un proyecto recién creado, sin estancias, se puede validar: no hay nada que revisar en las cargas."""
    proyecto = Proyecto(nombre="Casa")
    assert datos_entrada.validar_proyecto(proyecto, catalogo) == []


def test_se_revisan_las_cargas_de_todas_las_estancias(catalogo):
    """La carga con error está en la primera estancia: no basta con revisar las cargas de la última."""
    proyecto = crear_proyecto_con_carga()
    proyecto.estancias[0].cargas[0].potencia_w = 0  # error en el Salón, la primera estancia
    proyecto.estancias.append(Estancia(id="E02", nombre="Cocina"))
    errores = datos_entrada.validar_proyecto(proyecto, catalogo)
    assert len(errores) == 1
    assert "mayor que 0 W" in errores[0]
