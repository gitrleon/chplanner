"""Documento de conexionado (incremento 6): cómo se conecta cada carga y la red Cresnet.

El documento tiene tres secciones:

1. Red Cresnet: por cada bridge y subred, los cuadros a los que llega el
   cable, con su distancia, sus módulos y su consumo, y las fuentes.
2. Conexionado por cuadro: los canales de cada módulo con la carga conectada.
3. Índice de cargas por estancia: en qué cuadro, módulo y canal está cada carga.

generar_conexionado lee la configuración del fichero JSON exportado y solo
genera el PDF si es válida. Las demás funciones trabajan con
ese diccionario y devuelven las filas de las tablas, con los números ya
escritos como se leen en español.

La distancia máxima se escribe con el consumo con el que se calculó: si la
fuente alimenta las dos subredes es el de las dos y se indica.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from reportlab.lib.units import mm
from reportlab.platypus import Spacer

from chplanner.formato_numeros import formatear_numero, formatear_potencia
from chplanner.generador_documentos import datos_comunes, estilo_pdf

TITULO = "Documento de conexionado"
TEXTO_LIBRE = "** libre **"

COLUMNAS_SUBRED = ["Cuadro", "Distancia al bridge", "Módulos", "Consumo"]
ANCHOS_SUBRED = [80 * mm, 34 * mm, 32 * mm, 28 * mm]
COLUMNAS_FUENTES = ["Fuente", "Modelo", "Cuadro", "Alimenta a", "Consumo"]
ANCHOS_FUENTES = [18 * mm, 28 * mm, 60 * mm, 34 * mm, 34 * mm]
COLUMNAS_CANALES = ["Canal", "Carga", "Estancia", "Tipo", "Potencia"]
ANCHOS_CANALES = [16 * mm, 66 * mm, 44 * mm, 26 * mm, 22 * mm]
COLUMNAS_INDICE = ["Carga", "Cuadro", "Módulo", "Canal"]
ANCHOS_INDICE = [72 * mm, 66 * mm, 20 * mm, 16 * mm]


def generar_conexionado(ruta_configuracion, ruta_pdf, catalogo):
    """Genera el PDF del conexionado a partir de la configuración exportada y devuelve la ruta del PDF."""
    configuracion = datos_comunes.abrir_configuracion_valida(ruta_configuracion, "el conexionado")
    elementos = estilo_pdf.cabecera(TITULO, datos_comunes.datos_cabecera(configuracion, ruta_configuracion))
    contenido = "Contenido: 1. Red Cresnet · 2. Conexionado por cuadro · 3. Índice de cargas por estancia"
    elementos.append(estilo_pdf.parrafo(contenido, estilo_pdf.TEXTO_GRIS))
    elementos += _seccion_red_cresnet(configuracion, catalogo)
    elementos += _seccion_conexionado_cuadro(configuracion, catalogo)
    elementos += _seccion_indice(configuracion)

    texto_pie = f"CHPlanner · {configuracion['proyecto']} · {TITULO}"
    return estilo_pdf.generar_pdf(ruta_pdf, TITULO, elementos, texto_pie)


def _seccion_red_cresnet(configuracion, catalogo):
    """Por cada bridge, sus subredes con sus límites y los cuadros a los que llega el cable; después, las fuentes."""
    longitud_agregada_maxima = catalogo.parametros_cresnet()["longitud_maxima_subred_m"]
    explicacion = (
        "Cada bridge conecta sus subredes Cresnet con el procesador por medio de Ethernet. "
        "Cada subred está alimentada por la fuente indicada en su título y en la tabla de fuentes."
    )
    elementos = [
        estilo_pdf.parrafo("1. Red Cresnet", estilo_pdf.TITULO_SECCION),
        estilo_pdf.parrafo(explicacion),
    ]
    for bridge in configuracion["bridges"]:
        titulo_bridge = f"{bridge['id']} · {bridge['modelo']} · en {bridge['nombre_ubicacion']}"
        elementos.append(estilo_pdf.parrafo(titulo_bridge, estilo_pdf.TITULO_SUBSECCION))
        for subred in bridge["subredes"]:
            titulo = (
                f"Subred {subred['numero']} · fuente {subred['fuente']} · "
                f"consumo {formatear_numero(subred['consumo_w'])} W"
            )
            detalle = limites_subred(subred, configuracion["calibre_cable"], longitud_agregada_maxima)
            tabla = estilo_pdf.tabla(COLUMNAS_SUBRED, filas_subred(subred), ANCHOS_SUBRED, centradas=(1, 3))
            elementos += estilo_pdf.apartado(titulo, tabla, detalle)

    elementos.append(estilo_pdf.parrafo("Fuentes de alimentación", estilo_pdf.TITULO_SUBSECCION))
    elementos.append(estilo_pdf.tabla(COLUMNAS_FUENTES, filas_fuentes(configuracion), ANCHOS_FUENTES))
    elementos.append(Spacer(1, 4 * mm))
    return elementos


def _seccion_conexionado_cuadro(configuracion, catalogo):
    """Por cada cuadro, sus módulos con la carga conectada a cada canal."""
    elementos = [estilo_pdf.parrafo("2. Conexionado por cuadro", estilo_pdf.TITULO_SECCION)]
    for ubicacion, modulos in modulos_por_cuadro(configuracion):
        elementos.append(estilo_pdf.parrafo(datos_comunes.titulo_cuadro(ubicacion), estilo_pdf.TITULO_SUBSECCION))
        for modulo in modulos:
            titulo = (
                f"{modulo['id']} · {modulo['modelo']} · "
                f"{len(modulo['canales'])} de {modulo['numero_canales']} canales · "
                f"Cresnet: {modulo['bridge']}, subred {modulo['subred']}"
            )
            filas = filas_canales(modulo, catalogo)
            tabla = estilo_pdf.tabla(COLUMNAS_CANALES, filas, ANCHOS_CANALES, centradas=(0, 4))
            elementos += estilo_pdf.apartado(titulo, tabla)
    return elementos


def _seccion_indice(configuracion):
    """Por cada estancia, sus cargas con el cuadro, el módulo y el canal donde están conectadas."""
    elementos = [estilo_pdf.parrafo("3. Índice de cargas por estancia", estilo_pdf.TITULO_SECCION)]
    for estancia, filas in indice_por_estancia(configuracion):
        tabla = estilo_pdf.tabla(COLUMNAS_INDICE, filas, ANCHOS_INDICE, centradas=(2, 3))
        elementos += estilo_pdf.apartado(estancia, tabla)
    return elementos


def limites_subred(subred, calibre_cable, longitud_agregada_maxima):
    """Dos líneas con los límites de la subred, para comprobar en la obra el cable que se tiende de verdad.

    Las distancias del proyecto son estimaciones: el cable real hasta el cuadro
    más lejano no debe pasar de la distancia máxima permitida y la suma de
    todos los tramos, de la longitud agregada máxima. Como en la pantalla de
    resultados, el porcentaje no se escribe cuando el valor es 0.
    """
    distancia = subred["distancia_maxima_m"]
    maxima = subred["longitud_maxima_m"]
    consumo = formatear_numero(subred["consumo_calculo_longitud_w"])
    if subred["consumo_calculo_longitud_w"] != subred["consumo_w"]:
        consumo += f" W de las dos subredes, que comparten la fuente {subred['fuente']},"
    else:
        consumo += " W"
    linea_distancia = (
        f"Dispositivo más alejado: a {formatear_numero(distancia)} m del bridge. "
        f"Distancia máxima permitida de {formatear_numero(maxima)} m con {consumo} y cable {calibre_cable}"
    )
    if distancia > 0:
        linea_distancia += f" ({formatear_numero(100 * distancia / maxima, 0)} %)"

    agregada = subred["longitud_agregada_m"]
    linea_agregada = (
        f"Longitud agregada (suma de los tramos): {formatear_numero(agregada)} m "
        f"de {formatear_numero(longitud_agregada_maxima, 0)} m permitidos"
    )
    if agregada > 0:
        linea_agregada += f" ({formatear_numero(100 * agregada / longitud_agregada_maxima, 0)} %)"
    return [linea_distancia, linea_agregada]


def filas_subred(subred):
    """Una fila por cuadro al que llega el cable de la subred: nombre, distancia al bridge, módulos y consumo."""
    filas = []
    for cuadro in subred["cuadros"]:
        filas.append(
            (
                cuadro["nombre_ubicacion"],
                f"{formatear_numero(cuadro['distancia_m'])} m",
                ", ".join(cuadro["modulos"]),
                f"{formatear_numero(cuadro['consumo_w'])} W",
            )
        )
    return filas


def filas_fuentes(configuracion):
    """Una fila por fuente: identificador, modelo, cuadro, bridge y subredes que alimenta, y consumo."""
    nombres = _nombres_ubicaciones(configuracion)
    filas = []
    for fuente in configuracion["fuentes"]:
        subredes = ", ".join(str(numero) for numero in fuente["subredes"])
        filas.append(
            (
                fuente["id"],
                fuente["modelo"],
                nombres[fuente["ubicacion"]],
                f"{fuente['bridge']}, subred {subredes}",
                f"{formatear_numero(fuente['consumo_w'])} W de {formatear_numero(fuente['potencia_w'])} W",
            )
        )
    return filas


def modulos_por_cuadro(configuracion):
    """Los módulos de cada cuadro, en el orden de las ubicaciones del proyecto: [(ubicación, [módulos])]."""
    modulos_cuadro = {}
    for ubicacion in configuracion["ubicaciones"]:
        modulos_cuadro[ubicacion["id"]] = []
    for modulo in configuracion["modulos"]:
        modulos_cuadro[modulo["ubicacion"]].append(modulo)

    resultado = []
    for ubicacion in configuracion["ubicaciones"]:
        if modulos_cuadro[ubicacion["id"]]:
            resultado.append((ubicacion, modulos_cuadro[ubicacion["id"]]))
    return resultado


def filas_canales(modulo, catalogo):
    """Una fila por canal del módulo: número, carga, estancia, tipo y potencia; los canales sin carga, libres."""
    tipos = catalogo.tipos(modulo["funcion"])
    cargas_por_canal = {}
    for canal in modulo["canales"]:
        cargas_por_canal[canal["canal"]] = canal

    filas = []
    for numero in range(1, modulo["numero_canales"] + 1):
        carga = cargas_por_canal.get(numero)
        if carga is None:
            filas.append((numero, TEXTO_LIBRE, "", "", ""))
        else:
            filas.append(
                (
                    numero,
                    f"{carga['id_carga']} · {carga['nombre_carga']}",
                    carga["estancia"],
                    tipos[carga["tipo"]],
                    formatear_potencia(carga["potencia_w"]),
                )
            )
    return filas


def indice_por_estancia(configuracion):
    """Las cargas agrupadas por estancia, con el cuadro, el módulo y el canal donde están conectadas.

    Solo dice dónde está cada carga: el tipo y la potencia ya están en el
    conexionado por cuadro.

    Las cargas se ordenan por su identificador (el orden en que se crearon) y
    las estancias salen en el orden de su primera carga: [(estancia, filas)].
    """
    conexiones = {}
    for modulo in configuracion["modulos"]:
        for canal in modulo["canales"]:
            conexiones[canal["id_carga"]] = (canal, modulo)

    cargas_por_estancia = {}
    for id_carga in sorted(conexiones):
        canal, modulo = conexiones[id_carga]
        if canal["estancia"] not in cargas_por_estancia:
            cargas_por_estancia[canal["estancia"]] = []
        fila = (f"{id_carga} · {canal['nombre_carga']}", modulo["nombre_ubicacion"], modulo["id"], canal["canal"])
        cargas_por_estancia[canal["estancia"]].append(fila)
    return list(cargas_por_estancia.items())


def _nombres_ubicaciones(configuracion):
    """Nombre de cada ubicación por su identificador: {"U00": "Cuadro principal", ...}."""
    nombres = {}
    for ubicacion in configuracion["ubicaciones"]:
        nombres[ubicacion["id"]] = ubicacion["nombre"]
    return nombres
