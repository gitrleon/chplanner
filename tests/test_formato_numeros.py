"""Pruebas del formato de los números (chplanner/formato_numeros.py).

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import pytest

from chplanner.formato_numeros import formatear_potencia


@pytest.mark.parametrize(
    "valor, texto",
    [
        pytest.param(40, "40 W", id="entero"),
        pytest.param(7.5, "7,5 W", id="con-decimales"),
        pytest.param(None, "—", id="motor-sin-potencia"),
    ],
)
def test_formatear_potencia(valor, texto):
    assert formatear_potencia(valor) == texto
