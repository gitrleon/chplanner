"""Motor de reglas: selección, dimensionamiento y asignación de equipos (incrementos 2 a 4).

Se ejecuta sin interfaz: recibe el proyecto y el catálogo y devuelve la
configuración calculada (dominio/configuracion.py). Módulos:

- reglas_modulos.py: reglas RD (módulos de control y asignación a canales).
- reglas_cresnet.py: reglas RC (red Cresnet, subredes y alimentación).


Módulos previstos:
- reglas_cresnet.py: reglas RC (red Cresnet, subredes y alimentación).
- reglas_procesador.py: reglas RS (procesador).
- calculo.py: ejecuta en orden las etapas del cálculo (apartado 6.3).

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""
