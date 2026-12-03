"""Paso 5 · Documentación (CU-08 Generar listado de materiales, RF-13).

Genera los documentos PDF a partir de la configuración calculada en el paso 4.
Solo se pueden generar si la configuración es válida. Los PDF se guardan en
la carpeta documentacion del proyecto y se pueden abrir desde la pantalla.

El documento de conexionado se añadirá en el incremento 6.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import webbrowser
from datetime import datetime

from nicegui import ui

from chplanner.interfaz.componentes import avisar, mostrar_errores
from chplanner.servicio_proyecto import ErrorValidacion


def mostrar(asistente):
    ui.label("Paso 5 · Documentación").classes("text-h5")
    motivo = motivo_para_no_generar(asistente.servicio.configuracion)
    if motivo is not None:
        with ui.column().classes("gap-2"):
            ui.label(motivo).classes("text-negative")
            ui.button("Ir a Resultados", icon="calculate", on_click=lambda: asistente.ir_al_paso(4)).props("outline")

    with ui.card().classes("w-full"):
        mostrar_listado_materiales(asistente, se_puede_generar=motivo is None)
    with ui.card().classes("w-full"):
        ui.label("Documento de conexionado").classes("text-lg font-bold")
        ui.label("Se añadirá en el incremento 6.").classes("text-grey-7")


def motivo_para_no_generar(configuracion):
    """Por qué no se pueden generar los documentos, o None si se pueden generar."""
    if configuracion is None:
        return "Calcula la configuración en el paso 4 para poder generar los documentos."
    if not configuracion.es_valida():
        return "La configuración no es válida: corrige los errores del paso 4 para poder generar los documentos."
    return None


def mostrar_listado_materiales(asistente, se_puede_generar):
    """Botón para generar el listado. Si ya existe mostrar botón para abrirlo.

    El PDF que ya existe se puede abrir aunque no se haya calculado la
    configuración (por ejemplo, al volver a abrir el proyecto otro día).
    """
    ruta = asistente.servicio.ruta_listado()
    ui.label("Listado de materiales").classes("text-lg font-bold")
    ui.label("Equipos necesarios y sus unidades, en total y por cuadro.")
    with ui.row().classes("items-center gap-2"):
        boton_generar = ui.button(
            "Generar listado", icon="picture_as_pdf", on_click=lambda: generar_listado_materiales(asistente)
        )

        boton_generar.set_enabled(se_puede_generar)
        if ruta.exists():
            boton_abrir = ui.button("Abrir PDF", icon="open_in_new", on_click=lambda: abrir(ruta))
            boton_abrir.props("outline")
    if ruta.exists():
        fecha = datetime.fromtimestamp(ruta.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
        ui.label(f"Último generado el {fecha}: {ruta}").classes("text-sm text-grey-7")


def generar_listado_materiales(asistente):
    try:
        ruta = asistente.servicio.generar_listado()
    except ErrorValidacion as error:
        mostrar_errores(error)
        return
    avisar(f"Listado de materiales generado en {ruta}")
    asistente.actualizar_contenido()


def abrir(ruta):
    """Abre el PDF con el programa que tenga asociado el sistema."""
    webbrowser.open(ruta.resolve().as_uri())
