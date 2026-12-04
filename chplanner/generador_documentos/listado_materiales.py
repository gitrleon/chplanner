"""Listado de materiales (incremento 5): los equipos de la configuración, en total y por cuadro.

El listado tiene dos partes:

1. Resumen: cada modelo con su descripción y sus unidades, para hacer el pedido.
2. Detalle por cuadro: lo que hay que montar en cada cuadro, en el orden de
   las ubicaciones del proyecto (el cuadro principal primero).

generar_listado lee la configuración del fichero JSON exportado y solo genera el PDF si es válida.
resumen y detalle_por_cuadro trabajan con ese diccionario y con el catálogo, del que sale la descripción de
cada modelo.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from datetime import date
from pathlib import Path

from reportlab.lib.units import mm

from chplanner import VERSION
from chplanner.dominio.modelo import ID_CUADRO_PRINCIPAL
from chplanner.formato_numeros import formatear_numero
from chplanner.generador_documentos import estilo_pdf
from chplanner.persistencia import abrir_configuracion

TITULO = "Listado de materiales"
COLUMNAS = ["Modelo", "Descripción", "Unidades"]
ANCHOS = [40 * mm, estilo_pdf.ANCHO_UTIL - 65 * mm, 25 * mm]


class ErrorDocumento(Exception):
    """No se puede generar el documento, porque la configuración no es válida."""


def generar_listado(ruta_configuracion, ruta_pdf, catalogo):
    """Genera el PDF del listado a partir de la configuración exportada y devuelve la ruta del PDF."""
    ruta_configuracion = Path(ruta_configuracion)
    configuracion = abrir_configuracion(ruta_configuracion)
    if not configuracion["valida"]:
        raise ErrorDocumento("La configuración no es válida: corrige los errores antes de generar el listado.")

    datos = [
        ("Proyecto", configuracion["proyecto"]),
        ("Fecha", date.today().strftime("%d/%m/%Y")),
        ("Cable Cresnet", configuracion["calibre_cable"]),
        ("Configuración", ruta_configuracion.name),
        ("Generado con", f"CHPlanner {VERSION}"),
    ]
    elementos = estilo_pdf.cabecera(TITULO, datos)
    elementos += _seccion_resumen(configuracion, catalogo)
    elementos += _seccion_detalle_cuadro(configuracion, catalogo)

    texto_pie = f"CHPlanner · {configuracion['proyecto']} · {TITULO}"
    return estilo_pdf.generar_pdf(ruta_pdf, TITULO, elementos, texto_pie)


def _seccion_resumen(configuracion, catalogo):
    """Título, tabla con todos los equipos y número total de equipos."""
    filas = resumen(configuracion, catalogo)
    total = 0
    for _, _, unidades in filas:
        total += unidades
    return [
        estilo_pdf.parrafo("1. Resumen", estilo_pdf.TITULO_SECCION),
        estilo_pdf.tabla(COLUMNAS, filas, ANCHOS, centradas=(2,)),
        estilo_pdf.parrafo(f"Total: {total} equipos", estilo_pdf.TEXTO_TOTAL),
    ]


def _seccion_detalle_cuadro(configuracion, catalogo):
    """Título y, por cada cuadro, su nombre con la distancia y la tabla de sus equipos."""
    elementos = [estilo_pdf.parrafo("2. Detalle por cuadro", estilo_pdf.TITULO_SECCION)]
    for ubicacion, filas in detalle_por_cuadro(configuracion, catalogo):
        titulo = ubicacion["nombre"]
        if ubicacion["id"] != ID_CUADRO_PRINCIPAL:
            titulo += f" - ( a {formatear_numero(ubicacion['distancia_m'])} m del cuadro principal )"
        elementos.append(estilo_pdf.apartado(titulo, estilo_pdf.tabla(COLUMNAS, filas, ANCHOS, centradas=(2,))))
    return elementos


def resumen(configuracion, catalogo):
    """Filas (modelo, descripción, unidades) de todos los equipos, en el orden de cantidades()."""
    filas = []
    for modelo, unidades in configuracion["cantidades"].items():
        filas.append((modelo, catalogo.descripcion_equipo(modelo), unidades))
    return filas


def detalle_por_cuadro(configuracion, catalogo):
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

    detalle = []
    for ubicacion in configuracion["ubicaciones"]:
        filas = []
        for modelo, unidades in cantidades_por_cuadro[ubicacion["id"]].items():
            filas.append((modelo, catalogo.descripcion_equipo(modelo), unidades))
        if filas:
            detalle.append((ubicacion, filas))
    return detalle


def _sumar_equipo(cantidades, id_ubicacion, modelo):
    """Suma una unidad del modelo en la ubicación."""
    equipos = cantidades[id_ubicacion]
    equipos[modelo] = equipos.get(modelo, 0) + 1
