"""Pruebas de los casos de uso CU-03 a CU-05 (introducir cargas) a través del servicio del proyecto.

Las reglas de validación de una carga se prueban en test_datos_entrada.py. Aquí
se comprueba que cada operación funciona y que, si los datos no son válidos,
el proyecto no cambia.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import pytest

from chplanner.servicio_proyecto import ErrorValidacion, ServicioProyecto

LUZ = ("iluminacion_no_regulable", "led", 40, "U00")  # función, tipo, potencia y ubicación de una luz correcta


# --- Añadir cargas ----------------------------------------------------------------
def test_anadir_cargas_con_nombre_automatico_o_propio(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    servicio.anadir_carga("E01", "", *LUZ)
    servicio.anadir_carga("E01", "Techo", *LUZ)
    servicio.anadir_carga("E01", "  ", *LUZ)
    cargas = servicio.proyecto.todas_las_cargas()
    assert [c.nombre for c in cargas] == ["Luz on/off 1", "Techo", "Luz on/off 2"]
    assert [c.id for c in cargas] == ["C001", "C002", "C003"]
    assert servicio.modificado


def test_cada_estancia_tiene_su_secuencia_de_nombres(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    servicio.anadir_estancia("Cocina")
    servicio.anadir_carga("E01", "", *LUZ)
    cocina = servicio.anadir_carga("E02", "", *LUZ)
    assert cocina.nombre == "Luz on/off 1"
    assert cocina.id == "C002"  # los identificadores, en cambio, son únicos en todo el proyecto


def test_el_nombre_automatico_salta_los_nombres_usados(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    servicio.anadir_carga("E01", "luz ON/OFF 1", *LUZ)  # escrito a mano, sin distinguir mayúsculas
    assert servicio.nombre_automatico("E01", "iluminacion_no_regulable") == "Luz on/off 2"


def test_anadir_varias_cargas_iguales(servicio_con_proyecto):
    luces = servicio_con_proyecto.anadir_varias_cargas("E01", 3, *LUZ)
    assert [luz.nombre for luz in luces] == ["Luz on/off 1", "Luz on/off 2", "Luz on/off 3"]
    assert all(luz.potencia_w == 40 for luz in luces)


def test_la_cantidad_no_tiene_limite_superior(servicio_con_proyecto):
    luces = servicio_con_proyecto.anadir_varias_cargas("E01", 150, *LUZ)
    assert len(luces) == 150
    assert luces[-1].nombre == "Luz on/off 150"


@pytest.mark.parametrize(
    "cantidad, potencia, causa",
    [
        pytest.param(0, 40, "cantidad", id="cantidad-cero"),
        pytest.param(3, 0, "mayor que 0 W", id="potencia-cero"),
    ],
)
def test_si_algo_no_es_valido_no_se_anade_ninguna(servicio_con_proyecto, cantidad, potencia, causa):
    servicio = servicio_con_proyecto
    with pytest.raises(ErrorValidacion) as error:
        servicio.anadir_varias_cargas("E01", cantidad, "iluminacion_no_regulable", "led", potencia, "U00")
    assert causa in error.value.errores[0]
    assert servicio.proyecto.todas_las_cargas() == []


def test_una_carga_no_valida_no_se_anade(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    with pytest.raises(ErrorValidacion) as error:
        servicio.anadir_carga("E01", "Prueba", "iluminacion_no_regulable", "led", None, "U00")
    mensaje = error.value.errores[0]
    assert "Prueba" in mensaje and "Salón" in mensaje and "falta la potencia" in mensaje  # RNF-01
    assert servicio.proyecto.todas_las_cargas() == []


# --- Funciones habilitadas en el incremento 2 ----------------------------------------


def test_una_funcion_no_habilitada_no_se_puede_anadir(catalogo, tmp_path):
    """El servicio solo admite las funciones de su lista; las demás se rechazan sin cambiar el proyecto."""
    servicio = ServicioProyecto(catalogo, tmp_path, funciones_habilitadas=["iluminacion_no_regulable"])
    servicio.nuevo_proyecto("Vivienda prueba", "18AWG")
    servicio.anadir_estancia("Salón")
    assert not servicio.funcion_habilitada("motor")
    with pytest.raises(ErrorValidacion) as error:
        servicio.anadir_carga("E01", "", "motor", "persiana", None, "U00")
    assert "todavía no se puede añadir" in error.value.errores[0]
    with pytest.raises(ErrorValidacion):
        servicio.anadir_varias_cargas("E01", 2, "motor", "persiana", None, "U00")
    assert servicio.proyecto.todas_las_cargas() == []


def test_la_iluminacion_regulable_ya_se_admite(servicio_con_proyecto):
    """Desde el incremento 3 se pueden añadir luces regulables, con su potencia."""
    servicio = servicio_con_proyecto
    assert servicio.funcion_habilitada("iluminacion_regulable")
    servicio.anadir_varias_cargas("E01", 2, "iluminacion_regulable", "led", 60, "U00")
    assert [carga.potencia_w for carga in servicio.proyecto.todas_las_cargas()] == [60, 60]


def test_los_motores_ya_se_admiten(servicio_con_proyecto):
    """Desde el incremento 4 se pueden añadir motores, sin potencia."""
    servicio = servicio_con_proyecto
    assert servicio.funcion_habilitada("motor")
    servicio.anadir_varias_cargas("E01", 2, "motor", "persiana", None, "U00")
    assert [carga.nombre for carga in servicio.proyecto.todas_las_cargas()] == ["Motor 1", "Motor 2"]


def test_una_funcion_que_no_existe(servicio_con_proyecto):
    with pytest.raises(ErrorValidacion) as error:
        servicio_con_proyecto.anadir_carga("E01", "", "toldo", "led", 40, "U00")
    assert "no existe en el catálogo" in error.value.errores[0]


def test_los_motores_siguen_una_sola_secuencia_de_nombres(servicio_todas_las_funciones):
    """Con todas las funciones habilitadas, como en el incremento 4."""
    servicio = servicio_todas_las_funciones
    servicio.anadir_carga("E01", "", "motor", "estor", None, "U00")
    persiana = servicio.anadir_carga("E01", "", "motor", "persiana", None, "U00")
    assert persiana.nombre == "Motor 2"  # el tipo se guarda aparte, no en el nombre
    assert persiana.potencia_w is None


# --- Modificar y eliminar cargas ----------------------------------------------------


def test_modificar_una_carga(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    carga = servicio.anadir_carga("E01", "", *LUZ)
    with pytest.raises(ErrorValidacion):
        servicio.modificar_carga(carga.id, carga.nombre, "led", -10, "U00")
    assert carga.potencia_w == 40  # un dato no válido no cambia nada

    servicio.modificar_carga(carga.id, " Tira LED ", "incandescente", 60, "U00")
    assert (carga.nombre, carga.tipo, carga.potencia_w) == ("Tira LED", "incandescente", 60)


def test_modificar_sin_cambios_no_marca_el_proyecto_como_modificado(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    carga = servicio.anadir_carga("E01", "", *LUZ)
    servicio.modificado = False
    servicio.modificar_carga(carga.id, carga.nombre, carga.tipo, carga.potencia_w, carga.ubicacion)
    assert not servicio.modificado


def test_eliminar_una_carga(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    carga = servicio.anadir_carga("E01", "", *LUZ)
    servicio.eliminar_carga(carga.id)
    assert servicio.proyecto.todas_las_cargas() == []


def test_no_se_elimina_una_ubicacion_en_uso(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    servicio.anadir_ubicacion("Cuadro garaje", 35)
    carga = servicio.anadir_carga("E01", "", "iluminacion_no_regulable", "led", 40, "U01")
    with pytest.raises(ErrorValidacion) as error:
        servicio.eliminar_ubicacion("U01")
    assert carga.nombre in error.value.errores[0]


# --- Guardar y abrir -----------------------------------------------------------------


def test_las_cargas_se_guardan_y_se_abren(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    servicio.anadir_varias_cargas("E01", 2, *LUZ)
    ruta = servicio.guardar_proyecto(servicio.ruta_para("casa"))
    servicio.cerrar_proyecto()
    servicio.abrir_proyecto(ruta)
    cargas = servicio.proyecto.todas_las_cargas()
    assert [(c.id, c.nombre, c.potencia_w) for c in cargas] == [
        ("C001", "Luz on/off 1", 40),
        ("C002", "Luz on/off 2", 40),
    ]
