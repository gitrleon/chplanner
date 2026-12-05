"""Paso 3 · Cargas (CU-03 a CU-05, RF-03 a RF-05).

Arriba hay un selector de estancia y, debajo, una pestaña por cada función del
catálogo. Las pestañas, sus nombres y los tipos salen del catálogo, así que
esta pantalla no cambia si se añade un tipo nuevo (RNF-03).

Dentro de la pestaña de una función habilitada hay dos paneles:

- a la izquierda, el formulario para añadir cargas o modificar la que se está
  editando. Al añadir se puede indicar una cantidad para crear de una vez
  varias cargas iguales, con nombres automáticos;
- a la derecha, la lista de cargas de la estancia, con un botón para editar
  cada una (sus datos pasan al formulario) y otro para eliminarla.

Solo se pueden introducir cargas de las funciones habilitadas en el servicio
Si alguna no lo estuviera, su pestaña se vería en gris e indicaría en qué incremento
estará disponible.

Las ubicaciones de montaje se gestionan en el paso 2; aquí solo se elige una.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from nicegui import ui

from chplanner.formato_numeros import formatear_numero
from chplanner.interfaz.componentes import leer_numero, mostrar_errores
from chplanner.servicio_proyecto import ErrorValidacion

# Incremento en el que se habilita cada función.
INCREMENTO_FUNCION = {"iluminacion_no_regulable": 2, "iluminacion_regulable": 3, "motor": 4}

FOCO_NUEVA_CARGA = "nueva_carga"

# Potencia que se propone al elegir cada tipo. Son valores por defecto que el
# usuario corrige con la potencia real del circuito: una bombilla incandescente
# típica de 60 W y un circuito LED 20 W.
POTENCIA_TIPICA_W = {"incandescente": 60, "led": 20}

# Elementos de la lista de cargas que se ve ahora, por id de carga. Se rellena
# cada vez que se dibuja la lista y permite resaltar una carga sin redibujarla.
elementos_lista = {}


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

    with ui.row().classes("w-full items-center gap-2 p-3 rounded bg-blue-grey-2"):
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
    asistente.id_carga_en_edicion = None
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
    """Contenido de una pestaña habilitada: formulario a la izquierda y lista a la derecha."""
    catalogo = asistente.servicio.catalogo
    if not catalogo.requiere_potencia(funcion):
        ui.label("En los motores no se pide la potencia: su consumo no se tiene en cuenta (regla RD-06).").classes(
            "text-grey-7"
        )

    with ui.row().classes("w-full gap-4 items-start no-wrap"):
        with ui.card().classes("w-80 shrink-0").props("flat bordered"):
            mostrar_panel_formulario(asistente, estancia, funcion)
        with ui.card().classes("flex-1 min-w-0").props("flat bordered"):
            mostrar_lista_cargas(asistente, estancia, funcion)


# =============================================================================
# Panel izquierdo: formulario para añadir o modificar
# =============================================================================


@ui.refreshable
def mostrar_panel_formulario(asistente, estancia, funcion):
    """Formulario para añadir o, si hay una carga en edición, para modificarla.

    Es una zona refrescable propia: al pulsar editar o cancelar solo se redibuja
    este panel, y la lista de la derecha no se mueve.
    """
    carga_en_edicion = None
    for carga in estancia.cargas_de_funcion(funcion):
        if carga.id == asistente.id_carga_en_edicion:
            carga_en_edicion = carga
    if carga_en_edicion is None:
        mostrar_formulario_nueva(asistente, estancia, funcion)
    else:
        mostrar_formulario_edicion(asistente, carga_en_edicion)


def actualizar_formulario():
    """Solo redibuja el formulario (al editar o cancelar una carga): la lista no se mueve.

    El formulario es una zona interna de esta página, dentro del contenido, por lo que
    se refresca aquí y no a través del asistente, que solo conoce las zonas
    comunes de la ventana (cabecera, menú y contenido).
    """
    mostrar_panel_formulario.refresh()


def crear_campos(asistente, funcion, nombre, tipo, potencia, ubicacion):
    """Crea los campos comunes de los dos formularios y los devuelve.

    El campo de potencia solo se crea si la función la necesita; si no, es None.
    """
    catalogo = asistente.servicio.catalogo
    opciones_ubicacion = {}
    for una_ubicacion in asistente.servicio.proyecto.ubicaciones:
        opciones_ubicacion[una_ubicacion.id] = (
            f"{una_ubicacion.nombre} ({formatear_numero(una_ubicacion.distancia_m)} m)"
        )

    campo_nombre = ui.input("Nombre", value=nombre).classes("w-full")
    campo_tipo = ui.select(options=catalogo.tipos(funcion), value=tipo, label="Tipo").classes("w-full")
    campo_potencia = None
    if catalogo.requiere_potencia(funcion):
        campo_potencia = ui.number("Potencia", value=potencia, min=0, suffix="W").classes("w-full")
    campo_ubicacion = ui.select(options=opciones_ubicacion, value=ubicacion, label="Ubicación de montaje")
    campo_ubicacion.classes("w-full")
    return campo_nombre, campo_tipo, campo_potencia, campo_ubicacion


def leer_potencia(campo_potencia):
    """Potencia escrita en el formulario, o None si la función no la pide o el campo está vacío."""
    if campo_potencia is None:
        return None
    return leer_numero(campo_potencia.value)


def potencia_tipica(catalogo, funcion, tipo):
    """Potencia que se propone para un tipo de carga, o None si la función no lleva potencia (motores).

    Es la típica del tipo, salvo que los módulos de la función exijan un mínimo
    mayor por canal (por ejemplo, 50 W para LED en el DIN-1DIMU4): entonces se
    propone ese mínimo, para que la carga propuesta sea válida.
    """
    if not catalogo.requiere_potencia(funcion):
        return None
    return max(POTENCIA_TIPICA_W.get(tipo, 0), catalogo.potencia_minima_canal(funcion, tipo))


def mostrar_formulario_nueva(asistente, estancia, funcion):
    """Formulario para añadir una o varias cargas.

    El tipo y la ubicación recuerdan los de la última carga añadida, para poder
    introducir seguidas varias cargas parecidas. El nombre se propone con la
    siguiente numeración automática y la potencia, con la típica del tipo.
    """
    servicio = asistente.servicio
    catalogo = servicio.catalogo
    ui.label("Nueva carga").classes("text-lg font-bold")

    tipo, ubicacion = asistente.ultimos_valores.get(funcion, (catalogo.tipo_por_defecto(funcion), None))
    if servicio.proyecto.buscar_ubicacion(ubicacion) is None:
        ubicacion = servicio.proyecto.ubicaciones[0].id  # el cuadro principal
    nombre = servicio.nombre_automatico(estancia.id, funcion)
    potencia = potencia_tipica(catalogo, funcion, tipo)

    campo_nombre, campo_tipo, campo_potencia, campo_ubicacion = crear_campos(
        asistente, funcion, nombre, tipo, potencia, ubicacion
    )
    campo_cantidad = ui.number("Cantidad", value=1, min=1, precision=0).classes("w-full")
    aviso_nombres = ui.label("").classes("text-caption text-grey-7")
    boton = ui.button("Añadir carga", icon="add").classes("w-full mt-2")

    if campo_potencia is not None:

        def proponer_potencia():
            """Al cambiar de tipo, propone su potencia típica, salvo que el usuario ya haya escrito otra.

            Si el campo está vacío o tiene la potencia propuesta para alguno de los
            tipos, el usuario no ha escrito una suya, así que se sustituye.
            """
            propuestas = []
            for tipo_carga in catalogo.tipos(funcion):
                propuestas.append(potencia_tipica(catalogo, funcion, tipo_carga))
            potencia_escrita = leer_potencia(campo_potencia)
            if potencia_escrita is None or potencia_escrita in propuestas:
                campo_potencia.value = potencia_tipica(catalogo, funcion, campo_tipo.value)

        campo_tipo.on_value_change(proponer_potencia)

    def actualizar_cantidad():
        """Con más de una carga se usan nombres automáticos, así que el campo de nombre se desactiva."""
        cantidad = leer_numero(campo_cantidad.value) or 1
        if cantidad > 1:
            campo_nombre.disable()
            prefijo = catalogo.prefijo_nombre(funcion)
            aviso_nombres.text = f"Se añadirán {cantidad} cargas iguales con nombres automáticos ({prefijo} N)."
            boton.text = f"Añadir {cantidad} cargas"
        else:
            campo_nombre.enable()
            aviso_nombres.text = ""
            boton.text = "Añadir carga"

    def anadir():
        anadir_cargas(
            asistente,
            estancia.id,
            funcion,
            campo_nombre.value,
            campo_tipo.value,
            leer_potencia(campo_potencia),
            campo_ubicacion.value,
            leer_numero(campo_cantidad.value),
        )

    campo_cantidad.on_value_change(actualizar_cantidad)
    boton.on_click(anadir)
    ultimo_campo = campo_potencia or campo_nombre
    ultimo_campo.on("keydown.enter", anadir)
    if asistente.campo_con_foco == FOCO_NUEVA_CARGA:
        ultimo_campo.props("autofocus")


def mostrar_formulario_edicion(asistente, carga):
    """Formulario con los datos de una carga para modificarla. La función no se puede cambiar."""
    ui.label(f"Editar carga {carga.id}").classes("text-lg font-bold")
    campo_nombre, campo_tipo, campo_potencia, campo_ubicacion = crear_campos(
        asistente, carga.funcion, carga.nombre, carga.tipo, carga.potencia_w, carga.ubicacion
    )

    def guardar():
        guardar_carga(
            asistente,
            carga.id,
            campo_nombre.value,
            campo_tipo.value,
            leer_potencia(campo_potencia),
            campo_ubicacion.value,
        )

    with ui.row().classes("w-full gap-2 mt-2"):
        ui.button("Guardar cambios", icon="save", on_click=guardar)
        ui.button("Cancelar", on_click=lambda: cancelar_edicion(asistente)).props("flat")
    ultimo_campo = campo_potencia or campo_nombre
    ultimo_campo.on("keydown.enter", guardar)


# =============================================================================
# Panel derecho: listado de cargas
# =============================================================================


def mostrar_lista_cargas(asistente, estancia, funcion):
    """Lista de cargas de la estancia, construida con ui.list y ui.item.

    Cada carga ocupa un elemento de la lista: el nombre arriba, sus datos
    debajo en pequeño y los botones de editar y eliminar a la derecha.
    """
    catalogo = asistente.servicio.catalogo
    con_potencia = catalogo.requiere_potencia(funcion)
    cargas = estancia.cargas_de_funcion(funcion)
    elementos_lista.clear()

    ui.label(f"Cargas de «{estancia.nombre}» ({len(cargas)})").classes("text-lg font-bold")
    if not cargas:
        ui.label("Todavía no hay cargas de este tipo en la estancia.").classes("text-italic text-grey-7")
        return

    # Caja con altura máxima: con muchas cargas aparece su propia barra de desplazamiento
    with ui.element("div").classes("w-full overflow-y-auto").style("max-height: 26rem"):
        with ui.list().props("bordered separator dense").classes("w-full rounded-borders"):
            for carga in cargas:
                mostrar_elemento_carga(asistente, carga, con_potencia)

    # Tras redibujar, la caja vuelve arriba: se lleva hasta la carga con la que se estaba trabajando
    if asistente.id_carga_visible is not None:
        desplazar_hasta_carga(asistente.id_carga_visible)
        asistente.id_carga_visible = None

    if con_potencia:
        total = 0
        for carga in cargas:
            total += carga.potencia_w or 0
        ui.label(f"Potencia total: {formatear_numero(total, 0)} W").classes("text-grey-7")


def mostrar_elemento_carga(asistente, carga, con_potencia):
    """Dibuja una carga como elemento de la lista.

    Va en su propia función para que las lambdas de los botones recuerden su
    propia carga. La carga que se está editando se resalta con fondo azul.
    """
    catalogo = asistente.servicio.catalogo
    ubicacion = asistente.servicio.proyecto.buscar_ubicacion(carga.ubicacion)
    detalles = [carga.id, catalogo.tipos(carga.funcion).get(carga.tipo, carga.tipo)]
    if con_potencia:
        detalles.append(f"{formatear_numero(carga.potencia_w, 0)} W")
    detalles.append(ubicacion.nombre if ubicacion else carga.ubicacion)

    elemento = ui.item().props(f"data-carga={carga.id}")  # marca para encontrarla al desplazar la lista
    elementos_lista[carga.id] = elemento  # para poder resaltarla sin redibujar la lista
    if carga.id == asistente.id_carga_en_edicion:
        elemento.classes("bg-blue-1")
    with elemento:
        with ui.item_section():
            ui.item_label(carga.nombre)
            ui.item_label(" · ".join(detalles)).props("caption")
        with ui.item_section().props("side"):
            with ui.row().classes("gap-0 no-wrap"):
                ui.button(icon="edit", on_click=lambda: editar_carga(asistente, carga.id)).props(
                    "flat round dense color=primary"
                ).tooltip("Editar")
                ui.button(icon="delete", on_click=lambda: eliminar_carga(asistente, carga.id)).props(
                    "flat round dense color=negative"
                ).tooltip("Eliminar")


def desplazar_hasta_carga(id_carga):
    """Desplaza la caja de la lista lo justo para que se vea la carga indicada.

    Al redibujar, la caja de la lista se crea de nuevo y empieza desplazada
    arriba del todo. Esta función la lleva de vuelta a la carga con la que se
    estaba trabajando. Se espera un instante (ui.timer) para que el navegador
    haya dibujado ya la lista nueva antes de buscar la carga en ella.
    """
    codigo = f"document.querySelector('[data-carga=\"{id_carga}\"]')?.scrollIntoView({{block: 'center'}})"
    ui.timer(0.1, lambda: ui.run_javascript(codigo), once=True)


# =============================================================================
# Acciones
# =============================================================================


def anadir_cargas(asistente, id_estancia, funcion, nombre, tipo, potencia, ubicacion, cantidad):
    """Añade una carga con el nombre escrito o, si la cantidad es mayor que 1, varias con nombre automático."""
    servicio = asistente.servicio
    try:
        if cantidad == 1:
            nuevas = [servicio.anadir_carga(id_estancia, nombre, funcion, tipo, potencia, ubicacion)]
        else:
            nuevas = servicio.anadir_varias_cargas(id_estancia, cantidad, funcion, tipo, potencia, ubicacion)
    except ErrorValidacion as error:
        mostrar_errores(error)  # el formulario conserva lo escrito para poder corregirlo
        return
    asistente.ultimos_valores[funcion] = (tipo, ubicacion)
    asistente.campo_con_foco = FOCO_NUEVA_CARGA
    asistente.id_carga_visible = nuevas[-1].id  # la última añadida
    asistente.actualizar()


def editar_carga(asistente, id_carga):
    """Pasa los datos de la carga al formulario de la izquierda.

    No cambia el proyecto, así que no se redibuja la lista: solo el formulario
    y el resaltado de la carga. Así la lista se queda donde estaba.
    """
    cambiar_resaltado(asistente.id_carga_en_edicion, id_carga)
    asistente.id_carga_en_edicion = id_carga
    asistente.campo_con_foco = None
    actualizar_formulario()


def cancelar_edicion(asistente):
    cambiar_resaltado(asistente.id_carga_en_edicion, None)
    asistente.id_carga_en_edicion = None
    actualizar_formulario()


def cambiar_resaltado(id_anterior, id_nueva):
    """Quita el fondo azul a la carga que se editaba y se lo pone a la nueva (None = ninguna)."""
    if id_anterior in elementos_lista:
        elementos_lista[id_anterior].classes(remove="bg-blue-grey-2")
    if id_nueva in elementos_lista:
        elementos_lista[id_nueva].classes(add="bg-blue-grey-2")


def guardar_carga(asistente, id_carga, nombre, tipo, potencia, ubicacion):
    try:
        asistente.servicio.modificar_carga(id_carga, nombre, tipo, potencia, ubicacion)
    except ErrorValidacion as error:
        mostrar_errores(error)  # se sigue editando para poder corregirlo
        return
    asistente.id_carga_en_edicion = None
    asistente.id_carga_visible = id_carga
    asistente.actualizar()


def eliminar_carga(asistente, id_carga):
    asistente.id_carga_visible = carga_vecina(asistente, id_carga)  # antes de eliminarla, para saber su sitio
    asistente.servicio.eliminar_carga(id_carga)
    if asistente.id_carga_en_edicion == id_carga:
        asistente.id_carga_en_edicion = None
    asistente.actualizar()


def carga_vecina(asistente, id_carga):
    """Id de la carga que queda en el sitio de la que se elimina: la siguiente o, si era la última, la anterior."""
    carga, estancia = asistente.servicio.proyecto.buscar_carga(id_carga)
    mismas = estancia.cargas_de_funcion(carga.funcion)
    posicion = mismas.index(carga)
    if posicion + 1 < len(mismas):
        return mismas[posicion + 1].id
    if posicion > 0:
        return mismas[posicion - 1].id
    return None
