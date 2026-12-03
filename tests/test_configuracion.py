"""Pruebas de las clases del resultado del cálculo (chplanner/dominio/configuracion.py).


Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from chplanner.dominio.configuracion import (
    NIVEL_AVISO,
    NIVEL_ERROR,
    CanalAsignado,
    Configuracion,
    Incidencia,
    ModuloAsignado,
)


def test_potencia_y_canales_libres_de_un_modulo():
    modulo = ModuloAsignado(
        id="M01",
        modelo="DIN-8SW8-I",
        funcion="iluminacion_no_regulable",
        ubicacion="U00",
        nombre_ubicacion="Cuadro principal de domótica",
        numero_canales=8,
        consumo_cresnet_w=5.4,
    )
    assert (modulo.potencia_total_w(), modulo.canales_libres()) == (0, 8)
    modulo.canales.append(CanalAsignado(1, "C001", "Luz on/off 1", "Salón", "led", 20))
    modulo.canales.append(CanalAsignado(2, "C002", "Motor 1", "Salón", "persiana", None))
    assert (modulo.potencia_total_w(), modulo.canales_libres()) == (20, 6)  # el motor cuenta 0 W


def test_los_avisos_no_invalidan_la_configuracion():
    configuracion = Configuracion(proyecto="Prueba", calibre_cable="18AWG")
    configuracion.incidencias.append(Incidencia(NIVEL_AVISO, "RC-05", "Subred al 85 %"))
    assert configuracion.es_valida() and len(configuracion.avisos()) == 1
    configuracion.incidencias.append(Incidencia(NIVEL_ERROR, "RS-03", "Ningún procesador basta"))
    assert not configuracion.es_valida() and len(configuracion.errores()) == 1
