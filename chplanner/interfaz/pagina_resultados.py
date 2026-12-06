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
from chplanner.formato_numeros import formatear_numero, formatear_potencia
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

    # Mostrar los resultados de la configuracion
    mostrar_estado(configuracion)
    # Resumen inicial
    with ui.row().classes("w-full gap-4 items-stretch no-wrap"):
        with ui.card().classes("flex-1"):
            mostrar_equipos(asistente, configuracion)
        with ui.card().classes("flex-1"):
            mostrar_procesador(asistente, configuracion)

    # Listado de equipos y sus cargas + datos red Cresnet
    with ui.card().classes("w-full"):
        mostrar_modulos(asistente, configuracion)
    with ui.card().classes("w-full"):
        mostrar_red_cresnet(asistente, configuracion)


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

    sin_asignar = len(asistente.servicio.proyecto.todas_las_cargas()) - configuracion.numero_cargas_asignadas()
    if sin_asignar > 0:
        ui.label(
            f"Incluye {sin_asignar} carga(s) que no se han podido asignar a ningún módulo: "
            "también tendrán que controlarse cuando se corrijan."
        ).classes("text-warning text-caption")

    for categoria, requerido in configuracion.recursos_requeridos.items():
        limite = configuracion.limites_procesador[categoria]
        with ui.row().classes("w-full items-center gap-2 no-wrap"):
            ui.label(catalogo.nombre_categoria(categoria)).classes("w-48 shrink-0")
            color = "negative" if requerido > limite else "primary"
            ui.linear_progress(value=min(requerido / limite, 1), show_value=False, color=color)
            ui.label(f"{requerido} / {limite}").classes("w-20 shrink-0 text-right")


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
    titulo = f"{modulo.id} · {modulo.modelo} · {ubicacion.nombre} · {canales}"
    # Los módulos de motores no muestran potencia: los motores no la llevan
    if asistente.servicio.catalogo.requiere_potencia(modulo.funcion):
        titulo += f" · {formatear_potencia(modulo.potencia_total_w())}"
    return f"{titulo} · {modulo.bridge}, subred {modulo.subred}"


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
                "potencia": formatear_potencia(canal.potencia_w),
            }
        )
    for numero in range(len(modulo.canales) + 1, modulo.numero_canales + 1):
        filas.append({"canal": numero, "carga": "libre", "estancia": "", "tipo": "", "potencia": ""})
    return filas


def mostrar_red_cresnet(asistente, configuracion):
    """Bridges y sus subredes, con los cuadros que recorre cada una, y fuentes de alimentación."""
    longitud_agregada_maxima = asistente.servicio.catalogo.parametros_cresnet()["longitud_maxima_subred_m"]
    ui.label("Red Cresnet").classes("text-lg font-bold")
    for bridge in configuracion.bridges:
        with ui.card().classes("w-full").props("flat bordered"):
            ui.label(f"{bridge.id} · {bridge.modelo} · en {bridge.nombre_ubicacion}").classes("font-bold")
            for subred in bridge.subredes:
                mostrar_subred(subred, longitud_agregada_maxima, configuracion.calibre_cable)

    ui.label("Fuentes de alimentación").classes("font-bold")
    for fuente in configuracion.fuentes:
        subredes = " y ".join(str(numero) for numero in fuente.subredes)
        consumo = f"{formatear_numero(fuente.consumo_w)} W de {formatear_numero(fuente.potencia_w, 0)} W"
        ui.label(f"{fuente.id} · {fuente.modelo}: alimenta la subred {subredes} de {fuente.bridge} · {consumo}")


def mostrar_subred(subred, longitud_agregada_maxima, calibre_cable):
    """Resumen de la subred: dispositivos, dispositivo más alejado y su máximo, y longitud agregada (RC-01 a RC-05)."""
    numero_dispositivos = len(subred.modulos())
    dispositivos = "1 dispositivo" if numero_dispositivos == 1 else f"{numero_dispositivos} dispositivos"
    consumo = formatear_numero(subred.consumo_w())

    distancia = subred.distancia_maxima_m()
    porcentaje_distancia = ""
    if distancia > 0:
        porcentaje_distancia = f" ({formatear_numero(subred.porcentaje_usado(), 0)} %)"

    agregada = subred.longitud_agregada_m()
    porcentaje_agregada = ""
    if agregada > 0:
        porcentaje_agregada = f" ({formatear_numero(100 * agregada / longitud_agregada_maxima, 0)} %)"

    linea_subred = f"Subred {subred.numero} · {dispositivos} · {consumo} W · fuente {subred.fuente}"
    linea_distancia = f"Dispositivo más alejado: a {formatear_numero(distancia)} m del bridge{porcentaje_distancia}"
    # La distancia máxima se calculó con el consumo de las dos subredes si comparten fuente
    consumo_calculo = f"{formatear_numero(subred.consumo_calculo_longitud_w)} W"
    if subred.consumo_calculo_longitud_w != subred.consumo_w():
        consumo_calculo += f" (las dos subredes, que comparten la fuente {subred.fuente})"
    linea_maxima = (
        f"Distancia máxima permitida: {formatear_numero(subred.longitud_maxima_m)} m "
        f"con un consumo de {consumo_calculo} y cable {calibre_cable}"
    )
    linea_agregada = (
        f"Longitud agregada (suma de los tramos): {formatear_numero(agregada)} m "
        f"de {formatear_numero(longitud_agregada_maxima, 0)} m permitidos{porcentaje_agregada}"
    )

    with ui.column().classes("gap-0 mt-2"):
        ui.label(linea_subred).classes("font-medium text-grey-9")
        with ui.column().classes("gap-0 pl-4 text-sm text-grey-7"):
            ui.label(linea_distancia)
            ui.label(linea_maxima)
            ui.label(linea_agregada)
