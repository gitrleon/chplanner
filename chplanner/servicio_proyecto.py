"""Servicio del proyecto abierto: las operaciones de los casos de uso.

La interfaz nunca modifica el modelo directamente: siempre llama a un método
de esta clase. Cada método valida los datos, aplica el cambio y marca el
proyecto como modificado. Si los datos no son válidos, lanza ErrorValidacion
y el proyecto no cambia. Así el proyecto en memoria siempre es correcto.

Separar esta lógica de la interfaz permite probarla con pytest sin abrir
ninguna ventana y, si algún día se cambia NiceGUI por otra biblioteca, esta
parte no se toca (RNF-02).

Incremento 1: CU-01 Gestionar proyecto y CU-02 Gestionar estancias, con las
ubicaciones de montaje (RF-16).

Incremento 2: CU-03 a CU-05 Introducir cargas. Las operaciones sirven para las
tres funciones, pero solo se pueden añadir las de FUNCIONES_HABILITADAS.
CU-06 Calcular configuración: valida el proyecto y ejecuta el motor de reglas.

Incremento 3: se habilita la iluminación regulable (módulos DIN-1DIMU4).
Incremento 4: se habilitan los motores de 230 V (persianas y estores).
Incremento 5: CU-08 Generar listado de materiales.
Incremento 6: CU-09 Generar documentación de conexionado.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from pathlib import Path

from chplanner import persistencia
from chplanner.dominio.modelo import Carga, Estancia, Proyecto, Ubicacion
from chplanner.generador_documentos import conexionado, listado_materiales
from chplanner.generador_documentos.datos_comunes import ErrorDocumento
from chplanner.motor_reglas import calculo_configuracion
from chplanner.validacion import datos_entrada

# Funciones de carga que se pueden añadir en este incremento. El catálogo ya
# tiene las tres, pero la iluminación regulable (incremento 3) y los motores
# (incremento 4) aún no tienen sus reglas en el motor, así que no se permiten.
FUNCIONES_HABILITADAS = ["iluminacion_no_regulable", "iluminacion_regulable", "motor"]


class ErrorValidacion(Exception):
    """Los datos no son válidos. El atributo 'errores' contiene los mensajes."""

    def __init__(self, errores):
        super().__init__("\n".join(errores))
        self.errores = errores


def _comprobar(errores):
    """Lanza ErrorValidacion si la lista de errores no está vacía."""
    if errores:
        raise ErrorValidacion(errores)


def _siguiente_id(prefijo, ids_existentes, cifras):
    """Calcula el siguiente identificador libre.

    Ejemplo: _siguiente_id("E", ["E01", "E02"], 2) -> "E03"
    Se busca el número más alto y se suma uno. Así el nuevo identificador
    nunca coincide con el de un elemento que ya existe.
    """
    mayor = 0
    for identificador in ids_existentes:
        numero = identificador[len(prefijo) :]
        if identificador.startswith(prefijo) and numero.isdigit():
            mayor = max(mayor, int(numero))
    return prefijo + str(mayor + 1).zfill(cifras)


def _limpiar(texto):
    """Quita los espacios del principio y del final de un texto."""
    return texto.strip() if isinstance(texto, str) else texto


def _mensaje_no_se_puede_escribir(ruta):
    """Mensaje para el usuario cuando un fichero no se puede escribir (por ejemplo, porque está abierto)."""
    return f"No se puede escribir {ruta.name}: ciérralo si está abierto en otro programa."


class ServicioProyecto:
    def __init__(self, catalogo, carpeta_proyectos, funciones_habilitadas=FUNCIONES_HABILITADAS):
        self.catalogo = catalogo
        self.funciones_habilitadas = funciones_habilitadas
        self.carpeta_proyectos = Path(carpeta_proyectos)
        self.proyecto = None  # proyecto abierto (None si no hay ninguno)
        self.ruta = None  # fichero donde se guarda (None si aún no se ha guardado)
        self.modificado = False  # True si hay cambios sin guardar

    def hay_proyecto(self):
        return self.proyecto is not None

    def _marcar_modificado(self):
        self.modificado = True
        self.configuracion = None

    # =========================================================================
    # CU-01 Gestionar proyecto: crear, abrir, guardar y cerrar (RF-01)
    # =========================================================================

    def nuevo_proyecto(self, nombre, calibre_cable):
        """Crea un proyecto. El cuadro principal de domótica (U00) se añade solo, a 0 m."""
        _comprobar(datos_entrada.validar_datos_proyecto(nombre, calibre_cable, self.catalogo))
        self.proyecto = Proyecto(nombre=_limpiar(nombre), calibre_cable=calibre_cable)
        self.ruta = None
        self.modificado = True
        self.configuracion = None

    def modificar_datos_proyecto(self, nombre, calibre_cable):
        if self.proyecto.nombre == _limpiar(nombre) and self.proyecto.calibre_cable == calibre_cable:
            return  # no ha cambiado nada
        _comprobar(datos_entrada.validar_datos_proyecto(nombre, calibre_cable, self.catalogo))
        self.proyecto.nombre = _limpiar(nombre)
        self.proyecto.calibre_cable = calibre_cable
        self._marcar_modificado()

    def abrir_proyecto(self, ruta):
        """Abre un fichero JSON de proyecto.

        Si el fichero no es válido, no se abre y se informa de todos los
        errores encontrados.
        """
        try:
            proyecto = persistencia.abrir_proyecto(ruta)
        except persistencia.ErrorFichero as error:
            raise ErrorValidacion(error.errores) from error
        _comprobar(datos_entrada.validar_proyecto(proyecto, self.catalogo))
        self.proyecto = proyecto
        self.ruta = Path(ruta)
        self.modificado = False
        self.configuracion = None

    def nombre_fichero_propuesto(self):
        """Nombre de fichero que se propone al guardar por primera vez, a partir del nombre del proyecto."""
        return persistencia.nombre_fichero(self.proyecto.nombre)

    def ruta_para(self, nombre_fichero):
        """Ruta del fichero de un proyecto a partir del nombre que escribe el usuario.

        Cada proyecto tiene su propia carpeta dentro de la carpeta de proyectos,
        donde se guardan también su configuración y sus documentos"""
        fichero = persistencia.nombre_fichero(nombre_fichero)
        carpeta = self.carpeta_proyectos / Path(fichero).stem
        return carpeta / fichero

    def guardar_proyecto(self, ruta=None):
        """Guarda el proyecto en la ruta indicada o, si no se indica, en la del fichero abierto.

        Comprobar si el fichero ya existe y pedir confirmación antes de
        sustituirlo le corresponde a la interfaz, antes de llamar aquí.
        """
        if ruta is None:
            ruta = self.ruta
        if ruta is None:
            raise ValueError("Hay que indicar dónde guardar un proyecto nuevo.")
        try:
            persistencia.guardar_proyecto(self.proyecto, ruta)
        except persistencia.ErrorFichero as error:
            raise ErrorValidacion(error.errores) from error
        self.ruta = Path(ruta)
        self.modificado = False
        self.configuracion = None
        return self.ruta

    def cerrar_proyecto(self):
        """Cierra el proyecto. Pedir confirmación si hay cambios sin guardar le corresponde a la interfaz."""
        self.proyecto = None
        self.ruta = None
        self.modificado = False

    def proyectos_guardados(self):
        return persistencia.listar_proyectos(self.carpeta_proyectos)

    # =========================================================================
    # CU-02 Gestionar estancias (RF-02)
    # =========================================================================

    def anadir_estancia(self, nombre):
        _comprobar(datos_entrada.validar_estancia(nombre, self.proyecto))
        ids = [e.id for e in self.proyecto.estancias]
        estancia = Estancia(id=_siguiente_id("E", ids, 2), nombre=_limpiar(nombre))
        self.proyecto.estancias.append(estancia)
        self._marcar_modificado()
        return estancia

    def renombrar_estancia(self, id_estancia, nombre):
        estancia = self.proyecto.buscar_estancia(id_estancia)
        if estancia.nombre == _limpiar(nombre):
            return  # no ha cambiado nada
        _comprobar(datos_entrada.validar_estancia(nombre, self.proyecto, id_estancia))
        estancia.nombre = _limpiar(nombre)
        self._marcar_modificado()

    def eliminar_estancia(self, id_estancia):
        """Elimina la estancia y, si las tuviera, sus cargas."""
        estancia = self.proyecto.buscar_estancia(id_estancia)
        self.proyecto.estancias.remove(estancia)
        self._marcar_modificado()

    # =========================================================================
    # CU-02 Gestionar estancias: ubicaciones de montaje (RF-16)
    # =========================================================================

    def anadir_ubicacion(self, nombre, distancia_m):
        """Añade un cuadro secundario con su distancia aproximada al cuadro principal."""
        _comprobar(datos_entrada.validar_ubicacion(nombre, distancia_m, self.proyecto))
        ids = [u.id for u in self.proyecto.ubicaciones]
        ubicacion = Ubicacion(id=_siguiente_id("U", ids, 2), nombre=_limpiar(nombre), distancia_m=distancia_m)
        self.proyecto.ubicaciones.append(ubicacion)
        self._marcar_modificado()
        return ubicacion

    def modificar_ubicacion(self, id_ubicacion, nombre, distancia_m):
        ubicacion = self.proyecto.buscar_ubicacion(id_ubicacion)
        if ubicacion.nombre == _limpiar(nombre) and ubicacion.distancia_m == distancia_m:
            return
        _comprobar(datos_entrada.validar_ubicacion(nombre, distancia_m, self.proyecto, id_ubicacion))
        ubicacion.nombre = _limpiar(nombre)
        ubicacion.distancia_m = distancia_m
        self._marcar_modificado()

    def eliminar_ubicacion(self, id_ubicacion):
        _comprobar(datos_entrada.validar_borrado_ubicacion(id_ubicacion, self.proyecto))
        ubicacion = self.proyecto.buscar_ubicacion(id_ubicacion)
        self.proyecto.ubicaciones.remove(ubicacion)
        self._marcar_modificado()

    # =========================================================================
    # CU-03 a CU-05 Introducir cargas (RF-03 a RF-05) Añadir, modificar y eleminar
    # =========================================================================

    def funcion_habilitada(self, funcion):
        """True si en este incremento se pueden añadir cargas de esa función."""
        return funcion in self.funciones_habilitadas

    def _comprobar_funcion_habilitada(self, funcion):
        if self.funcion_habilitada(funcion):
            return
        if self.catalogo.existe_funcion(funcion):
            nombre = self.catalogo.nombre_funcion(funcion)
            _comprobar([f"{nombre}: todavía no se puede añadir en esta versión de CHPlanner."])
        _comprobar([f"La función «{funcion}» no existe en el catálogo."])

    def nombre_automatico(self, id_estancia, funcion):
        """Siguiente nombre libre de la secuencia de una función en una estancia.

        Si en el salón ya existen "Luz on/off 1" y "Luz on/off 2", devuelve
        "Luz on/off 3". Cada estancia tiene su propia secuencia. Los motores
        siguen una sola secuencia, sea cual sea el tipo ("Motor 1", "Motor 2"...),
        porque el tipo se guarda aparte.
        """
        estancia = self.proyecto.buscar_estancia(id_estancia)
        prefijo = self.catalogo.prefijo_nombre(funcion)
        usados = []
        for carga in estancia.cargas:
            usados.append(carga.nombre.lower())
        numero = 1
        while f"{prefijo} {numero}".lower() in usados:
            numero += 1
        return f"{prefijo} {numero}"

    def anadir_carga(self, id_estancia, nombre, funcion, tipo, potencia_w, ubicacion):
        """Añade una carga a una estancia. Si el nombre está vacío, se le pone uno automático."""
        self._comprobar_funcion_habilitada(funcion)
        if nombre is None or nombre.strip() == "":
            nombre = self.nombre_automatico(id_estancia, funcion)
        estancia = self.proyecto.buscar_estancia(id_estancia)
        _comprobar(
            datos_entrada.validar_carga(
                nombre, funcion, tipo, potencia_w, ubicacion, estancia, self.proyecto, self.catalogo
            )
        )
        ids = [c.id for c in self.proyecto.todas_las_cargas()]
        carga = Carga(
            id=_siguiente_id("C", ids, 3),
            nombre=_limpiar(nombre),
            funcion=funcion,
            tipo=tipo,
            potencia_w=potencia_w,
            ubicacion=ubicacion,
        )
        estancia.cargas.append(carga)
        self._marcar_modificado()
        return carga

    def anadir_varias_cargas(self, id_estancia, cantidad, funcion, tipo, potencia_w, ubicacion):
        """Añade varias cargas iguales con nombres automáticos: "Luz on/off 1", "Luz on/off 2"...

        Antes de añadir ninguna se validan la cantidad y los datos comunes, así
        que se añaden todas o ninguna.
        """
        self._comprobar_funcion_habilitada(funcion)
        _comprobar(datos_entrada.validar_cantidad(cantidad))
        estancia = self.proyecto.buscar_estancia(id_estancia)
        primer_nombre = self.nombre_automatico(id_estancia, funcion)
        _comprobar(
            datos_entrada.validar_carga(
                primer_nombre, funcion, tipo, potencia_w, ubicacion, estancia, self.proyecto, self.catalogo
            )
        )
        nuevas = []
        for _ in range(cantidad):
            nuevas.append(self.anadir_carga(id_estancia, "", funcion, tipo, potencia_w, ubicacion))
        return nuevas

    def modificar_carga(self, id_carga, nombre, tipo, potencia_w, ubicacion):
        """Cambia los datos de una carga. La función no se cambia: para eso se elimina y se añade otra."""
        carga, estancia = self.proyecto.buscar_carga(id_carga)
        sin_cambios = (
            carga.nombre == _limpiar(nombre)
            and carga.tipo == tipo
            and carga.potencia_w == potencia_w
            and carga.ubicacion == ubicacion
        )
        if sin_cambios:
            return
        _comprobar(
            datos_entrada.validar_carga(
                nombre, carga.funcion, tipo, potencia_w, ubicacion, estancia, self.proyecto, self.catalogo, id_carga
            )
        )
        carga.nombre = _limpiar(nombre)
        carga.tipo = tipo
        carga.potencia_w = potencia_w
        carga.ubicacion = ubicacion
        self._marcar_modificado()

    def eliminar_carga(self, id_carga):
        carga, estancia = self.proyecto.buscar_carga(id_carga)
        estancia.cargas.remove(carga)
        self._marcar_modificado()

    # =========================================================================
    # CU-06 Calcular configuración (RF-06 a RF-12)
    # =========================================================================

    def calcular_configuracion(self):
        """Valida el proyecto (CU-07) y, si es correcto, ejecuta el motor de reglas.

        Si falta algún dato o no es válido, lanza ErrorValidacion y no se
        calcula nada. Si los datos son correctos, la configuración se guarda
        aunque tenga errores, para que la pantalla de resultados pueda explicar
        qué regla no se cumple
        """
        errores = datos_entrada.validar_proyecto(self.proyecto, self.catalogo)
        if not self.proyecto.todas_las_cargas():
            errores.append("El proyecto no tiene cargas. Añade al menos una carga en el paso 3.")
        _comprobar(errores)
        self.configuracion = calculo_configuracion.calcular(self.proyecto, self.catalogo)
        return self.configuracion

    def _ruta_proyecto(self):
        """Fichero del proyecto o, si aún no se ha guardado, el que tendría con su nombre."""
        if self.ruta is not None:
            return self.ruta
        return self.ruta_para(self.proyecto.nombre)

    def ruta_configuracion(self):
        """Fichero donde se exporta la configuración: junto al proyecto, con el sufijo _configuracion."""
        ruta_proyecto = self._ruta_proyecto()
        return ruta_proyecto.with_name(ruta_proyecto.stem + "_configuracion.json")

    def exportar_configuracion(self):
        """Guarda la configuración calculada en JSON, la entrada de los generadores de documentos."""
        return persistencia.guardar_configuracion(self.configuracion, self.ruta_configuracion())

    # =========================================================================
    # CU-08 Generar listado de materiales (RF-13) y CU-09 Generar documentación de conexionado (RF-14)
    # =========================================================================

    def ruta_listado(self):
        """PDF del listado, en la carpeta documentacion del proyecto: documentacion/casa_listado_materiales.pdf."""
        return self._ruta_documento("_listado_materiales.pdf")

    def ruta_conexionado(self):
        """PDF del conexionado, en la carpeta documentacion del proyecto: documentacion/casa_conexionado.pdf."""
        return self._ruta_documento("_conexionado.pdf")

    def generar_listado(self):
        """Exporta la configuración y genera el PDF del listado. Luego devuelve su ruta.

        Si la configuración no es válida o el PDF no se puede escribir (por
        ejemplo, porque está abierto en el visor), lanza ErrorValidacion.
        """
        ruta_pdf = self.ruta_listado()
        try:
            ruta_configuracion = self.exportar_configuracion()
            return listado_materiales.generar_listado(ruta_configuracion, ruta_pdf, self.catalogo)
        except ErrorDocumento as error:
            raise ErrorValidacion([str(error)]) from error
        except OSError as error:
            raise ErrorValidacion([_mensaje_no_se_puede_escribir(ruta_pdf)]) from error

    def generar_conexionado(self):
        """Exporta la configuración y genera el PDF del conexionado; devuelve su ruta.

        Si la configuración no es válida o el PDF no se puede escribir (por
        ejemplo, porque está abierto en el visor), lanza ErrorValidacion.
        """
        ruta_pdf = self.ruta_conexionado()
        try:
            ruta_configuracion = self.exportar_configuracion()
            return conexionado.generar_conexionado(ruta_configuracion, ruta_pdf, self.catalogo)
        except ErrorDocumento as error:
            raise ErrorValidacion([str(error)]) from error
        except OSError as error:
            raise ErrorValidacion([_mensaje_no_se_puede_escribir(ruta_pdf)]) from error

    def _ruta_documento(self, sufijo):
        """Fichero de un documento: en la carpeta documentacion del proyecto, con su nombre y el sufijo."""
        ruta_proyecto = self._ruta_proyecto()
        return ruta_proyecto.parent / "documentacion" / (ruta_proyecto.stem + sufijo)
