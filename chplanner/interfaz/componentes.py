"""Pequeñas piezas de interfaz que usan todas las pantallas.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from nicegui import ui


def avisar(mensaje):
    """Muestra un mensaje breve de confirmación (verde)."""
    ui.notify(mensaje, type="positive")


def mostrar_errores(error):
    """Muestra los mensajes de un ErrorValidacion.

    Si solo hay un error se muestra como aviso rojo. Si hay varios (por
    ejemplo, al abrir un fichero con muchos fallos) se muestran todos juntos
    en una ventana, para que el usuario pueda leerlos con calma.
    """
    if len(error.errores) == 1:
        ui.notify(error.errores[0], type="negative", multi_line=True)
        return
    with ui.dialog() as ventana, ui.card().classes("w-[40rem]"):
        ui.label(f"Se han encontrado {len(error.errores)} errores").classes("text-lg font-bold text-negative")
        for mensaje in error.errores:
            ui.label("• " + mensaje)
        ui.button("Cerrar", on_click=ventana.close).classes("self-end")
    ventana.open()


async def confirmar(pregunta, texto_boton="Aceptar"):
    """Pregunta al usuario y espera su respuesta. Devuelve True si acepta.

    Es una función asíncrona (async) porque tiene que esperar a que el usuario
    pulse un botón. Quien la use debe llamarla con "await".
    """
    with ui.dialog() as ventana, ui.card():
        ui.label(pregunta)
        with ui.row().classes("w-full justify-end"):
            ui.button("Cancelar", on_click=lambda: ventana.submit(False)).props("flat")
            ui.button(texto_boton, on_click=lambda: ventana.submit(True))
    respuesta = await ventana
    ventana.delete()
    return respuesta is True


async def pedir_texto(pregunta, etiqueta, valor_inicial=""):
    """Pide un texto al usuario en una ventana. Devuelve el texto o None si cancela."""
    with ui.dialog() as ventana, ui.card():
        ui.label(pregunta)
        campo = ui.input(etiqueta, value=valor_inicial).classes("w-80")
        campo.on("keydown.enter", lambda: ventana.submit(campo.value))
        with ui.row().classes("w-full justify-end"):
            ui.button("Cancelar", on_click=lambda: ventana.submit(None)).props("flat")
            ui.button("Aceptar", on_click=lambda: ventana.submit(campo.value))
    respuesta = await ventana
    ventana.delete()
    return respuesta


def crear_lista_desplazable():
    """Caja de altura fija con su propia barra de desplazamiento.

    Cuando la lista crece, solo se desplaza el contenido de la caja y no la
    página entera, así que la línea para añadir sigue siempre a la vista.
    Se usa con "with": todo lo que se cree dentro queda en la caja.
    """
    return ui.scroll_area().classes("w-full h-80 border rounded")


def bajar_al_final(lista):
    """Muestra el final de una lista desplazable, donde está el último elemento añadido.

    Se espera una décima de segundo para que la lista ya esté dibujada en la
    ventana antes de desplazarla.
    """
    ui.timer(0.1, lambda: lista.scroll_to(percent=1.0), once=True)


def al_terminar_de_editar(campo, accion):
    """Ejecuta 'accion' cuando el usuario sale del campo o pulsa Intro.

    Así los datos no se validan con cada tecla, sino cuando el usuario ha
    terminado de escribir.
    """
    campo.on("blur", accion)
    campo.on("keydown.enter", accion)


def leer_numero(valor):
    """Convierte el valor de un ui.number en el número que se guarda.

    ui.number siempre devuelve decimales (120.0). Si el número es entero se
    guarda como entero (120) para que el fichero JSON sea más fácil de leer.
    Si el campo está vacío devuelve None.
    """
    if valor is None:
        return None
    if float(valor).is_integer():
        return int(valor)
    return float(valor)


def formatear_numero(valor, decimales=1):
    """Escribe un número como se lee en español: con coma decimal y sin decimales sobrantes.

    numero_es(5.4) -> "5,4"; numero_es(60.0) -> "60"; numero_es(None) -> "—".
    """
    if valor is None:
        return "—"
    texto = f"{valor:.{decimales}f}"
    if "." in texto:
        texto = texto.rstrip("0").rstrip(".")
    return texto.replace(".", ",")
