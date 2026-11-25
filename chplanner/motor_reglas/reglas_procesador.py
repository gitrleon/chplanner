"""Etapa 3 del motor: selección del procesador.

Reglas a nivel de sistema:

- RS-01 Límites del procesador: estancias, cargas de iluminación, persianas y
  cortinas y bridges cableados.
- RS-02 Selección: el procesador de menor capacidad que cumpla todos los límites.
- RS-03 Fuera de alcance: si ninguno los cumple, la instalación necesitaría
  procesadores secundarios y no se genera una solución.

El catálogo devuelve los procesadores ordenados de menor a mayor capacidad,
de modo que basta con elegir el primero que cumpla todos los límites.

Las categorías y sus nombres salen del catálogo. El motor solo cuenta por sí
mismo las estancias y los bridges, cada carga se suma en la categoría que
indica su función ("computo_en_procesador").

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from chplanner.dominio.configuracion import NIVEL_ERROR, Incidencia


def contar_recursos_requeridos(proyecto, numero_bridges, catalogo):
    """Cuenta lo que la instalación necesita del procesador (RS-01): {"estancias": 5, "cargas_iluminacion": 40, ...}."""
    recursos_requeridos = {}
    for categoria in catalogo.categorias_procesador():
        recursos_requeridos[categoria] = 0
    recursos_requeridos["estancias"] = len(proyecto.estancias)
    for carga in proyecto.todas_las_cargas():
        recursos_requeridos[catalogo.computo_en_procesador(carga.funcion)] += 1
    recursos_requeridos["bridges"] = numero_bridges
    return recursos_requeridos


def cumple_limites(recursos_requeridos, procesador):
    """True si los recursos requeridos no superan ningún límite del procesador."""
    for categoria, valor in recursos_requeridos.items():
        if valor > procesador["limites"][categoria]:
            return False
    return True


def seleccionar_procesador(proyecto, numero_bridges, catalogo):
    """Elige el procesador más pequeño que cumple todos los límites (RF-12, RS-02).

    Devuelve (modelo, uso, límites del modelo, incidencias). Si ninguno basta
    (RS-03), el modelo es None, los límites son los del mayor procesador y la
    incidencia explica qué categorías se superan.
    """
    uso = contar_recursos_requeridos(proyecto, numero_bridges, catalogo)
    procesadores = catalogo.procesadores()
    for procesador in procesadores:
        if cumple_limites(uso, procesador):
            return procesador["modelo"], uso, procesador["limites"], []

    # RS-03: ni el de mayor capacidad es suficiente
    mayor = procesadores[-1]
    excedidos = []
    for categoria, valor in uso.items():
        limite = mayor["limites"][categoria]
        if valor > limite:
            excedidos.append(f"{catalogo.nombre_categoria(categoria).lower()}: {valor} (máximo {limite})")
    incidencia = Incidencia(
        NIVEL_ERROR,
        "RS-03",
        f"La instalación supera los valores recomendados para un único procesador {mayor['modelo']} "
        f"({'; '.join(excedidos)}). Necesitaría una arquitectura con procesadores secundarios, "
        "que queda fuera del alcance de la aplicación.",
    )
    return None, uso, mayor["limites"], [incidencia]
