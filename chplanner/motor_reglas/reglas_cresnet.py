"""Etapa 2 del motor: distribución de los módulos por la red Cresnet.

Reglas a nivel de red Cresnet:

- RC-01 Dispositivos por subred: como máximo 20 en cada subred del bridge.
- RC-02 Número de subredes: cada bridge tiene dos subredes. Si hacen falta
  más, se añaden bridges.
- RC-03 Alimentación: una fuente por subred o una sola para las dos subredes
  del bridge con un margen de seguridad del 10 % (cada fuente de 60 W
  alimenta como máximo 54 W).
- RC-04 Longitud agregada: la suma de los cables de una subred no supera 457 m.
- RC-05 Longitud de la subred: L (pies) < 40.000 / (R x PF), donde R depende
  del calibre del cable y PF es el consumo de todos los dispositivos de la
  subred; L es la distancia al cuadro más lejano.
- RC-06 Ubicaciones de montaje: las distancias de los cuadros secundarios al
  cuadro principal se usan para las comprobaciones de longitud.
- RC-07 Bridge en ubicación remota: si un módulo de un cuadro secundario no
  cabe en ninguna subred del cuadro principal, se pone un bridge en su cuadro.

Las constantes (40.000, 457 m, 10 %...) están en el catálogo, no en el código.

Se añaden los dos cálculos en los que se basan las demás reglas: 
la longitud máxima de una subred y la potencia útil de una fuente.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import math


def longitud_maxima_m(consumo_w, resistencia_ohm, parametros):
    """Longitud máxima de una subred en metros, con la fórmula de Crestron (regla RC-05).

    L (pies) = constante / (R x PF), y después se pasa a metros. Ejemplo: 
    12 dispositivos de 2,4 W (PF = 28,8 W) con cable de 18 AWG (R = 6)
    dan 40.000 / (6 x 28,8) = 231,48 pies = 70,56 m.

    Sin consumo no hay caída de tensión, así que no hay límite (infinito).
    """
    if consumo_w <= 0:
        return math.inf
    pies = parametros["constante_longitud"] / (resistencia_ohm * consumo_w)
    return pies * parametros["metros_por_pie"]


def potencia_util_w(fuente):
    """Potencia que se usa de una fuente: la nominal menos el margen de seguridad (regla RC-03).

    Con la DIN-PWS60: 60 W - 10 % = 54 W.
    """
    return round(fuente["potencia_w"] * (1 - fuente.get("margen_seguridad", 0)), 2)