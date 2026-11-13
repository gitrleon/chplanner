"""Paso 1 · Proyecto: crear, abrir, guardar y cerrar (CU-01, RF-01).

Los comentarios A1 a A4 se refieren a los flujos alternativos de la Tabla A.1.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from nicegui import ui

from chplanner.interfaz.acciones_guardar import guardar_proyecto, guardar_proyecto_como
from chplanner.interfaz.componentes import al_terminar_de_editar, avisar, confirmar, mostrar_errores
from chplanner.servicio_proyecto import ErrorValidacion

ESTILO_TITULO_TARJETA = "text-lg font-bold"


def mostrar(asistente):
    ui.label("Paso 1 · Proyecto").classes("text-h5")
    if asistente.servicio.hay_proyecto():
        mostrar_proyecto_abierto(asistente)
    else:
        mostrar_nuevo_proyecto(asistente)
        mostrar_abrir_proyecto(asistente)


# --- Sin proyecto abierto ---------------------------------------------------------


def mostrar_nuevo_proyecto(asistente):
    calibres = asistente.servicio.catalogo.calibres_cable()
    with ui.card().classes("w-full"):
        ui.label("Nuevo proyecto").classes(ESTILO_TITULO_TARJETA)
        with ui.row().classes("items-center gap-4"):
            campo_nombre = ui.input("Nombre del proyecto").classes("w-80")
            campo_calibre = ui.select(options=calibres, value=calibres[0], label="Calibre del cable Cresnet").classes(
                "w-48"
            )
            ui.button(
                "Crear proyecto",
                icon="add",
                on_click=lambda: crear_proyecto(asistente, campo_nombre.value, campo_calibre.value),
            )


def mostrar_abrir_proyecto(asistente):
    servicio = asistente.servicio
    with ui.card().classes("w-full"):
        ui.label("Abrir proyecto").classes(ESTILO_TITULO_TARJETA)

        proyectos = servicio.proyectos_guardados()
        if proyectos:
            # Diccionario {ruta completa: nombre del fichero}: el usuario ve el
            # nombre y la aplicación recibe la ruta.
            opciones = {}
            for ruta in proyectos:
                opciones[str(ruta)] = ruta.name
            with ui.row().classes("items-center gap-4"):
                selector = ui.select(options=opciones, value=str(proyectos[0]), label="Proyectos guardados").classes(
                    "w-80"
                )
                ui.button("Abrir", icon="folder_open", on_click=lambda: abrir_proyecto(asistente, selector.value))
        else:
            ui.label("Todavía no hay proyectos guardados.").classes("text-grey-7")
        ui.label(f"Carpeta de proyectos: {servicio.carpeta_proyectos}").classes("text-caption text-grey-7")

        with ui.row().classes("items-center gap-4"):
            campo_ruta = ui.input("O escribe la ruta completa de un fichero JSON").classes("w-[32rem]")
            ui.button("Abrir fichero", icon="file_open", on_click=lambda: abrir_proyecto(asistente, campo_ruta.value))


def crear_proyecto(asistente, nombre, calibre):
    try:
        asistente.servicio.nuevo_proyecto(nombre, calibre)
    except ErrorValidacion as error:
        mostrar_errores(error)
        return
    avisar(f"Proyecto «{asistente.servicio.proyecto.nombre}» creado. Ahora añade las estancias.")
    asistente.ir_al_paso(2)


def abrir_proyecto(asistente, ruta):
    """A1: abrir un proyecto guardado en lugar de crear uno nuevo."""
    if not ruta or ruta.strip() == "":
        ui.notify("Elige un proyecto o escribe la ruta de un fichero.", type="warning")
        return
    try:
        asistente.servicio.abrir_proyecto(ruta.strip())
    except ErrorValidacion as error:  # A2: el fichero no es válido
        mostrar_errores(error)
        return
    avisar(f"Proyecto «{asistente.servicio.proyecto.nombre}» abierto.")
    asistente.actualizar()


# --- Con un proyecto abierto ------------------------------------------------------


def mostrar_proyecto_abierto(asistente):
    servicio = asistente.servicio
    proyecto = servicio.proyecto

    with ui.card().classes("w-full"):
        ui.label("Datos del proyecto").classes(ESTILO_TITULO_TARJETA)
        with ui.row().classes("items-center gap-4"):
            campo_nombre = ui.input("Nombre del proyecto", value=proyecto.nombre).classes("w-80")
            campo_calibre = ui.select(
                options=servicio.catalogo.calibres_cable(),
                value=proyecto.calibre_cable,
                label="Calibre del cable Cresnet",
            ).classes("w-48")

        # Los cambios se aplican al salir del campo, al pulsar Intro o al elegir otro calibre.
        al_terminar_de_editar(campo_nombre, lambda: modificar_datos(asistente, campo_nombre.value, campo_calibre.value))
        campo_calibre.on_value_change(lambda: modificar_datos(asistente, campo_nombre.value, campo_calibre.value))

        ui.label(f"{len(proyecto.estancias)} estancias")
        if servicio.ruta is None:
            ui.label("Todavía no se ha guardado.").classes("text-grey-7")
        else:
            ui.label(f"Fichero: {servicio.ruta}").classes("text-grey-7")

        with ui.row().classes("gap-2"):
            ui.button("Guardar", icon="save", on_click=lambda: guardar_proyecto(asistente))
            ui.button("Guardar como", icon="save_as", on_click=lambda: guardar_proyecto_como(asistente)).props(
                "outline"
            )
            ui.button("Cerrar proyecto", icon="close", on_click=lambda: cerrar_proyecto(asistente)).props("outline")


def modificar_datos(asistente, nombre, calibre):
    try:
        asistente.servicio.modificar_datos_proyecto(nombre, calibre)
    except ErrorValidacion as error:
        mostrar_errores(error)
        asistente.actualizar()  # vuelve a mostrar los datos anteriores
        return
    asistente.actualizar_cabecera()


async def cerrar_proyecto(asistente):
    if asistente.servicio.modificado:  # A4: hay cambios sin guardar
        if not await confirmar("Hay cambios sin guardar. ¿Cerrar el proyecto sin guardar?", "Cerrar sin guardar"):
            return
    asistente.servicio.cerrar_proyecto()
    asistente.actualizar()
