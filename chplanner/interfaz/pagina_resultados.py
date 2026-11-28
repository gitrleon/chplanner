"""Paso 4 · Resultados (CU-06 Calcular configuración, RF-06 a RF-12).

El usuario pulsa «Calcular configuración» y la pantalla muestra, de arriba abajo:

1. si la configuración es válida, con sus errores y avisos y la regla que los produce;
2. los equipos necesarios y sus unidades, junto al procesador elegido y los
   recursos que requiere la instalación frente a sus límites.
3. los módulos de control, con la carga conectada a cada canal (RF-07, RF-08);
4. la red Cresnet: bridges, subredes, cuadros conectados y fuentes (RF-09 a RF-11).

Cualquier cambio en el proyecto borra el resultado (ServicioProyecto), así
que lo que se ve siempre corresponde a los datos actuales.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from nicegui import ui

from chplanner.dominio.configuracion import NIVEL_ERROR
from chplanner.interfaz.componentes import avisar, formatear_numero, mostrar_errores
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

    # Mostrar los resultados de la configuracion
    mostrar_estado(configuracion)
    # Resumen inicial
    with ui.row().classes("w-full gap-4 items-stretch no-wrap"):
        with ui.card().classes("flex-1"):
            mostrar_equipos(asistente, configuracion)
        with ui.card().classes("flex-1"):
            mostrar_procesador(asistente, configuracion)
            sin_asignar = len(asistente.servicio.proyecto.todas_las_cargas()) - configuracion.numero_cargas_asignadas()
            if sin_asignar > 0:
                ui.label(f"Incluye {sin_asignar} carga(s) que no se han podido asignar a ningún módulo: ").classes(
                    "text-warning text-caption"
                )

    # Listado de equipos y sus cargas + datos red Cresnet
    with ui.card().classes("w-full"):
        mostrar_modulos(asistente, configuracion)
    with ui.card().classes("w-full"):
        mostrar_red_cresnet(configuracion)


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
        filas.append({"modelo": modelo, "descripcion": catalogo.descripcion_equipo(modelo), "unidades": unidades})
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


def mostrar_modulos(asistente, configuracion):
    """Un desplegable por módulo con la carga de cada canal; los canales libres también se muestran."""
    ui.label(f"Módulos y asignación de cargas ({len(configuracion.modulos)})").classes("text-lg font-bold")
    columnas = [
        {"name": "canal", "label": "Canal", "field": "canal", "align": "center"},
        {"name": "carga", "label": "Carga", "field": "carga", "align": "left"},
        {"name": "estancia", "label": "Estancia", "field": "estancia", "align": "left"},
        {"name": "tipo", "label": "Tipo", "field": "tipo", "align": "left"},
        {"name": "potencia", "label": "Potencia", "field": "potencia", "align": "right"},
    ]
    for modulo in configuracion.modulos:
        with ui.expansion(titulo_modulo(asistente, modulo), icon="view_module").classes("w-full"):
            filas = filas_canales(asistente, modulo)
            ui.table(columns=columnas, rows=filas, row_key="canal").props("flat dense").classes("w-full")


def titulo_modulo(asistente, modulo):
    """Ejemplo: "M01 · DIN-8SW8-I · Cuadro principal de domótica · 6/8 canales · 120 W · B01, subred 1"."""
    ubicacion = asistente.servicio.proyecto.buscar_ubicacion(modulo.ubicacion)
    canales = f"{len(modulo.canales)}/{modulo.numero_canales} canales"
    potencia = f"{formatear_numero(modulo.potencia_total_w(), 0)} W"
    red = f"{modulo.bridge}, subred {modulo.subred}"
    return f"{modulo.id} · {modulo.modelo} · {ubicacion.nombre} · {canales} · {potencia} · {red}"


def filas_canales(asistente, modulo):
    tipos = asistente.servicio.catalogo.tipos(modulo.funcion)
    filas = []
    for canal in modulo.canales:
        filas.append(
            {
                "canal": canal.canal,
                "carga": f"{canal.id_carga} · {canal.nombre_carga}",
                "estancia": canal.estancia,
                "tipo": tipos[canal.tipo],
                "potencia": f"{formatear_numero(canal.potencia_w, 0)} W",
            }
        )
    for numero in range(len(modulo.canales) + 1, modulo.numero_canales + 1):
        filas.append({"canal": numero, "carga": "libre", "estancia": "", "tipo": "", "potencia": ""})
    return filas


def mostrar_red_cresnet(configuracion):
    """Bridges y sus subredes, con los cuadros que recorre cada una, y fuentes de alimentación."""
    ui.label("Red Cresnet").classes("text-lg font-bold")
    for bridge in configuracion.bridges:
        with ui.card().classes("w-full").props("flat bordered"):
            ui.label(f"{bridge.id} · {bridge.modelo} · en {bridge.nombre_ubicacion}").classes("font-bold")
            for subred in bridge.subredes:
                mostrar_subred(subred)

    ui.label("Fuentes de alimentación").classes("font-bold")
    for fuente in configuracion.fuentes:
        subredes = " y ".join(str(numero) for numero in fuente.subredes)
        consumo = f"{formatear_numero(fuente.consumo_w)} W de {formatear_numero(fuente.potencia_w, 0)} W"
        ui.label(f"{fuente.id} · {fuente.modelo}: alimenta la subred {subredes} de {fuente.bridge} · {consumo}")


def mostrar_subred(subred):
    distancia = formatear_numero(subred.distancia_maxima_m())
    maxima = formatear_numero(subred.longitud_maxima_m)
    porcentaje = formatear_numero(subred.porcentaje_usado(), 0)
    ui.label(
        f"Subred {subred.numero}: {len(subred.modulos())} dispositivos · {formatear_numero(subred.consumo_w())} W · "
        f"fuente {subred.fuente} · cuadro más lejano a {distancia} m de {maxima} m máximos ({porcentaje} %) · "
        f"longitud agregada {formatear_numero(subred.longitud_agregada_m())} m"
    ).classes("text-grey-8")
    columnas = [
        {"name": "cuadro", "label": "Cuadro", "field": "cuadro", "align": "left"},
        {"name": "distancia", "label": "Distancia al bridge", "field": "distancia", "align": "right"},
        {"name": "modulos", "label": "Módulos", "field": "modulos", "align": "left"},
        {"name": "consumo", "label": "Consumo", "field": "consumo", "align": "right"},
    ]
    filas = []
    for cuadro in subred.cuadros:
        filas.append(
            {
                "cuadro": cuadro.nombre_ubicacion,
                "distancia": f"{formatear_numero(cuadro.distancia_m)} m",
                "modulos": ", ".join(cuadro.modulos),
                "consumo": f"{formatear_numero(cuadro.consumo_w)} W",
            }
        )
    ui.table(columns=columnas, rows=filas, row_key="cuadro").props("flat dense").classes("w-full")
