"""Lo que comparten los documentos, además del estilo: la configuración de la que salen y su cabecera.

Los documentos solo se generan a partir de la configuración exportada y si es
válida. Los dos llevan en la cabecera los mismos datos del
proyecto y nombran los cuadros de la misma forma.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from datetime import date, datetime
from pathlib import Path

from chplanner import VERSION
from chplanner.dominio.modelo import ID_CUADRO_PRINCIPAL
from chplanner.formato_numeros import formatear_numero
from chplanner.persistencia import abrir_configuracion


class ErrorDocumento(Exception):
    """No se puede generar el documento, porque la configuración no es válida."""


def abrir_configuracion_valida(ruta_configuracion, documento):
    """Lee la configuración exportada; si no es válida, lanza ErrorDocumento.

    documento es el nombre que sale en el mensaje: "el listado", "el conexionado".
    """
    configuracion = abrir_configuracion(ruta_configuracion)
    if not configuracion["valida"]:
        raise ErrorDocumento(f"La configuración no es válida: corrige los errores antes de generar {documento}.")
    return configuracion


def datos_cabecera(configuracion, ruta_configuracion):
    """Datos del proyecto para la cabecera del documento: [("Proyecto", "Casa López"), ...]."""
    return [
        ("Proyecto", configuracion["proyecto"]),
        ("Fecha", date.today().strftime("%d/%m/%Y")),
        ("Cable Cresnet", configuracion["calibre_cable"]),
        ("Configuración", f"{Path(ruta_configuracion).name} · calculada el {_fecha_calculo(configuracion)}"),
        ("Generado con", f"CHPlanner {VERSION}"),
    ]


def titulo_cuadro(ubicacion):
    """Nombre del cuadro y, si no es el principal, su distancia al principal."""
    if ubicacion["id"] == ID_CUADRO_PRINCIPAL:
        return ubicacion["nombre"]
    return f"{ubicacion['nombre']} · a {formatear_numero(ubicacion['distancia_m'])} m del cuadro principal"


def _fecha_calculo(configuracion):
    """Fecha y hora del cálculo para la cabecera, como «06/12/2026 08:15». Es la misma en los dos documentos."""
    return datetime.fromisoformat(configuracion["fecha_calculo"]).strftime("%d/%m/%Y %H:%M")
