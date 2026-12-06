"""Paso 5 · Documentación (CU-08 y CU-09, RF-13 y RF-14).

Genera los documentos PDF a partir de la configuración calculada en el paso 4.
Solo se pueden generar si la configuración es válida. Los PDF se guardan en
la carpeta documentacion del proyecto y se pueden abrir desde la pantalla.
Los dos documentos se muestran con la misma tarjeta (mostrar_documento).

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

    servicio = asistente.servicio
    se_puede_generar = motivo is None
    with ui.card().classes("w-full"):
        mostrar_documento(
            asistente,
            "Listado de materiales",
            "Equipos necesarios y sus unidades, en total y por cuadro.",
            servicio.ruta_listado(),
            servicio.generar_listado,
            se_puede_generar,
        )
    with ui.card().classes("w-full"):
        mostrar_documento(
            asistente,
            "Documento de conexionado",
            "Red Cresnet, carga conectada a cada canal de cada módulo e índice de cargas por estancia.",
            servicio.ruta_conexionado(),
            servicio.generar_conexionado,
            se_puede_generar,
        )


def motivo_para_no_generar(configuracion):
    """Por qué no se pueden generar los documentos, o None si se pueden generar."""
    if configuracion is None:
        return "Calcula la configuración en el paso 4 para poder generar los documentos."
    if not configuracion.es_valida():
        return "La configuración no es válida: corrige los errores del paso 4 para poder generar los documentos."
    return None


def mostrar_documento(asistente, titulo, descripcion, ruta, generar, se_puede_generar):
    """Tarjeta de un documento: botón para generarlo y, si ya existe, cuándo se generó y botón para abrirlo.

    generar es la operación del servicio que genera el documento. El PDF que
    ya existe se puede abrir aunque no se haya calculado la configuración (por
    ejemplo, al volver a abrir el proyecto otro día).
    """
    ui.label(titulo).classes("text-lg font-bold")
    ui.label(descripcion)
    with ui.row().classes("items-center gap-2"):
        boton_generar = ui.button(
            "Generar PDF", icon="picture_as_pdf", on_click=lambda: generar_documento(asistente, titulo, generar)
        )
        boton_generar.set_enabled(se_puede_generar)
        if ruta.exists():
            boton_abrir = ui.button("Abrir PDF", icon="open_in_new", on_click=lambda: abrir(ruta))
            boton_abrir.props("outline")
    if ruta.exists():
        fecha = datetime.fromtimestamp(ruta.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
        ui.label(f"Último generado el {fecha}: {ruta}").classes("text-sm text-grey-7")
        if es_anterior_al_calculo(ruta, asistente.servicio.configuracion):
            aviso = (
                "El fichero PDF actual se generó antes del último cálculo y puede no coincidir "
                "con la configuración: genéralo de nuevo."
            )
            with ui.row().classes("items-center gap-1 text-orange-9"):
                ui.icon("warning", size="xs")
                ui.label(aviso).classes("text-sm")


def es_anterior_al_calculo(ruta, configuracion):
    """True si el PDF se generó antes de calcular la configuración actual, así que puede estar desactualizado."""
    if configuracion is None:
        return False
    generado = datetime.fromtimestamp(ruta.stat().st_mtime)
    return generado < datetime.fromisoformat(configuracion.fecha_calculo)


def generar_documento(asistente, titulo, generar):
    """Genera el documento con la operación del servicio y avisa de dónde se ha guardado, o del error."""
    try:
        ruta = generar()
    except ErrorValidacion as error:
        mostrar_errores(error)
        return
    avisar(f"{titulo} generado en {ruta}")
    asistente.actualizar_contenido()


def abrir(ruta):
    """Abre el PDF con el programa que tenga asociado el sistema."""
    webbrowser.open(ruta.resolve().as_uri())
