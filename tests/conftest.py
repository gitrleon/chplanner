"""Datos comunes para las pruebas (fixtures de pytest).

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import copy
from pathlib import Path

import pytest

from chplanner.dominio.catalogo import cargar_catalogo
from chplanner.servicio_proyecto import ServicioProyecto

CARPETA_EJEMPLOS = Path(__file__).resolve().parent.parent / "ejemplos"


@pytest.fixture
def catalogo():
    """El catálogo real de la aplicación (datos/catalogo.json)."""
    return cargar_catalogo()


@pytest.fixture
def servicio(catalogo, tmp_path):
    """Un servicio que guarda los proyectos en una carpeta temporal de la prueba."""
    return ServicioProyecto(catalogo, tmp_path)


@pytest.fixture
def servicio_con_proyecto(servicio):
    """Un servicio con un proyecto nuevo y una estancia (E01 Salón)."""
    servicio.nuevo_proyecto("Vivienda prueba", "18AWG")
    servicio.anadir_estancia("Salón")
    return servicio


@pytest.fixture
def servicio_todas_las_funciones(catalogo, tmp_path):
    """Como servicio_con_proyecto, pero con las tres funciones habilitadas (como en el incremento 4)."""
    servicio = ServicioProyecto(catalogo, tmp_path, funciones_habilitadas=catalogo.funciones())
    servicio.nuevo_proyecto("Vivienda prueba", "18AWG")
    servicio.anadir_estancia("Salón")
    return servicio


@pytest.fixture
def ruta_ejemplo():
    """Fichero de ejemplo incluido en la carpeta ejemplos/."""
    return CARPETA_EJEMPLOS / "vivienda_ejemplo.json"


# Fichero de requisitos completo, con las tres funciones y un cuadro secundario
_DATOS_VIVIENDA = {
    "proyecto": {"nombre": "Vivienda ejemplo", "version_esquema": "1.0", "calibre_cable": "18AWG"},
    "ubicaciones": [
        {"id": "U00", "nombre": "Cuadro principal de domótica", "distancia_m": 0},
        {"id": "U01", "nombre": "Cuadro secundario garaje", "distancia_m": 35},
    ],
    "estancias": [
        {
            "id": "E01",
            "nombre": "Salón",
            "cargas": [
                {
                    "id": "C001",
                    "nombre": "Luz regulable 1",
                    "funcion": "iluminacion_regulable",
                    "tipo_luminaria": "led",
                    "potencia_w": 120,
                    "ubicacion": "U00",
                },
                {
                    "id": "C002",
                    "nombre": "Persiana 1",
                    "funcion": "motor",
                    "tipo_motor": "persiana",
                    "ubicacion": "U00",
                },
            ],
        },
        {
            "id": "E02",
            "nombre": "Garaje",
            "cargas": [
                {
                    "id": "C003",
                    "nombre": "Luz on/off 1",
                    "funcion": "iluminacion_no_regulable",
                    "tipo_luminaria": "incandescente",
                    "potencia_w": 60,
                    "ubicacion": "U01",
                }
            ],
        },
    ],
}


@pytest.fixture
def datos_vivienda():
    """Copia de un fichero de requisitos completo; cada prueba puede modificarla sin afectar a las demás."""
    return copy.deepcopy(_DATOS_VIVIENDA)
