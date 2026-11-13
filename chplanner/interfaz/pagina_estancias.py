"""Paso 2 · Estancias y ubicaciones de montaje (CU-02, RF-02 y RF-16).

La pantalla tiene dos columnas: las estancias a la izquierda y las ubicaciones
de montaje a la derecha. En las dos, la línea para añadir está arriba y los
elementos se van colocando debajo, dentro de una caja con su propia barra de
desplazamiento. Así la página no crece aunque haya muchas estancias.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from nicegui import ui

from chplanner.interfaz.componentes import (
    al_terminar_de_editar,
    bajar_al_final,
    confirmar,
    crear_lista_desplazable,
    mostrar_errores,
)
from chplanner.interfaz.seccion_ubicaciones import mostrar_ubicaciones
from chplanner.servicio_proyecto import ErrorValidacion

ESTILO_TITULO_TARJETA = "text-lg font-bold"
FOCO_NUEVA_ESTANCIA = "nueva_estancia"


def mostrar(asistente):
    ui.label("Paso 2 · Estancias y ubicaciones de montaje").classes("text-h5")
    with ui.row().classes("w-full gap-4 items-start no-wrap"):
        with ui.card().classes("flex-1"):
            ui.label("Estancias").classes(ESTILO_TITULO_TARJETA)
            mostrar_estancias(asistente)
        with ui.card().classes("flex-1"):
            ui.label("Ubicaciones de montaje").classes(ESTILO_TITULO_TARJETA)
            mostrar_ubicaciones(asistente)


def mostrar_estancias(asistente):
    """Dibuja la línea para añadir arriba y, debajo, la lista de estancias."""
    proyecto = asistente.servicio.proyecto
    ui.label("Habitaciones o zonas de la vivienda. Cada carga se asociará a una estancia.").classes("text-grey-7")

    # Línea para añadir: siempre arriba
    with ui.row().classes("items-center gap-2 no-wrap"):
        campo_nueva = ui.input("Nueva estancia").classes("w-64")
        # Si se acaba de añadir una estancia, el cursor vuelve aquí para escribir la siguiente
        if asistente.campo_con_foco == FOCO_NUEVA_ESTANCIA:
            campo_nueva.props("autofocus")
        campo_nueva.on("keydown.enter", lambda: anadir_estancia(asistente, campo_nueva.value))
        ui.button("Añadir", icon="add", on_click=lambda: anadir_estancia(asistente, campo_nueva.value))

    # Lista: las estancias nuevas aparecen al final, dentro de una caja con su
    # propia barra de desplazamiento
    ui.label(f"{len(proyecto.estancias)} estancias").classes("text-grey-7")
    with crear_lista_desplazable() as lista:
        if not proyecto.estancias:
            ui.label("Todavía no hay estancias. Escribe el nombre de la primera y pulsa Añadir.").classes("text-italic")
        for estancia in proyecto.estancias:
            mostrar_fila_estancia(asistente, estancia)
    if asistente.campo_con_foco == FOCO_NUEVA_ESTANCIA:
        bajar_al_final(lista)


def mostrar_fila_estancia(asistente, estancia):
    """Dibuja una estancia: nombre editable y botón de borrar.

    Cada fila se crea en su propia función para que las lambdas recuerden su
    propia estancia y su propio campo de texto.
    """
    with ui.row().classes("items-center gap-2 no-wrap"):
        ui.label(estancia.id).classes("text-grey-7 w-10")
        campo_nombre = ui.input(value=estancia.nombre).classes("w-64").props("dense")
        al_terminar_de_editar(campo_nombre, lambda: renombrar_estancia(asistente, estancia.id, campo_nombre.value))
        ui.button(icon="delete", on_click=lambda: eliminar_estancia(asistente, estancia)).props(
            "flat round color=negative"
        ).tooltip("Eliminar estancia")


def anadir_estancia(asistente, nombre):
    try:
        asistente.servicio.anadir_estancia(nombre)
    except ErrorValidacion as error:
        mostrar_errores(error)
        return
    asistente.campo_con_foco = FOCO_NUEVA_ESTANCIA
    asistente.actualizar()


def renombrar_estancia(asistente, id_estancia, nombre):
    try:
        asistente.servicio.renombrar_estancia(id_estancia, nombre)
    except ErrorValidacion as error:
        mostrar_errores(error)
        asistente.actualizar()  # vuelve a mostrar el nombre anterior
        return
    asistente.actualizar_cabecera()


async def eliminar_estancia(asistente, estancia):
    if estancia.cargas:
        pregunta = (
            f"La estancia «{estancia.nombre}» tiene {len(estancia.cargas)} cargas. ¿Eliminarla junto con sus cargas?"
        )
        if not await confirmar(pregunta, "Eliminar"):
            return
    asistente.servicio.eliminar_estancia(estancia.id)
    asistente.actualizar()
