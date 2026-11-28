"""Paso 4 · Resultados (CU-06 Calcular configuración, RF-06 a RF-12).

El usuario pulsa «Calcular configuración» y la pantalla muestra, de arriba abajo:

1. si la configuración es válida, con sus errores y avisos y la regla que los produce;
2. los equipos necesarios y sus unidades, junto al procesador elegido y los
   recursos que requiere la instalación frente a sus límites.

Cualquier cambio en el proyecto borra el resultado (ServicioProyecto), así
que lo que se ve siempre corresponde a los datos actuales.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from nicegui import ui

from chplanner.dominio.configuracion import NIVEL_ERROR
from chplanner.interfaz.componentes import avisar, mostrar_errores
from chplanner.servicio_proyecto import ErrorValidacion


def mostrar(asistente):
    ui.label("Paso 4 · Resultados").classes("text-h5")
    configuracion = asistente.servicio.configuracion
    with ui.row().classes("items-center gap-2"):
        ui.button("Calcular configuración", icon="calculate", on_click=lambda: calcular(asistente))
        if configuracion is not None:
            boton_exportar = ui.button(
                "Exportar configuración", icon="data_object", on_click=lambda: exportar(asistente)
            )
            boton_exportar.props("outline")

    if configuracion is None:
        ui.label("Pulsa «Calcular configuración» para elegir y dimensionar los equipos con los datos actuales.")
        return

    mostrar_estado(configuracion)
    with ui.row().classes("w-full gap-4 items-start no-wrap"):
        with ui.card().classes("flex-1"):
            mostrar_equipos(asistente, configuracion)
        with ui.card().classes("flex-1"):
            mostrar_procesador(asistente, configuracion)


# =============================================================================
# Acciones
# =============================================================================


def calcular(asistente):
    try:
        configuracion = asistente.servicio.calcular_configuracion()
    except ErrorValidacion as error:
        mostrar_errores(error)
        return
    if configuracion.es_valida():
        avisar("Configuración calculada.")
    else:
        ui.notify("La configuración no es válida. Revisa los errores.", type="warning")
    asistente.actualizar_contenido()


def exportar(asistente):
    try:
        ruta = asistente.servicio.exportar_configuracion()
    except OSError as error:
        ui.notify(f"No se ha podido guardar el fichero: {error}", type="negative", multi_line=True)
        return
    avisar(f"Configuración guardada en {ruta}")


# =============================================================================
# Bloques de la pantalla
# =============================================================================


def mostrar_estado(configuracion):
    """Resultado general y lista de errores y avisos, con la regla que produce cada uno."""
    errores = configuracion.errores()
    avisos = configuracion.avisos()
    if errores:
        color, icono = "bg-red-1 text-negative", "error"
        texto = f"La configuración no es válida: {len(errores)} error(es)."
    elif avisos:
        color, icono = "bg-orange-1 text-warning", "warning"
        texto = f"Configuración válida, con {len(avisos)} aviso(s) que conviene revisar."
    else:
        color, icono = "bg-green-1 text-positive", "check_circle"
        texto = "Configuración válida. Se cumplen todas las reglas."

    with ui.card().classes(f"w-full {color}"):
        with ui.row().classes("items-center gap-2 no-wrap"):
            ui.icon(icono, size="md")
            ui.label(texto).classes("font-bold")
        for incidencia in configuracion.incidencias:
            color_incidencia = "negative" if incidencia.nivel == NIVEL_ERROR else "warning"
            with ui.row().classes("items-start gap-2 no-wrap text-black"):
                ui.badge(incidencia.regla, color=color_incidencia)
                ui.label(incidencia.mensaje)


def mostrar_equipos(asistente, configuracion):
    """Equipos necesarios y sus unidades: es la base del listado de materiales."""
    catalogo = asistente.servicio.catalogo
    ui.label("Equipos").classes("text-lg font-bold")
    columnas = [
        {"name": "modelo", "label": "Modelo", "field": "modelo", "align": "left"},
        {"name": "descripcion", "label": "Descripción", "field": "descripcion", "align": "left"},
        {"name": "unidades", "label": "Unidades", "field": "unidades", "align": "right"},
    ]
    filas = []
    for modelo, unidades in configuracion.cantidades().items():
        filas.append({"modelo": modelo, "descripcion": catalogo.descripcion(modelo), "unidades": unidades})
    ui.table(columns=columnas, rows=filas, row_key="modelo").props("flat dense").classes("w-full")


def mostrar_procesador(asistente, configuracion):
    """Procesador elegido y recursos requeridos frente a sus límites (RS-01 a RS-03)."""
    catalogo = asistente.servicio.catalogo
    ui.label("Procesador").classes("text-lg font-bold")
    if configuracion.procesador is not None:
        ui.label(f"{configuracion.procesador}: el de menor capacidad que cumple todos los límites.")
    else:
        ui.label("Ningún procesador admite la instalación con un único procesador.").classes("text-negative")

    for categoria, requerido in configuracion.recursos_requeridos.items():
        limite = configuracion.limites_procesador[categoria]
        with ui.row().classes("w-full items-center gap-2 no-wrap"):
            ui.label(catalogo.nombre_categoria(categoria)).classes("w-48")
            color = "negative" if requerido > limite else "primary"
            ui.linear_progress(value=min(requerido / limite, 1), show_value=False, color=color)
            ui.label(f"{requerido} / {limite}").classes("w-20 text-right")
