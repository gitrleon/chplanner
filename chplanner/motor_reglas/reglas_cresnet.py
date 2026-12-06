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
- RC-07 Bridge en ubicación remota: si los módulos de un cuadro secundario no
  caben juntos en ninguna subred desde el cuadro principal, se pone un bridge
  en su cuadro.

Las constantes (40.000, 457 m, 10 %...) están en el catálogo, no en el código.

Algoritmo de distribución (voraz de primer ajuste como el de los módulos):

1. Módulos del cuadro principal. Cada uno se coloca en la primera subred de
   los bridges del cuadro principal donde se sigan cumpliendo RC-01, RC-03,
   RC-04 y RC-05. Si no cabe, se abre la subred 2 del bridge o si ya está
   ocupada se añade un bridge.
2. Módulos de un cuadro secundario. Se colocan por cuadro completo, todos sus
   módulos juntos, para que un cuadro no quede repartido entre subredes con
   varios cables hasta él. Se prueba, por este orden:
   a) la primera subred de un bridge del cuadro principal donde quepan todos
      (el cable llega desde el cuadro principal, así que cuenta la distancia
      del cuadro).
   b) un bridge nuevo en el cuadro principal, si caben todos en él.
   c) si no, un bridge en ese cuadro (RC-07), donde la distancia es 0. Sus
      módulos se colocan uno a uno como en el paso 1.
3. Fuentes (RC-03). Una sola fuente alimenta las dos subredes de un bridge si
   su consumo total cabe en ella y con ese consumo total la longitud máxima
   sigue cubriendo el cuadro más lejano de las dos subredes. Si no, se pone
   una fuente en cada subred que ya cumple sus límites gracias al reparto.
4. Avisos: si el cuadro más lejano de una
   subred está a más del 80 % de su longitud máxima, se avisa para que se
   compruebe la distancia real del cable.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import math

from chplanner.dominio.configuracion import (
    NIVEL_AVISO,
    NIVEL_ERROR,
    BridgeAsignado,
    CuadroConectado,
    FuenteAsignada,
    Incidencia,
    Subred,
)
from chplanner.dominio.modelo import ID_CUADRO_PRINCIPAL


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


def distribuir_modulos(modulos, proyecto, catalogo):
    """Distribuye los módulos en subredes y bridges y añade las fuentes (RF-09 a RF-11).

    Devuelve (bridges, fuentes, incidencias) y rellena el bridge y la subred
    de cada módulo. Los módulos llegan ordenados por ubicación, con los del
    cuadro principal primero, que es el orden que necesita el algoritmo.
    """
    distribucion = _Distribucion(proyecto, catalogo)
    incidencias = []
    for grupo in agrupar_por_cuadro(modulos):
        incidencias += distribucion.colocar_cuadro(grupo)

    fuentes = distribucion.anadir_fuentes()
    incidencias += distribucion.avisos_de_longitud()
    return distribucion.bridges, fuentes, incidencias


def agrupar_por_cuadro(modulos):
    """Listas de módulos del mismo cuadro, en el orden en que llegan (el cuadro principal primero)."""
    grupos = {}
    for modulo in modulos:
        if modulo.ubicacion not in grupos:
            grupos[modulo.ubicacion] = []
        grupos[modulo.ubicacion].append(modulo)
    return list(grupos.values())


class _Distribucion:
    """Datos y operaciones que comparten los pasos de la distribución.

    Agrupa en un objeto los límites que se leen una vez del catálogo y la lista
    de bridges que se va construyendo, para no pasarlos de función en función.
    """

    def __init__(self, proyecto, catalogo):
        self.proyecto = proyecto
        self.parametros = catalogo.parametros_cresnet()
        self.resistencia = catalogo.resistencia_cable(proyecto.calibre_cable)
        self.datos_bridge = catalogo.bridge()
        self.max_dispositivos = self.datos_bridge["dispositivos_por_subred"]
        self.max_consumo = potencia_util_w(catalogo.fuente())
        self.max_longitud_agregada = self.parametros["longitud_maxima_subred_m"]
        self.bridges = []
        self.datos_bridge = catalogo.bridge()
        self.max_dispositivos = self.datos_bridge["dispositivos_por_subred"]
        self.datos_fuente = catalogo.fuente()
        self.max_consumo = potencia_util_w(self.datos_fuente)

    # --- Comprobaciones ------------------------------------------------------

    def distancia(self, bridge, ubicacion):
        """Longitud del cable desde el bridge hasta el cuadro: 0 si están en el mismo cuadro (RC-06)."""
        if bridge.ubicacion == ubicacion.id:
            return 0
        return ubicacion.distancia_m

    def incumplimiento(self, bridge, subred, grupo):
        """Primera regla que se incumpliría al añadir a la subred los módulos del grupo, o None si caben.

        El grupo son módulos de un mismo cuadro: puede ser el cuadro entero o un solo módulo ([modulo]).
        """
        ubicacion = self.proyecto.buscar_ubicacion(grupo[0].ubicacion)
        if len(subred.modulos()) + len(grupo) > self.max_dispositivos:
            return "RC-01"
        consumo_grupo = 0
        for modulo in grupo:
            consumo_grupo += modulo.consumo_cresnet_w
        consumo = round(subred.consumo_w() + consumo_grupo, 2)

        if consumo > self.max_consumo:
            return "RC-03"
        distancia = self.distancia(bridge, ubicacion)
        if subred.buscar_cuadro(ubicacion.id) is None:  # el cable a un cuadro nuevo se suma a la longitud agregada
            if subred.longitud_agregada_m() + distancia > self.max_longitud_agregada:
                return "RC-04"
        # Al añadir consumo baja la longitud máxima de toda la subred, también para los cuadros que ya tenía
        distancia_maxima = max(subred.distancia_maxima_m(), distancia)
        if distancia_maxima > longitud_maxima_m(consumo, self.resistencia, self.parametros):
            return "RC-05"
        return None

    # --- Búsqueda de sitio ---------------------------------------------------

    def bridges_en(self, id_ubicacion):
        resultado = []
        for bridge in self.bridges:
            if bridge.ubicacion == id_ubicacion:
                resultado.append(bridge)
        return resultado

    def buscar_sitio(self, bridges, grupo):
        """Primera subred de esos bridges donde caben todos los módulos del grupo, abriendo la siguiente
        subred si está libre (RC-02).

        Devuelve (bridge, subred) o None. La subred nueva solo se añade al
        bridge si los módulos van a ir en ella.
        """
        for bridge in bridges:
            for subred in bridge.subredes:
                if self.incumplimiento(bridge, subred, grupo) is None:
                    return bridge, subred
            if len(bridge.subredes) < self.datos_bridge["subredes"]:
                nueva = Subred(numero=len(bridge.subredes) + 1)
                if self.incumplimiento(bridge, nueva, grupo) is None:
                    bridge.subredes.append(nueva)
                    return bridge, nueva
        return None

    def nuevo_bridge(self, id_ubicacion):
        """Crea un bridge en esa ubicación con su subred 1. No se añade a la lista hasta que se usa."""
        ubicacion = self.proyecto.buscar_ubicacion(id_ubicacion)
        bridge = BridgeAsignado(
            id=f"B{len(self.bridges) + 1:02d}",
            modelo=self.datos_bridge["modelo"],
            ubicacion=ubicacion.id,
            nombre_ubicacion=ubicacion.nombre,
            subredes=[Subred(numero=1)],
        )
        return bridge

    # --- Colocación ----------------------------------------------------------

    def colocar_cuadro(self, grupo):
        """Coloca los módulos de un cuadro. Un cuadro secundario va entero a una subred desde el cuadro
        principal si cabe, si no, recibe su propio bridge y nunca queda repartido entre bridges."""
        if grupo[0].ubicacion != ID_CUADRO_PRINCIPAL:
            sitio = self.buscar_sitio(self.bridges_en(ID_CUADRO_PRINCIPAL), grupo)  # paso 2a
            if sitio is None:
                bridge = self.nuevo_bridge(ID_CUADRO_PRINCIPAL)  # paso 2b
                if self.incumplimiento(bridge, bridge.subredes[0], grupo) is None:
                    self.bridges.append(bridge)
                    sitio = (bridge, bridge.subredes[0])
            if sitio is not None:
                for modulo in grupo:
                    self.anadir(sitio, modulo)
                return []
        incidencias = []
        for modulo in grupo:  # paso 1, o 2c (RC-07) para un cuadro secundario
            incidencia = self.colocar(modulo)
            if incidencia is not None:
                incidencias.append(incidencia)
        return incidencias

    def colocar(self, modulo):
        """Coloca un módulo en un bridge de su cuadro, creándolo si hace falta. Devuelve una incidencia si hay error."""
        sitio = self.buscar_sitio(self.bridges_en(modulo.ubicacion), [modulo])
        if sitio is None:
            bridge = self.nuevo_bridge(modulo.ubicacion)
            self.bridges.append(bridge)
            sitio = (bridge, bridge.subredes[0])
            regla = self.incumplimiento(bridge, bridge.subredes[0], [modulo])
            if regla is not None:
                # No cabe ni solo en un bridge propio: un módulo consume más de lo que da una fuente
                self.anadir(sitio, modulo)
                return Incidencia(
                    NIVEL_ERROR,
                    regla,
                    f"El módulo {modulo.id} ({modulo.modelo}) no se puede conectar a la red Cresnet "
                    f"cumpliendo la regla {regla}.",
                )
        self.anadir(sitio, modulo)
        return None

    def anadir(self, sitio, modulo):
        """Conecta el módulo a la subred: lo añade a su cuadro (creándolo si hace falta) y actualiza los datos."""
        bridge, subred = sitio
        ubicacion = self.proyecto.buscar_ubicacion(modulo.ubicacion)
        cuadro = subred.buscar_cuadro(ubicacion.id)
        if cuadro is None:
            cuadro = CuadroConectado(
                ubicacion=ubicacion.id,
                nombre_ubicacion=ubicacion.nombre,
                distancia_m=self.distancia(bridge, ubicacion),
            )
            subred.cuadros.append(cuadro)
        cuadro.modulos.append(modulo.id)
        cuadro.consumo_w = round(cuadro.consumo_w + modulo.consumo_cresnet_w, 2)
        subred.consumo_calculo_longitud_w = subred.consumo_w()
        subred.longitud_maxima_m = longitud_maxima_m(subred.consumo_w(), self.resistencia, self.parametros)
        modulo.bridge = bridge.id
        modulo.subred = subred.numero

        # --- Fuentes y avisos (pasos 3 y 4) --------------------------------------

    def anadir_fuentes(self):
        """Pone las fuentes de alimentación: una por bridge si puede alimentar las dos subredes o una por subred.

        Ejemplo: 9 módulos en el cuadro principal (48,6 W) en la subred 1 y uno a
        50 m (5,4 W) en la subred 2, con 18 AWG. Juntas suman 54 W, que caben en
        una fuente, pero con 54 W la longitud máxima es 37,6 m < 50 m: cada
        subred lleva su fuente.
        """
        fuentes = []
        for bridge in self.bridges:
            consumo = bridge.consumo_w()
            maxima_compartida = longitud_maxima_m(consumo, self.resistencia, self.parametros)
            distancia = 0
            for subred in bridge.subredes:
                distancia = max(distancia, subred.distancia_maxima_m())
            if consumo <= self.max_consumo and distancia <= maxima_compartida:
                fuentes.append(self.nueva_fuente(len(fuentes) + 1, bridge, bridge.subredes))
                for subred in bridge.subredes:
                    # La corriente de las dos subredes sale de la misma fuente: la longitud se calcula con las dos
                    subred.longitud_maxima_m = maxima_compartida
                    subred.consumo_calculo_longitud_w = round(consumo, 2)
            else:
                for subred in bridge.subredes:
                    fuentes.append(self.nueva_fuente(len(fuentes) + 1, bridge, [subred]))
        return fuentes

    def nueva_fuente(self, numero, bridge, subredes):
        """Crea una fuente para esas subredes del bridge y apunta en cada subred qué fuente la alimenta."""
        consumo = 0
        for subred in subredes:
            consumo += subred.consumo_w()
        fuente = FuenteAsignada(
            id=f"F{numero:02d}",
            modelo=self.datos_fuente["modelo"],
            potencia_w=self.datos_fuente["potencia_w"],
            bridge=bridge.id,
            ubicacion=bridge.ubicacion,
            subredes=[subred.numero for subred in subredes],
            consumo_w=round(consumo, 2),
        )
        for subred in subredes:
            subred.fuente = fuente.id
        return fuente

    def avisos_de_longitud(self):
        """Avisa de las subredes cuyo cuadro más lejano pasa del 80 % de su longitud máxima (RC-05)."""
        umbral = self.parametros["umbral_aviso_longitud"]
        avisos = []
        for bridge in self.bridges:
            for subred in bridge.subredes:
                distancia = subred.distancia_maxima_m()
                if distancia > 0 and distancia >= umbral * subred.longitud_maxima_m:
                    avisos.append(
                        Incidencia(
                            NIVEL_AVISO,
                            "RC-05",
                            f"La subred {subred.numero} de {bridge.id} llega a {distancia} m y, con un consumo de "
                            f"{subred.consumo_calculo_longitud_w} W, su máximo es {subred.longitud_maxima_m:.1f} m "
                            f"({subred.porcentaje_usado():.0f} %). Comprueba la distancia real del cable.",
                        )
                    )
        return avisos
