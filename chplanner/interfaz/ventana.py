"""Ventana principal: cabecera, menú de pasos y contenido del paso actual.

La pantalla se divide en tres zonas que se pueden redibujar por separado
(funciones marcadas con @ui.refreshable):

- cabecera: nombre del proyecto y si hay cambios sin guardar.
- menú lateral: los cinco pasos del asistente.
- contenido: la pantalla del paso seleccionado.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from nicegui import ui

from chplanner import VERSION
from chplanner.interfaz import (
    pagina_cargas,
    pagina_documentacion,
    pagina_estancias,
    pagina_proyecto,
    pagina_resultados,
)
from chplanner.interfaz.acciones_guardar import guardar_proyecto

TITULO = "CHPlanner"
SUBTITULO = "Crestron Home Planner"

# Pasos del asistente: (número, nombre, icono). Los iconos son de Material Icons.
PASOS = [
    (1, "Proyecto", "folder_open"),
    (2, "Estancias", "meeting_room"),
    (3, "Cargas", "lightbulb"),
    (4, "Resultados", "calculate"),
    (5, "Documentación", "description"),
]

# Incremento de la versión actual, para mostrarlo en el menú.
INCREMENTO = 5


class Asistente:
    """Guarda el estado de la interfaz: qué paso se ve y qué estancia y pestaña están elegidas.

    Los datos de la vivienda NO están aquí, sino en el servicio del proyecto.
    """

    def __init__(self, servicio):
        self.servicio = servicio
        self.paso_actual = 1
        # Campo que recibe el cursor al redibujar (p. ej. "nueva_estancia"),
        # para poder añadir varias cosas seguidas sin usar el ratón.
        self.campo_con_foco = None

        # Paso 3: estancia elegida en el selector y pestaña (función) abierta.
        self.id_estancia_seleccionada = None
        self.funcion_seleccionada = None

        # carga cuyos datos están en el formulario (None = se está añadiendo una nueva)
        # y último tipo y ubicación elegidos en cada función, para añadir seguidas cargas parecidas.
        self.id_carga_en_edicion = None
        self.ultimos_valores = {}
        # Carga hasta la que hay que desplazar la lista al redibujarla (None = no desplazar)
        self.id_carga_visible = None

    def ir_al_paso(self, numero):
        self.paso_actual = numero
        self.campo_con_foco = None
        self.actualizar()

    def paso_disponible(self, numero):
        """El paso 1 siempre está disponible; los demás necesitan un proyecto abierto."""
        if numero == 1:
            return True
        return self.servicio.hay_proyecto()

    def actualizar(self):
        """Vuelve a dibujar toda la ventana con los datos actuales."""
        if not self.paso_disponible(self.paso_actual):
            self.paso_actual = 1
        mostrar_cabecera.refresh()
        mostrar_menu.refresh()
        mostrar_contenido.refresh()

    def actualizar_cabecera(self):
        """Solo redibuja la cabecera (por ejemplo, para mostrar "sin guardar")."""
        mostrar_cabecera.refresh()

    def actualizar_contenido(self):
        """Solo redibuja la zona central del contenido."""
        mostrar_contenido.refresh()


@ui.refreshable
def mostrar_cabecera(asistente):
    ui.icon("home", size="md")
    ui.label(TITULO).classes("text-lg font-bold")
    ui.label(SUBTITULO).classes("text-sm opacity-80")
    ui.space()
    servicio = asistente.servicio
    if servicio.hay_proyecto():
        texto = servicio.proyecto.nombre
        if servicio.modificado:
            texto += "  •  cambios sin guardar"
        ui.label(texto)
        # El botón Guardar está siempre a mano, en cualquier paso
        boton = ui.button("Guardar", icon="save", on_click=lambda: guardar_proyecto(asistente))
        boton.props("flat color=white no-caps")
        if not servicio.modificado:
            boton.disable()


@ui.refreshable
def mostrar_menu(asistente):
    for numero, nombre, icono in PASOS:
        es_el_actual = numero == asistente.paso_actual
        color = "primary" if es_el_actual else "grey-9"
        boton = ui.button(
            f"{numero}. {nombre}", icon=icono, color=color, on_click=crear_accion_ir_al_paso(asistente, numero)
        )
        boton.props("flat align=left no-caps").classes("w-full")
        if es_el_actual:
            boton.classes("bg-blue-1")
        if not asistente.paso_disponible(numero):
            boton.disable()
    ui.space()
    ui.label(f"Versión {VERSION} · incremento {INCREMENTO}").classes("text-caption text-grey-7")


def crear_accion_ir_al_paso(asistente, numero):
    """Devuelve la función que se ejecuta al pulsar el botón de un paso.

    Se crea en una función aparte para que cada botón recuerde su propio
    número de paso (si se escribiera la lambda directamente dentro del bucle,
    todos los botones irían al último paso).
    """
    return lambda: asistente.ir_al_paso(numero)


@ui.refreshable
def mostrar_contenido(asistente):
    with ui.column().classes("w-full max-w-6xl mx-auto p-4 gap-4"):
        if asistente.paso_actual == 1:
            pagina_proyecto.mostrar(asistente)
        elif asistente.paso_actual == 2:
            pagina_estancias.mostrar(asistente)
        elif asistente.paso_actual == 3:
            pagina_cargas.mostrar(asistente)
        elif asistente.paso_actual == 4:
            pagina_resultados.mostrar(asistente)
        else:
            pagina_documentacion.mostrar(asistente)


def registrar_paginas(servicio):
    """Registra la página principal de la aplicación.

    Es una aplicación de escritorio con un único usuario, así que basta con un
    único asistente y un único proyecto abierto para toda la aplicación.
    """
    asistente = Asistente(servicio)

    @ui.page("/")
    def pagina_principal():
        ui.colors(primary="#1f4e79")
        # Los botones desactivados, en gris y más tenues, para que se note sin pasar el ratón por encima
        ui.add_css(".q-btn.disabled { opacity: 0.4 !important; filter: grayscale(100%); }")
        with ui.header().classes("items-center gap-3"):
            mostrar_cabecera(asistente)
        with ui.left_drawer(value=True).classes("bg-grey-1 gap-1").props("width=220 bordered"):
            mostrar_menu(asistente)
        mostrar_contenido(asistente)
