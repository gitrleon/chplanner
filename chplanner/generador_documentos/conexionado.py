"""Documento de conexionado (incremento 6): cómo se conecta cada carga y la red Cresnet.

El documento tiene tres secciones:

1. Red Cresnet: por cada bridge y subred, los cuadros a los que llega el
   cable, con su distancia, sus módulos y su consumo, y las fuentes.
2. Conexionado por cuadro: los canales de cada módulo con la carga conectada.
3. Índice de cargas por estancia: en qué cuadro, módulo y canal está cada carga.

Las funciones trabajan con el diccionario de la configuración y
devuelven las filas de las tablas del PDF, con los números ya escritos como
se leen en español.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from chplanner.formato_numeros import formatear_numero

TEXTO_LIBRE = "— libre —"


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
                    f"{formatear_numero(carga['potencia_w'])} W",
                )
            )
    return filas


def indice_por_estancia(configuracion, catalogo):
    """Las cargas agrupadas por estancia, con el cuadro, el módulo y el canal donde están conectadas.

    Las cargas se ordenan por su identificador (el orden en que se crearon), y
    las estancias salen en el orden de su primera carga: [(estancia, filas)].
    """
    conexiones = {}
    for modulo in configuracion["modulos"]:
        for canal in modulo["canales"]:
            conexiones[canal["id_carga"]] = (canal, modulo)

    cargas_por_estancia = {}
    for id_carga in sorted(conexiones):
        canal, modulo = conexiones[id_carga]
        tipos = catalogo.tipos(modulo["funcion"])
        if canal["estancia"] not in cargas_por_estancia:
            cargas_por_estancia[canal["estancia"]] = []
        cargas_por_estancia[canal["estancia"]].append(
            (
                f"{id_carga} · {canal['nombre_carga']}",
                tipos[canal["tipo"]],
                f"{formatear_numero(canal['potencia_w'])} W",
                modulo["nombre_ubicacion"],
                modulo["id"],
                canal["canal"],
            )
        )
    return list(cargas_por_estancia.items())


def _nombres_ubicaciones(configuracion):
    """Nombre de cada ubicación por su identificador: {"U00": "Cuadro principal", ...}."""
    nombres = {}
    for ubicacion in configuracion["ubicaciones"]:
        nombres[ubicacion["id"]] = ubicacion["nombre"]
    return nombres
