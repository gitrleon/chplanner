"""Cálculo de la configuración: ejecuta en orden las etapas del motor de reglas.

1. Módulos (reglas_modulos.py): elige el módulo de cada carga y le asigna
   un canal (RF-07, RF-08. reglas RD).
2. Red Cresnet (reglas_cresnet.py): reparte los módulos en subredes y
   bridges y añade las fuentes (RF-09 a RF-11. reglas RC).
3. Procesador (reglas_procesador.py): elige el procesador de menor
   capacidad que cumpla los límites (RF-12. reglas RS).

Cada etapa usa el resultado de la anterior: la red Cresnet reparte los
módulos que ha creado la etapa 1, y el procesador necesita el número de
bridges que sale de la etapa 2. Aunque una etapa encuentre errores, las
siguientes se ejecutan igualmente, para informar de todos los problemas a la
vez; la configuración solo es válida si no hay ningún error.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from datetime import datetime

from chplanner.dominio.configuracion import Configuracion
from chplanner.motor_reglas.reglas_cresnet import distribuir_modulos
from chplanner.motor_reglas.reglas_modulos import asignar_cargas
from chplanner.motor_reglas.reglas_procesador import seleccionar_procesador


def calcular(proyecto, catalogo):
    """Calcula la configuración de un proyecto cuyos datos ya se han validado (CU-06)."""
    modulos, incidencias_modulos = asignar_cargas(proyecto, catalogo)
    bridges, fuentes, incidencias_cresnet = distribuir_modulos(modulos, proyecto, catalogo)
    procesador, recursos_requeridos, limites, incidencias_procesador = seleccionar_procesador(
        proyecto, len(bridges), catalogo
    )
    return Configuracion(
        proyecto=proyecto.nombre,
        calibre_cable=proyecto.calibre_cable,
        fecha_calculo=datetime.now().isoformat(timespec="seconds"),
        ubicaciones=proyecto.ubicaciones,
        modulos=modulos,
        bridges=bridges,
        fuentes=fuentes,
        procesador=procesador,
        recursos_requeridos=recursos_requeridos,
        limites_procesador=limites,
        incidencias=incidencias_modulos + incidencias_cresnet + incidencias_procesador,
    )
