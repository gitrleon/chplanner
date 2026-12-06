"""Etapa 1 del motor: selección de módulos y asignación de cargas a canales.

Reglas a nivel de dispositivo:

- RD-01 Compatibilidad: cada carga solo puede ir a un módulo de su función y
  que admita su tipo de carga.
- RD-02 Ubicación del módulo: las cargas de un mismo módulo están en la misma
  ubicación de montaje.
- RD-03 Asignación a canales: una carga por canal y ningún canal repetido.
- RD-04 Potencia máxima por canal.
- RD-05 Potencia mínima por canal.
- RD-06 Potencia máxima por módulo.

Los límites no están escritos en el código, sino en el catálogo
("limites_canal" y "potencia_maxima_modulo_w"). La misma función sirve para
el DIN-8SW8-I (solo máximo por canal), para el DIN-1DIMU4 (mínimo y máximo por
canal y máximo por módulo) y para el DIN-2MC2 (sin límites de potencia).

Algoritmo voraz de primer ajuste decreciente (first-fit decreasing): las
cargas se agrupan por ubicación y función (RD-02) y, dentro de cada grupo, se
ordenan de mayor a menor potencia. Cada carga se coloca en el primer módulo del
grupo que tenga un canal libre y potencia disponible. Si no cabe en ninguno, se
añade un módulo nuevo. Colocar primero las cargas grandes, que son las difíciles
de encajar, deja los huecos para las pequeñas y reduce el número de módulos
cuando la potencia por módulo limita (DIN-1DIMU4).

La ordenación es estable: las cargas con la misma potencia (y los motores, que
no llevan potencia) mantienen el orden en que se introdujeron, así que en la
mayoría de los casos las cargas de una misma estancia siguen en canales
consecutivos.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from chplanner.dominio.configuracion import NIVEL_ERROR, CanalAsignado, Incidencia, ModuloAsignado


def problema_de_canal(carga, modelo):
    """Comprueba si una carga cabe en un canal del modelo.

    Devuelve la regla y el motivo si no cabe, o None si cabe.
    """
    limites = modelo.get("limites_canal")
    if limites is None:
        return None  # el modelo no tiene límites por canal (el DIN-2MC2)
    if carga.tipo not in limites:
        return "RD-01", f"el {modelo['modelo']} no admite cargas de tipo «{carga.tipo}»"
    limite = limites[carga.tipo]
    potencia = carga.potencia_w or 0
    maxima = limite.get("potencia_maxima_w")
    minima = limite.get("potencia_minima_w")
    nombre = modelo["modelo"]
    if maxima is not None and potencia > maxima:
        return "RD-04", f"su potencia ({potencia} W) supera los {maxima} W que admite cada canal del {nombre}"
    if minima is not None and potencia < minima:
        return "RD-05", f"su potencia ({potencia} W) no llega a los {minima} W mínimos por canal del {nombre}"
    return None


def cabe_en_modulo(modulo, carga, modelo):
    """True si el módulo tiene un canal libre y no supera su potencia máxima con la carga (RD-06)."""
    if modulo.canales_libres() == 0:
        return False
    maxima = modelo.get("potencia_maxima_modulo_w")
    if maxima is None:
        return True
    return modulo.potencia_total_w() + (carga.potencia_w or 0) <= maxima


def asignar_cargas(proyecto, catalogo):
    """Selecciona los módulos y asigna cada carga a un canal (RF-07 y RF-08).

    Devuelve la lista de módulos y la lista de incidencias. Una carga que no
    se puede asignar produce un error y se deja fuera, pero el resto del
    cálculo continúa para poder informar de todos los problemas a la vez.
    """
    modulos = []
    incidencias = []
    pares = proyecto.cargas_con_estancia()

    for ubicacion in proyecto.ubicaciones:
        for funcion in catalogo.funciones():
            grupo = []
            for carga, estancia in pares:
                if carga.ubicacion == ubicacion.id and carga.funcion == funcion:
                    grupo.append((carga, estancia))
            if grupo:
                grupo = sorted(grupo, key=_potencia_para_ordenar, reverse=True)
                _asignar_grupo(grupo, ubicacion, funcion, catalogo, modulos, incidencias)

    return modulos, incidencias


def _potencia_para_ordenar(par):
    """Potencia de la carga de un par (carga, estancia) para ordenar el grupo. Los motores cuentan 0."""
    carga, _ = par
    return carga.potencia_w or 0


def _asignar_grupo(grupo, ubicacion, funcion, catalogo, modulos, incidencias):
    """Asigna a módulos las cargas de una misma ubicación y función, ya ordenadas (primer ajuste).

    Añade los módulos nuevos a la lista modulos y los errores a incidencias.
    """
    modelos = catalogo.modulos_para(funcion)
    if not modelos:
        incidencias.append(
            Incidencia(
                NIVEL_ERROR,
                "RD-01",
                f"El catálogo no tiene ningún módulo para «{catalogo.nombre_funcion(funcion)}»: "
                f"no se pueden asignar {len(grupo)} carga(s).",
            )
        )
        return
    modelo = modelos[0]  # el catálogo tiene un único modelo de módulo para cada función

    modulos_del_grupo = []
    for carga, estancia in grupo:
        problema = problema_de_canal(carga, modelo)
        if problema is not None:
            regla, motivo = problema
            incidencias.append(
                Incidencia(
                    NIVEL_ERROR,
                    regla,
                    f"La carga «{carga.nombre}» ({estancia.nombre}) no se puede asignar: {motivo}. "
                    "Divide el circuito o revisa su potencia.",
                )
            )
            continue

        destino = None
        for modulo in modulos_del_grupo:
            if cabe_en_modulo(modulo, carga, modelo):
                destino = modulo
                break
        if destino is None:
            destino = ModuloAsignado(
                id=f"M{len(modulos) + 1:02d}",
                modelo=modelo["modelo"],
                funcion=funcion,
                ubicacion=ubicacion.id,
                nombre_ubicacion=ubicacion.nombre,
                numero_canales=modelo["canales"],
                consumo_cresnet_w=modelo["consumo_cresnet_w"],
            )
            modulos.append(destino)
            modulos_del_grupo.append(destino)

        destino.canales.append(
            CanalAsignado(
                canal=len(destino.canales) + 1,
                id_carga=carga.id,
                nombre_carga=carga.nombre,
                estancia=estancia.nombre,
                tipo=carga.tipo,
                potencia_w=carga.potencia_w,
            )
        )
