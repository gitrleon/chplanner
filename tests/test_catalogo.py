"""Pruebas de la lectura del catálogo.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from chplanner.validacion.esquema import cargar_esquema


def test_calibres_de_cable(catalogo):
    assert catalogo.calibres_cable() == ["18AWG", "12AWG"]


def test_calibres_iguales_en_catalogo_y_esquema(catalogo):
    """Los calibres están en el catálogo y en el JSON Schema: deben coincidir."""
    esquema = cargar_esquema()
    calibres_esquema = esquema["properties"]["proyecto"]["properties"]["calibre_cable"]["enum"]
    assert catalogo.calibres_cable() == calibres_esquema
