"""Línea de órdenes de CHPlanner: calcula un proyecto sin la interfaz gráfica.

Es otra interfaz sobre el servicio del proyecto, como la gráfica: abre el
proyecto, lo valida y lo calcula con las mismas operaciones.

Uso:
    python -m chplanner proyecto.json                -> muestra el resumen
    python -m chplanner proyecto.json -o salida.json -> además guarda la configuración
    python -m chplanner proyecto.json --listado      -> además genera el listado de materiales en PDF
    python -m chplanner proyecto.json --conexionado  -> además genera el documento de conexionado en PDF

Devuelve el código 0 si la configuración es válida, 1 si no lo es y 2 si el
proyecto o el catálogo no se pueden usar.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import argparse
import sys
from pathlib import Path

from chplanner import persistencia
from chplanner.dominio.catalogo import ErrorCatalogo, cargar_catalogo
from chplanner.servicio_proyecto import ErrorValidacion, ServicioProyecto

VALIDA = 0
NO_VALIDA = 1
NO_SE_PUEDE_CALCULAR = 2


def main(argumentos=None):
    opciones = leer_argumentos(argumentos)
    try:
        catalogo = cargar_catalogo(opciones.catalogo)
        servicio = ServicioProyecto(catalogo, Path(opciones.proyecto).parent)
        servicio.abrir_proyecto(opciones.proyecto)
        configuracion = servicio.calcular_configuracion()
    except (ErrorCatalogo, ErrorValidacion) as error:
        print("\n".join(error.errores), file=sys.stderr)
        return NO_SE_PUEDE_CALCULAR

    mostrar_resumen(configuracion)
    if opciones.salida:
        ruta = persistencia.guardar_configuracion(configuracion, opciones.salida)
        print(f"Configuración guardada en {ruta}")
    if opciones.listado:
        generar_documento("Listado de materiales", servicio.generar_listado)
    if opciones.conexionado:
        generar_documento("Documento de conexionado", servicio.generar_conexionado)
    if configuracion.es_valida():
        return VALIDA
    return NO_VALIDA


def leer_argumentos(argumentos):
    parser = argparse.ArgumentParser(
        prog="python -m chplanner", description="Calcula la configuración de un proyecto de CHPlanner"
    )
    parser.add_argument("proyecto", help="fichero JSON del proyecto")
    parser.add_argument("-o", "--salida", help="fichero JSON donde guardar la configuración calculada")
    parser.add_argument("--listado", action="store_true", help="genera el listado de materiales en PDF")
    parser.add_argument("--conexionado", action="store_true", help="genera el documento de conexionado en PDF")
    parser.add_argument("--catalogo", help="catálogo alternativo (por defecto, datos/catalogo.json)")
    return parser.parse_args(argumentos)


def generar_documento(nombre, generar):
    """Genera un documento con la función del servicio y muestra su ruta, o explica por qué no se puede."""
    try:
        ruta = generar()
    except ErrorValidacion as error:
        print("\n".join(error.errores), file=sys.stderr)
        return
    print(f"{nombre} generado en {ruta}")


def mostrar_resumen(configuracion):
    print(f"Proyecto: {configuracion.proyecto}")
    print(f"Configuración válida: {'sí' if configuracion.es_valida() else 'no'}")
    for modelo, unidades in configuracion.cantidades().items():
        print(f"  {unidades} x {modelo}")
    for incidencia in configuracion.incidencias:
        print(f"[{incidencia.nivel.upper()} {incidencia.regla}] {incidencia.mensaje}")
