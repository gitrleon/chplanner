"""Formato de los números para mostrarlos al usuario, en la pantalla y en los documentos.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""


def formatear_numero(valor, decimales=1):
    """Escribe un número como se lee en español: con coma decimal y sin decimales sobrantes.

    formatear_numero(5.4) -> "5,4"; formatear_numero(60.0) -> "60"; formatear_numero(None) -> "—".
    """
    if valor is None:
        return "—"
    texto = f"{valor:.{decimales}f}"
    if "." in texto:
        texto = texto.rstrip("0").rstrip(".")
    return texto.replace(".", ",")


def formatear_potencia(valor):
    """Potencia en vatios para mostrar: "40 W", "7,5 W". Los motores no llevan potencia (None): "—"."""
    if valor is None:
        return "—"
    return f"{formatear_numero(valor)} W"
