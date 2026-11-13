"""Acciones de los botones «Guardar» y «Guardar como» (CU-01).

Se usan desde la cabecera de la ventana y desde el paso 1. Al estar en un
módulo propio, todos los botones hacen exactamente lo mismo, sin repetir código.

Este módulo solo se ocupa de la parte de pantalla: pedir el nombre del
fichero, confirmar si se va a sustituir uno y avisar del resultado. El
fichero lo escriben servicio_proyecto.py y persistencia.py.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from nicegui import ui

from chplanner.interfaz.componentes import avisar, confirmar, mostrar_errores, pedir_texto
from chplanner.servicio_proyecto import ErrorValidacion


async def guardar_proyecto(asistente):
    """Guarda en el fichero abierto. Si el proyecto es nuevo, pide el nombre del fichero."""
    if asistente.servicio.ruta is None:
        await guardar_proyecto_como(asistente)
    else:
        escribir_fichero(asistente, asistente.servicio.ruta)


async def guardar_proyecto_como(asistente):
    """Pide el nombre del fichero y guarda el proyecto con ese nombre.

    Si ya existe otro fichero con el mismo nombre, pregunta antes de
    sustituirlo (flujo alternativo A3). Si el usuario cancela, no se guarda.
    """
    servicio = asistente.servicio
    nombre = await pedir_texto(
        "¿Con qué nombre quieres guardar el proyecto?", "Nombre del fichero", servicio.nombre_fichero_propuesto()
    )
    if not nombre or nombre.strip() == "":
        return  # el usuario ha cancelado
    ruta = servicio.ruta_para(nombre)
    if ruta.exists() and ruta != servicio.ruta:  # A3: el fichero ya existe
        if not await confirmar(f"Ya existe el fichero {ruta.name}. ¿Quieres sustituirlo?", "Sustituir"):
            return
    escribir_fichero(asistente, ruta)


def escribir_fichero(asistente, ruta):
    """Guarda el proyecto en la ruta indicada y avisa del resultado.

    Si no se puede escribir (disco lleno, sin permisos...) o los datos no
    cumplen el esquema, muestra el error y el proyecto sigue sin guardar.
    """
    try:
        ruta_guardada = asistente.servicio.guardar_proyecto(ruta)
    except OSError as error:
        ui.notify(f"No se ha podido guardar el fichero: {error}", type="negative", multi_line=True)
        return
    except ErrorValidacion as error:  # los datos no cumplen el esquema
        mostrar_errores(error)
        return
    avisar(f"Proyecto guardado en {ruta_guardada}")
    asistente.actualizar()
