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

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from pathlib import Path

from chplanner import persistencia
from chplanner.dominio.modelo import Estancia, Proyecto, Ubicacion
from chplanner.validacion import datos_entrada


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


class ServicioProyecto:
    def __init__(self, catalogo, carpeta_proyectos):
        self.catalogo = catalogo
        self.carpeta_proyectos = Path(carpeta_proyectos)
        self.proyecto = None  # proyecto abierto (None si no hay ninguno)
        self.ruta = None  # fichero donde se guarda (None si aún no se ha guardado)
        self.modificado = False  # True si hay cambios sin guardar

    def hay_proyecto(self):
        return self.proyecto is not None

    def _marcar_modificado(self):
        self.modificado = True

    # =========================================================================
    # CU-01 Gestionar proyecto: crear, abrir, guardar y cerrar (RF-01)
    # =========================================================================

    def nuevo_proyecto(self, nombre, calibre_cable):
        """Crea un proyecto. El cuadro principal de domótica (U00) se añade solo, a 0 m."""
        _comprobar(datos_entrada.validar_datos_proyecto(nombre, calibre_cable, self.catalogo))
        self.proyecto = Proyecto(nombre=_limpiar(nombre), calibre_cable=calibre_cable)
        self.ruta = None
        self.modificado = True

    def modificar_datos_proyecto(self, nombre, calibre_cable):
        if self.proyecto.nombre == _limpiar(nombre) and self.proyecto.calibre_cable == calibre_cable:
            return  # no ha cambiado nada
        _comprobar(datos_entrada.validar_datos_proyecto(nombre, calibre_cable, self.catalogo))
        self.proyecto.nombre = _limpiar(nombre)
        self.proyecto.calibre_cable = calibre_cable
        self._marcar_modificado()

    def abrir_proyecto(self, ruta):
        """Abre un fichero JSON (flujo alternativo A1).

        Si el fichero no es válido, no se abre y se informa de todos los
        errores encontrados (flujo alternativo A2).
        """
        try:
            proyecto = persistencia.abrir_proyecto(ruta)
        except persistencia.ErrorFichero as error:
            raise ErrorValidacion(error.errores) from error
        _comprobar(datos_entrada.validar_proyecto(proyecto, self.catalogo))
        self.proyecto = proyecto
        self.ruta = Path(ruta)
        self.modificado = False

    def nombre_fichero_propuesto(self):
        """Nombre de fichero que se propone al guardar por primera vez, a partir del nombre del proyecto."""
        return persistencia.nombre_fichero(self.proyecto.nombre)

    def ruta_para(self, nombre_fichero):
        """Ruta dentro de la carpeta de proyectos para el nombre que escribe el usuario."""
        return self.carpeta_proyectos / persistencia.nombre_fichero(nombre_fichero)

    def guardar_proyecto(self, ruta=None):
        """Guarda el proyecto en la ruta indicada o, si no se indica, en la del fichero abierto.

        Comprobar si el fichero ya existe y pedir confirmación (flujo
        alternativo A3) le corresponde a la interfaz, antes de llamar aquí.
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
        return self.ruta

    def cerrar_proyecto(self):
        """Cierra el proyecto. Pedir confirmación si hay cambios (A4) le corresponde a la interfaz."""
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
