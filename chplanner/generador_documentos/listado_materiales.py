"""Listado de materiales (incremento 5): los equipos de la configuración, en total y por cuadro.

El listado tiene dos partes:

1. Resumen: cada modelo con su descripción y sus unidades, para hacer el pedido.
2. Desglose por cuadro: lo que hay que montar en cada cuadro, en el orden de
   las ubicaciones del proyecto (el cuadro principal primero).

Las funciones trabajan con el diccionario de la configuración, con la forma del
JSON que genera Configuracion.a_diccionario() y con el catálogodel que sale la
descripción de cada modelo.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from chplanner.dominio.modelo import ID_CUADRO_PRINCIPAL


def resumen(configuracion, catalogo):
    """Filas (modelo, descripción, unidades) de todos los equipos, en el orden de cantidades()."""
    filas = []
    for modelo, unidades in configuracion["cantidades"].items():
        filas.append((modelo, catalogo.descripcion_equipo(modelo), unidades))
    return filas


def desglose_por_cuadro(configuracion, catalogo):
    """Lista de (ubicación, filas) con los equipos de cada cuadro; los cuadros sin equipos no aparecen.

    El procesador va en el cuadro principal, y cada bridge, fuente y módulo, en
    su ubicación. Las filas tienen la misma forma que las del resumen.
    """
    cantidades_por_cuadro = {}
    for ubicacion in configuracion["ubicaciones"]:
        cantidades_por_cuadro[ubicacion["id"]] = {}
    _sumar_equipo(cantidades_por_cuadro, ID_CUADRO_PRINCIPAL, configuracion["procesador"]["modelo"])
    for grupo in ("bridges", "fuentes", "modulos"):
        for equipo in configuracion[grupo]:
            _sumar_equipo(cantidades_por_cuadro, equipo["ubicacion"], equipo["modelo"])

    desglose = []
    for ubicacion in configuracion["ubicaciones"]:
        filas = []
        for modelo, unidades in cantidades_por_cuadro[ubicacion["id"]].items():
            filas.append((modelo, catalogo.descripcion_equipo(modelo), unidades))
        if filas:
            desglose.append((ubicacion, filas))
    return desglose


def _sumar_equipo(cantidades, id_ubicacion, modelo):
    """Suma una unidad del modelo en la ubicación."""
    equipos = cantidades[id_ubicacion]
    equipos[modelo] = equipos.get(modelo, 0) + 1
