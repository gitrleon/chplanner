"""Configuración calculada por el motor de reglas.

Es el resultado de CU-06 Calcular configuración y será la entrada común de los
generadores de documentos (incrementos 5 y 6). Contendrá:

- los módulos de control y la carga conectada a cada canal (RF-07 y RF-08);
- la red Cresnet: bridges, subredes y fuentes de alimentación (RF-09 a RF-11);
- el procesador elegido (RF-12);
- los errores y avisos detectados (RF-15).
- los módulos y las incidencias (reglas RD) y las de la red Cresnet:
    bridges, subredes, cuadros conectados y fuentes de alimentación (reglas RC).

Igual que modelo.py, este módulo solo describe los datos: los calcula el
paquete motor_reglas/ y los muestra la interfaz.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from dataclasses import asdict, dataclass, field

from chplanner.dominio.modelo import Ubicacion

NIVEL_ERROR = "error"  # impide obtener una configuración válida
NIVEL_AVISO = "aviso"  # la configuración es válida, pero conviene revisarlo


@dataclass
class Incidencia:
    """Un error o aviso del cálculo, con la regla que lo produce (p. ej. "RD-04")."""

    nivel: str
    regla: str
    mensaje: str


@dataclass
class CanalAsignado:
    """Una carga conectada a un canal de un módulo (RD-03)."""

    canal: int
    id_carga: str
    nombre_carga: str
    estancia: str
    tipo: str
    potencia_w: float | None


@dataclass
class ModuloAsignado:
    """Un módulo de control con sus canales ocupados."""

    id: str
    modelo: str
    funcion: str
    ubicacion: str
    nombre_ubicacion: str
    numero_canales: int
    consumo_cresnet_w: float
    canales: list[CanalAsignado] = field(default_factory=list)
    bridge: str | None = None
    subred: int | None = None

    def potencia_total_w(self):
        """Suma de las potencias de las cargas conectadas (los motores cuentan 0)."""
        total = 0
        for canal in self.canales:
            total += canal.potencia_w or 0
        return total

    def canales_libres(self):
        return self.numero_canales - len(self.canales)


@dataclass
class CuadroConectado:
    """Cuadro al que llega una subred, con los módulos de esa subred montados en él (RC-06).

    distancia_m es la longitud del cable desde el bridge: la distancia del
    cuadro al cuadro principal, o 0 si el bridge está en el mismo cuadro.
    """

    ubicacion: str
    nombre_ubicacion: str
    distancia_m: float
    consumo_w: float = 0
    modulos: list[str] = field(default_factory=list)


@dataclass
class Subred:
    """Una de las subredes Cresnet de un bridge (reglas RC-01 a RC-05).

    La fórmula de longitud (RC-05) se aplica a toda la subred: con el consumo
    de todos sus módulos y la distancia del cuadro más lejano. Si una fuente
    alimenta las dos subredes del bridge, la longitud se calcula con el consumo
    de las dos, que es el que pasa por la fuente: por eso se guarda aparte el
    consumo con el que se ha calculado (consumo_calculo_longitud_w).
    """

    numero: int
    cuadros: list[CuadroConectado] = field(default_factory=list)
    longitud_maxima_m: float = 0
    consumo_calculo_longitud_w: float = 0
    fuente: str | None = None

    def modulos(self):
        ids = []
        for cuadro in self.cuadros:
            ids.extend(cuadro.modulos)
        return ids

    def consumo_w(self):
        total = 0
        for cuadro in self.cuadros:
            total += cuadro.consumo_w
        return round(total, 2)

    def distancia_maxima_m(self):
        """Distancia del cuadro más lejano: es la que se compara con la longitud máxima (RC-05)."""
        distancia = 0
        for cuadro in self.cuadros:
            distancia = max(distancia, cuadro.distancia_m)
        return distancia

    def longitud_agregada_m(self):
        """Suma de los cables hasta cada cuadro (RC-04)."""
        total = 0
        for cuadro in self.cuadros:
            total += cuadro.distancia_m
        return total

    def porcentaje_usado(self):
        """Qué parte de la longitud máxima ocupa el cuadro más lejano, en %."""
        if self.longitud_maxima_m <= 0:
            return 0
        return 100 * self.distancia_maxima_m() / self.longitud_maxima_m

    def buscar_cuadro(self, id_ubicacion):
        for cuadro in self.cuadros:
            if cuadro.ubicacion == id_ubicacion:
                return cuadro
        return None

    def a_diccionario(self):
        """Convertir a diccionario los datos de la subred para el JSON,
        con los valores calculados que necesitan los documentos."""
        datos = asdict(self)
        datos["longitud_maxima_m"] = round(self.longitud_maxima_m, 2)
        datos["consumo_calculo_longitud_w"] = round(self.consumo_calculo_longitud_w, 2)
        datos["modulos"] = self.modulos()
        datos["consumo_w"] = self.consumo_w()
        datos["distancia_maxima_m"] = self.distancia_maxima_m()
        datos["longitud_agregada_m"] = self.longitud_agregada_m()
        return datos


@dataclass
class BridgeAsignado:
    """Bridge Ethernet-Cresnet en el cuadro principal o si hace falta, en un cuadro remoto (RC-07).

    Los bridges se conectan al procesador por Ethernet así que la distancia
    entre cuadros no limita dónde se pueden poner.
    """

    id: str
    modelo: str
    ubicacion: str
    nombre_ubicacion: str
    subredes: list[Subred] = field(default_factory=list)

    def consumo_w(self):
        total = 0
        for subred in self.subredes:
            total += subred.consumo_w()
        return round(total, 2)

    def a_diccionario(self):
        """Conviert la clase en diccionario para el JSON y luego se llama a subred para que calcule sus campos"""
        datos = asdict(self)
        datos["subredes"] = [subred.a_diccionario() for subred in self.subredes]
        return datos


@dataclass
class FuenteAsignada:
    """Fuente de alimentación Cresnet conectada a una o a las dos subredes de un bridge (RC-03)."""

    id: str
    modelo: str
    potencia_w: float
    bridge: str
    ubicacion: str
    subredes: list[int]
    consumo_w: float


@dataclass
class Configuracion:
    """Resultado completo del cálculo (CU-06): equipos, procesador e incidencias.

    Se guarda aunque tenga errores, para que la pantalla de resultados pueda
    explicar qué regla no se cumple.
    """

    proyecto: str
    calibre_cable: str
    # Momento del cálculo (AAAA-MM-DDTHH:MM:SS).
    # Para comprobar que el listado y el conexionado salen del mismo cálculo
    fecha_calculo: str = ""
    ubicaciones: list[Ubicacion] = field(default_factory=list)
    modulos: list[ModuloAsignado] = field(default_factory=list)
    bridges: list[BridgeAsignado] = field(default_factory=list)
    fuentes: list[FuenteAsignada] = field(default_factory=list)
    procesador: str | None = None
    recursos_requeridos: dict = field(default_factory=dict)
    limites_procesador: dict = field(default_factory=dict)
    incidencias: list[Incidencia] = field(default_factory=list)

    def _incicencias_por_nivel(self, nivel):
        resultado = []
        for incidencia in self.incidencias:
            if incidencia.nivel == nivel:
                resultado.append(incidencia)
        return resultado

    def errores(self):
        return self._incicencias_por_nivel(NIVEL_ERROR)

    def avisos(self):
        return self._incicencias_por_nivel(NIVEL_AVISO)

    def es_valida(self):
        """Válida si no hay ningún error. Los avisos no la invalidan: solo piden revisar algo."""
        return len(self.errores()) == 0

    def numero_cargas_asignadas(self):
        """Cargas que tienen canal en algún módulo; las que no caben en ninguno (reglas RD) no cuentan."""
        total = 0
        for modulo in self.modulos:
            total += len(modulo.canales)
        return total

    def cantidades(self):
        """Unidades de cada modelo de equipo: {"MC4-R": 1, "DIN-CENCN-2-POE": 1, "DIN-8SW8-I": 3, ...}."""
        cantidades = {}
        if self.procesador is not None:
            cantidades[self.procesador] = 1
        for grupo in (self.bridges, self.fuentes, self.modulos):
            for equipo in grupo:
                cantidades[equipo.modelo] = cantidades.get(equipo.modelo, 0) + 1
        return cantidades

    def a_diccionario(self):
        """Datos de la configuración con la forma del fichero JSON que leerán los generadores de documentos."""
        return {
            "proyecto": self.proyecto,
            "calibre_cable": self.calibre_cable,
            "fecha_calculo": self.fecha_calculo,
            "valida": self.es_valida(),
            "ubicaciones": [asdict(ubicacion) for ubicacion in self.ubicaciones],
            "procesador": {
                "modelo": self.procesador,
                "recursos_requeridos": self.recursos_requeridos,
                "limites": self.limites_procesador,
            },
            "modulos": [asdict(modulo) for modulo in self.modulos],
            "bridges": [bridge.a_diccionario() for bridge in self.bridges],
            "fuentes": [asdict(fuente) for fuente in self.fuentes],
            "cantidades": self.cantidades(),
            "incidencias": [asdict(incidencia) for incidencia in self.incidencias],
        }
