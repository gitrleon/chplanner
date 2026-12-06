"""Validación de las entradas (RF-06, caso de uso CU-07 Validar entradas).

Todas las funciones siguen la misma idea: reciben los datos que se quieren
guardar y devuelven una lista de mensajes de error. Si la lista está vacía,
los datos son correctos. No muestran nada en pantalla ni lanzan excepciones,
así que son fáciles de probar.

Cada mensaje indica qué elemento falla, la causa y qué debe hacer el usuario
(RNF-01).

Aquí solo se comprueba que los datos estén completos y tengan sentido. Los
límites de los equipos (canales, potencias por canal y por módulo, número de
dispositivos...) los comprueba el motor de reglas (reglas RS, RC y RD).

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import math

from chplanner.dominio.modelo import ID_CUADRO_PRINCIPAL

MAX_LONGITUD_NOMBRE_PROYECTO = 80
MAX_LONGITUD_NOMBRE = 60
# MAX_DISTANCIA_M = 1000


def es_numero(valor):
    """True si el valor es un número finito (int o float).

    bool no cuenta como número, y tampoco NaN ni infinito: con ellos las
    comparaciones de las reglas no funcionan (NaN no es mayor ni menor que nada).
    """
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor)


def _validar_texto(texto, que_es, longitud_maxima):
    """Comprueba un nombre: no vacío, no demasiado largo y que empiece por una letra o un número.

    Un nombre como ".salón" o "_garaje" se rechaza: los símbolos al principio
    suelen ser errores al escribir y desordenan las listas y los documentos.
    isalnum() acepta letras con tilde y la ñ, así que "Ático" o "Ñu" son válidos.
    """
    if not isinstance(texto, str) or texto.strip() == "":
        return [f"{que_es}: el nombre está vacío. Escribe un nombre."]
    nombre = texto.strip()
    if len(nombre) > longitud_maxima:
        return [f"{que_es}: el nombre tiene más de {longitud_maxima} caracteres. Escribe un nombre más corto."]
    if not nombre[0].isalnum():
        return [f"{que_es} «{nombre}»: el nombre debe empezar por una letra o un número. Quita el símbolo inicial."]
    return []


def _mismo_nombre(nombre_a, nombre_b):
    """Compara dos nombres sin tener en cuenta mayúsculas ni espacios de los extremos."""
    return nombre_a.strip().lower() == nombre_b.strip().lower()


# --- Proyecto -------------------------------------------------------------------


def validar_datos_proyecto(nombre, calibre_cable, catalogo):
    errores = _validar_texto(nombre, "Proyecto", MAX_LONGITUD_NOMBRE_PROYECTO)
    if calibre_cable not in catalogo.calibres_cable():
        errores.append(
            f"Proyecto: el calibre de cable «{calibre_cable}» no está en el catálogo. Elige uno de la lista."
        )
    return errores


# --- Estancias ------------------------------------------------------------------


def validar_estancia(nombre, proyecto, id_estancia=None):
    """Valida el nombre de una estancia: no puede estar vacío ni repetirse.

    id_estancia es None al añadir una estancia nueva. Al renombrar una que ya
    existe se pasa su id para no compararla consigo misma.
    """
    errores = _validar_texto(nombre, "Estancia", MAX_LONGITUD_NOMBRE)
    if errores:
        return errores
    for estancia in proyecto.estancias:
        if estancia.id != id_estancia and _mismo_nombre(estancia.nombre, nombre):
            errores.append(f"Estancia «{nombre.strip()}»: ya existe una estancia con ese nombre. Usa otro nombre.")
    return errores


# --- Ubicaciones de montaje (RF-16) ---------------------------------------------


def validar_ubicacion(nombre, distancia_m, proyecto, id_ubicacion=None):
    """Valida un cuadro secundario y su distancia aproximada al cuadro principal."""
    errores = _validar_texto(nombre, "Ubicación", MAX_LONGITUD_NOMBRE)
    if not errores:
        for ubicacion in proyecto.ubicaciones:
            if ubicacion.id != id_ubicacion and _mismo_nombre(ubicacion.nombre, nombre):
                errores.append(
                    f"Ubicación «{nombre.strip()}»: ya existe una ubicación con ese nombre. Usa otro nombre."
                )

    if id_ubicacion == ID_CUADRO_PRINCIPAL:
        if distancia_m != 0:
            errores.append("Ubicación «Cuadro principal de domótica»: su distancia es siempre 0 m.")
    elif not es_numero(distancia_m):
        errores.append(f"Ubicación «{nombre}»: falta la distancia. Escribe la distancia aproximada en metros.")
    elif distancia_m <= 0:
        errores.append(f"Ubicación «{nombre}»: la distancia debe ser mayor que 0. Corrige la distancia.")
    return errores


def validar_borrado_ubicacion(id_ubicacion, proyecto):
    """No se puede borrar el cuadro principal ni una ubicación que usen las cargas."""
    if id_ubicacion == ID_CUADRO_PRINCIPAL:
        return ["El cuadro principal de domótica no se puede eliminar."]
    errores = []
    for carga in proyecto.todas_las_cargas():
        if carga.ubicacion == id_ubicacion:
            errores.append(
                f"La ubicación está asignada a la carga «{carga.nombre}». "
                "Cambia la ubicación de esa carga antes de eliminarla."
            )
    return errores


# --- Proyecto completo (al abrir un fichero) ------------------------------------


def _ids_repetidos(ids):
    vistos = []
    repetidos = []
    for identificador in ids:
        if identificador in vistos and identificador not in repetidos:
            repetidos.append(identificador)
        vistos.append(identificador)
    return repetidos


def validar_proyecto(proyecto, catalogo):
    """Revisa el contenido de un proyecto completo, por ejemplo uno leído de un fichero.

    Se llama después de comprobar el fichero con el JSON Schema (esquema.py),
    así que aquí ya no se repite lo que el esquema garantiza: la versión del
    esquema, los campos obligatorios, sus tipos y que exista el cuadro U00.

    Reutiliza las mismas funciones que se usan al introducir los datos en
    pantalla, de forma que las reglas están escritas una sola vez.
    """
    errores = validar_datos_proyecto(proyecto.nombre, proyecto.calibre_cable, catalogo)

    # Identificadores únicos
    ids_ubicaciones = [u.id for u in proyecto.ubicaciones]
    ids_estancias = [e.id for e in proyecto.estancias]
    ids_cargas = [c.id for c in proyecto.todas_las_cargas()]
    for identificador in _ids_repetidos(ids_ubicaciones + ids_estancias + ids_cargas):
        errores.append(f"El identificador «{identificador}» está repetido en el fichero.")

    for ubicacion in proyecto.ubicaciones:
        errores += validar_ubicacion(ubicacion.nombre, ubicacion.distancia_m, proyecto, ubicacion.id)

    for estancia in proyecto.estancias:
        errores += validar_estancia(estancia.nombre, proyecto, estancia.id)
        for carga in estancia.cargas:
            errores += validar_carga(
                carga.nombre,
                carga.funcion,
                carga.tipo,
                carga.potencia_w,
                carga.ubicacion,
                estancia,
                proyecto,
                catalogo,
                carga.id,
            )

    # Un mismo problema puede aparecer dos veces (p. ej. dos estancias con el
    # mismo nombre generan el aviso en cada una). Se quitan los repetidos.
    errores_sin_repetir = []
    for error in errores:
        if error not in errores_sin_repetir:
            errores_sin_repetir.append(error)
    return errores_sin_repetir


# --- Cargas (RF-03 a RF-05) -----------------------------------------------------


def validar_carga(nombre, funcion, tipo, potencia_w, ubicacion, estancia, proyecto, catalogo, id_carga=None):
    """Valida los datos de una carga antes de añadirla o modificarla.

    Reglas:
    - el nombre no puede estar vacío ni repetirse dentro de la misma estancia;
    - la función y el tipo deben existir en el catálogo;
    - la iluminación necesita una potencia mayor que 0 W;
    - los motores no llevan potencia (su consumo no se tiene en cuenta)
    - la ubicación de montaje debe existir.

    id_carga es None al añadir una carga nueva. Al modificar una que ya existe
    se pasa su id para no compararla consigo misma.
    """
    texto_carga = f"Carga «{nombre}» ({estancia.nombre})"

    errores = _validar_texto(nombre, f"Carga de {estancia.nombre}", MAX_LONGITUD_NOMBRE)
    if not errores:
        for otra in estancia.cargas:
            if otra.id != id_carga and _mismo_nombre(otra.nombre, nombre):
                errores.append(f"{texto_carga}: ya hay otra carga con ese nombre en la estancia. Usa otro nombre.")

    if not catalogo.existe_funcion(funcion):
        errores.append(f"{texto_carga}: la función «{funcion}» no existe en el catálogo.")
        return errores  # sin una función válida no se pueden comprobar el tipo ni la potencia

    if not catalogo.existe_tipo(funcion, tipo):
        errores.append(
            f"{texto_carga}: el tipo «{tipo}» no es válido para {catalogo.nombre_funcion(funcion)}. "
            "Elige un tipo de la lista."
        )

    if catalogo.requiere_potencia(funcion):
        if not es_numero(potencia_w):
            errores.append(f"{texto_carga}: falta la potencia. Escribe la potencia total del circuito en vatios.")
        elif potencia_w <= 0:
            errores.append(f"{texto_carga}: la potencia debe ser mayor que 0 W. Corrige la potencia.")
    elif potencia_w is not None:
        errores.append(f"{texto_carga}: los motores no llevan potencia. Deja la potencia vacía.")

    if proyecto.buscar_ubicacion(ubicacion) is None:
        errores.append(f"{texto_carga}: la ubicación de montaje «{ubicacion}» no existe. Elige una de la lista.")

    return errores


def validar_cantidad(cantidad):
    """Número de cargas iguales que se añaden de una vez: un entero mayor que 0, sin límite superior."""
    if not isinstance(cantidad, int) or isinstance(cantidad, bool) or cantidad < 1:
        return ["La cantidad debe ser un número entero mayor que 0. Corrige la cantidad."]
    return []
