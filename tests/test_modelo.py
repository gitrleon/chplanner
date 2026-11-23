"""Pruebas del modelo de datos: conversión entre objetos y el formato JSON.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from chplanner.dominio.modelo import Proyecto


def test_proyecto_nuevo_tiene_el_cuadro_principal_a_0_m():
    proyecto = Proyecto(nombre="Casa")
    assert len(proyecto.ubicaciones) == 1
    assert proyecto.ubicaciones[0].id == "U00"
    assert proyecto.ubicaciones[0].distancia_m == 0


def test_leer_y_volver_a_escribir_no_cambia_nada(datos_vivienda):
    """Las luces se guardan con tipo_luminaria y potencia, y los motores con tipo_motor y sin potencia."""
    proyecto = Proyecto.desde_diccionario(datos_vivienda)
    assert proyecto.a_diccionario() == datos_vivienda


def test_busquedas(datos_vivienda):
    proyecto = Proyecto.desde_diccionario(datos_vivienda)
    assert proyecto.buscar_estancia("E02").nombre == "Garaje"
    assert proyecto.buscar_ubicacion("U01").distancia_m == 35
    carga, estancia = proyecto.buscar_carga("C002")
    assert carga.tipo == "persiana" and estancia.id == "E01"
    assert proyecto.buscar_carga("C999") == (None, None)
    assert len(proyecto.todas_las_cargas()) == 3


def test_cargas_de_una_funcion(datos_vivienda):
    proyecto = Proyecto.desde_diccionario(datos_vivienda)
    salon = proyecto.buscar_estancia("E01")
    assert [c.id for c in salon.cargas_de_funcion("motor")] == ["C002"]
    assert salon.cargas_de_funcion("iluminacion_no_regulable") == []
