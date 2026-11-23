"""Configuración calculada por el motor de reglas.

Es el resultado de CU-06 Calcular configuración y será la entrada común de los
generadores de documentos (incrementos 5 y 6). Contendrá:

- los módulos de control y la carga conectada a cada canal (RF-07 y RF-08);
- la red Cresnet: bridges, subredes y fuentes de alimentación (RF-09 a RF-11);
- el procesador elegido (RF-12);
- los errores y avisos detectados (RF-15).

Igual que modelo.py, este módulo solo describe los datos: los calcula el
paquete motor_reglas/ y los muestra la interfaz.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from dataclasses import dataclass, field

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
    numero_canales: int
    consumo_cresnet_w: float
    canales: list[CanalAsignado] = field(default_factory=list)

    def potencia_total_w(self):
        """Suma de las potencias de las cargas conectadas (los motores cuentan 0)."""
        total = 0
        for canal in self.canales:
            total += canal.potencia_w or 0
        return total

    def canales_libres(self):
        return self.numero_canales - len(self.canales)