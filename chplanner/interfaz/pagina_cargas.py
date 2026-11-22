"""Paso 3 · Cargas (CU-03 a CU-05, RF-03 a RF-05).

Arriba hay un selector de estancia y, debajo, una pestaña por cada función del
catálogo. Las pestañas, sus nombres y los tipos salen del catálogo, así que
esta pantalla no cambia si se añade un tipo nuevo (RNF-03).

Solo se pueden introducir cargas de las funciones habilitadas en el servicio
(en el incremento 2, la iluminación no regulable). Las demás pestañas se ven
en gris y, al abrirlas, indican en qué incremento estarán disponibles.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from nicegui import ui

# Incremento en el que se habilita cada función (apartado 4.3 de la memoria).
# Solo se usa para explicar al usuario por qué una pestaña aún no está disponible.
INCREMENTO_FUNCION = {"iluminacion_no_regulable": 2, "iluminacion_regulable": 3, "motor": 4}


def mostrar(asistente):
    ui.label("Paso 3 · Cargas").classes("text-h5")
    proyecto = asistente.servicio.proyecto
    
    if not proyecto.estancias:
        ui.label("Primero añade al menos una estancia.")
        ui.button("Ir a estancias", icon="arrow_back", on_click=lambda: asistente.ir_al_paso(2))
        return

    estancia = estancia_actual(asistente)
    mostrar_selector_estancia(asistente, estancia)
    with ui.card().classes("w-full"):
        mostrar_pestanas(asistente, estancia)


# =============================================================================
# Selector de estancia
# =============================================================================


def estancia_actual(asistente):
    """Devuelve la estancia elegida. Si no hay ninguna elegida (o se ha eliminado), la primera."""
    proyecto = asistente.servicio.proyecto
    estancia = proyecto.buscar_estancia(asistente.id_estancia_seleccionada)
    if estancia is None:
        estancia = proyecto.estancias[0]
        asistente.id_estancia_seleccionada = estancia.id
    return estancia


def texto_estancia(estancia):
    """Texto de una estancia en el selector: "Salón · 3 cargas"."""
    numero = len(estancia.cargas)
    return f"{estancia.nombre} · {numero} carga{'' if numero == 1 else 's'}"


def mostrar_selector_estancia(asistente, estancia):
    """Selector con el número de cargas de cada estancia y flechas para pasar a la anterior o la siguiente."""
    estancias = asistente.servicio.proyecto.estancias
    opciones = {}
    for una_estancia in estancias:
        opciones[una_estancia.id] = texto_estancia(una_estancia)
    posicion = estancias.index(estancia)
    anterior = estancias[posicion - 1] if posicion > 0 else None
    siguiente = estancias[posicion + 1] if posicion < len(estancias) - 1 else None

    with ui.row().classes("w-full items-center gap-2 p-3 rounded bg-blue-1"):
        boton_anterior = ui.button(icon="chevron_left", on_click=lambda: cambiar_estancia(asistente, anterior.id))
        boton_anterior.props("flat round color=primary").tooltip("Estancia anterior")
        if anterior is None:
            boton_anterior.disable()

        selector = ui.select(
            options=opciones,
            value=estancia.id,
            label="Estancia",
            on_change=lambda evento: cambiar_estancia(asistente, evento.value),
        )
        selector.classes("w-96 text-lg").props("outlined bg-color=white")
        with selector.add_slot("prepend"):
            ui.icon("meeting_room", color="primary")

        boton_siguiente = ui.button(icon="chevron_right", on_click=lambda: cambiar_estancia(asistente, siguiente.id))
        boton_siguiente.props("flat round color=primary").tooltip("Estancia siguiente")
        if siguiente is None:
            boton_siguiente.disable()

        ui.label(f"Estancia {posicion + 1} de {len(estancias)}").classes("text-grey-7")


def cambiar_estancia(asistente, id_estancia):
    asistente.id_estancia_seleccionada = id_estancia
    asistente.actualizar_contenido()


# =============================================================================
# Pestañas: una por función
# =============================================================================


def mostrar_pestanas(asistente, estancia):
    servicio = asistente.servicio
    catalogo = servicio.catalogo
    funciones = catalogo.funciones()
    if asistente.funcion_seleccionada not in funciones:
        asistente.funcion_seleccionada = primera_funcion_habilitada(servicio, funciones)

    # La pestaña elegida se rellena de color para distinguirla bien de las demás
    pestanas = ui.tabs(
        value=asistente.funcion_seleccionada,
        on_change=lambda evento: cambiar_funcion(asistente, evento.value),
    )
    pestanas.classes("w-full bg-grey-2 rounded-borders")
    pestanas.props("align=left no-caps active-color=white active-bg-color=primary indicator-color=transparent")
    with pestanas:
        for funcion in funciones:
            numero = len(estancia.cargas_de_funcion(funcion))
            pestana = ui.tab(funcion, label=f"{catalogo.nombre_funcion(funcion)} ({numero})")
            if not servicio.funcion_habilitada(funcion):
                # No se usa "disable" para que se pueda abrir y leer por qué no está disponible
                pestana.style("opacity: 0.6")
                

    with ui.tab_panels(pestanas, value=asistente.funcion_seleccionada).classes("w-full"):
        for funcion in funciones:
            with ui.tab_panel(funcion):
                if servicio.funcion_habilitada(funcion):
                    mostrar_cargas_de_funcion(asistente, estancia, funcion)
                else:
                    mostrar_funcion_no_habilitada(catalogo, estancia, funcion)


def primera_funcion_habilitada(servicio, funciones):
    """Pestaña que se abre la primera vez: la primera función habilitada."""
    for funcion in funciones:
        if servicio.funcion_habilitada(funcion):
            return funcion
    return funciones[0]


def cambiar_funcion(asistente, funcion):
    # Solo se recuerda la pestaña abierta; NiceGUI ya la muestra, no hace falta redibujar.
    asistente.funcion_seleccionada = funcion


def texto_no_habilitada(catalogo, funcion):
    incremento = INCREMENTO_FUNCION.get(funcion)
    cuando = f"en el incremento {incremento}" if incremento else "más adelante"
    return f"{catalogo.nombre_funcion(funcion)}: se podrá introducir y calcular {cuando}."


def mostrar_funcion_no_habilitada(catalogo, estancia, funcion):
    """Panel de una función que aún no se puede introducir.

    Si el proyecto se ha abierto desde un fichero que ya tiene cargas de esta
    función, se listan para que el usuario sepa que existen.
    """
    with ui.row().classes("items-center gap-2 text-grey-7"):
        ui.icon("schedule")
        ui.label(texto_no_habilitada(catalogo, funcion))
    cargas = estancia.cargas_de_funcion(funcion)
    if cargas:
        ui.label(f"Esta estancia ya tiene {len(cargas)} carga(s) de este tipo, leídas del fichero:").classes(
            "text-grey-7"
        )
        for carga in cargas:
            ui.label(f"• {carga.id} · {carga.nombre} · {catalogo.tipos(funcion).get(carga.tipo, carga.tipo)}")


def mostrar_cargas_de_funcion(asistente, estancia, funcion):
    """Contenido de una pestaña habilitada. El formulario y la lista se añaden en la etapa 5b."""
    ui.label("Aquí irán el formulario para añadir cargas y la lista de cargas de la estancia.").classes(
        "text-italic text-grey-7"
    )