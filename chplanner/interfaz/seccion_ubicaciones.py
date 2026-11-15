"""Bloque de pantalla para gestionar las ubicaciones de montaje (RF-16).

Una ubicación es un cuadro donde se montan módulos: el cuadro principal de
domótica (siempre a 0 m) o un cuadro secundario con su distancia aproximada al
principal. Este bloque se usa en el paso 2 y, a partir del incremento 2,
también en el paso 3, para poder crear un cuadro mientras se introducen las
cargas sin volver atrás.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from nicegui import ui

from chplanner.interfaz.componentes import (
    al_terminar_de_editar,
    bajar_al_final,
    crear_lista_desplazable,
    leer_numero,
    mostrar_errores,
)
from chplanner.servicio_proyecto import ErrorValidacion
from chplanner.validacion.datos_entrada import MAX_DISTANCIA_M

FOCO_NUEVA_UBICACION = "nueva_ubicacion"


def mostrar_ubicaciones(asistente):
    """Dibuja la línea para añadir arriba y, debajo, la lista de ubicaciones."""
    proyecto = asistente.servicio.proyecto
    ui.label(
        "Cuadros donde se montan los módulos y su distancia aproximada al cuadro principal. "
        "Se usan para comprobar la longitud de los ramales Cresnet."
    ).classes("text-grey-7")

    # Línea para añadir: siempre arriba, para no tener que bajar al final de la lista
    with ui.row().classes("items-center gap-2 no-wrap"):
        campo_nombre = ui.input("Nuevo cuadro secundario").classes("w-56")
        campo_distancia = ui.number("Distancia", min=0, max=MAX_DISTANCIA_M, suffix="m").classes("w-28")
        if asistente.campo_con_foco == FOCO_NUEVA_UBICACION:
            campo_nombre.props("autofocus")
        campo_distancia.on(
            "keydown.enter", lambda: anadir_ubicacion(asistente, campo_nombre.value, campo_distancia.value)
        )
        ui.button(
            "Añadir",
            icon="add",
            on_click=lambda: anadir_ubicacion(asistente, campo_nombre.value, campo_distancia.value),
        )

    # Lista: las ubicaciones nuevas aparecen al final, dentro de una caja con
    # su propia barra de desplazamiento
    ui.label(f"{len(proyecto.ubicaciones)} ubicaciones").classes("text-grey-7")
    with crear_lista_desplazable() as lista:
        for ubicacion in proyecto.ubicaciones:
            if ubicacion.es_cuadro_principal():
                with ui.row().classes("items-center gap-2 no-wrap"):
                    ui.label(ubicacion.id).classes("text-grey-7 w-10")
                    ui.label(ubicacion.nombre).classes("w-56 font-medium")
                    ui.label("0 m (referencia)").classes("text-grey-7")
            else:
                mostrar_fila_ubicacion(asistente, ubicacion)
    if asistente.campo_con_foco == FOCO_NUEVA_UBICACION:
        bajar_al_final(lista)


def mostrar_fila_ubicacion(asistente, ubicacion):
    with ui.row().classes("items-center gap-2 no-wrap"):
        ui.label(ubicacion.id).classes("text-grey-7 w-10")
        campo_nombre = ui.input(value=ubicacion.nombre).classes("w-56").props("dense")
        campo_distancia = (
            ui.number(value=ubicacion.distancia_m, min=0, max=MAX_DISTANCIA_M, suffix="m")
            .classes("w-28")
            .props("dense")
        )
        al_terminar_de_editar(
            campo_nombre,
            lambda: modificar_ubicacion(asistente, ubicacion.id, campo_nombre.value, campo_distancia.value),
        )
        al_terminar_de_editar(
            campo_distancia,
            lambda: modificar_ubicacion(asistente, ubicacion.id, campo_nombre.value, campo_distancia.value),
        )
        ui.button(icon="delete", on_click=lambda: eliminar_ubicacion(asistente, ubicacion.id)).props(
            "flat round color=negative"
        ).tooltip("Eliminar cuadro")


def anadir_ubicacion(asistente, nombre, distancia):
    try:
        asistente.servicio.anadir_ubicacion(nombre, leer_numero(distancia))
    except ErrorValidacion as error:
        mostrar_errores(error)
        return
    asistente.campo_con_foco = FOCO_NUEVA_UBICACION  # el cursor vuelve a la línea de añadir
    asistente.actualizar()


def modificar_ubicacion(asistente, id_ubicacion, nombre, distancia):
    try:
        asistente.servicio.modificar_ubicacion(id_ubicacion, nombre, leer_numero(distancia))
    except ErrorValidacion as error:
        mostrar_errores(error)
        asistente.actualizar()  # vuelve a mostrar los datos anteriores
        return
    asistente.actualizar_cabecera()


def eliminar_ubicacion(asistente, id_ubicacion):
    try:
        asistente.servicio.eliminar_ubicacion(id_ubicacion)
    except ErrorValidacion as error:
        mostrar_errores(error)
        return
    asistente.actualizar()
