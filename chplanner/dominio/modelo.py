"""Modelo de datos de los requisitos de la vivienda (apartado 6.2.1 de la memoria).

Este módulo solo describe los datos. No sabe nada de la interfaz ni de los
ficheros: así se puede usar igual desde las pantallas, desde las pruebas o,
más adelante, desde el motor de reglas.

Cada clase tiene dos métodos para pasar de objeto a diccionario y al revés.
El diccionario tiene exactamente la forma del fichero JSON de requisitos.

La estructura se diseñó completa desde el principio (apartado 4.3), aunque las
cargas y las ubicaciones secundarias no se introducen hasta los incrementos 2 a 4.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from dataclasses import dataclass, field

VERSION_ESQUEMA = "1.0"

# El cuadro principal de domótica es la ubicación por defecto de todos los
# módulos. Siempre existe, está a 0 m y no se puede borrar (RF-16).
ID_CUADRO_PRINCIPAL = "U00"
NOMBRE_CUADRO_PRINCIPAL = "Cuadro principal de domótica"

FUNCION_MOTOR = "motor"


def nombre_campo_tipo(funcion):
    """Devuelve el nombre del campo con el que se guarda el tipo de carga en el JSON.

    En los motores se guarda como "tipo_motor" y en la iluminación como
    "tipo_luminaria".
    """
    if funcion == FUNCION_MOTOR:
        return "tipo_motor"
    return "tipo_luminaria"


@dataclass
class Ubicacion:
    """Lugar donde se montan módulos: el cuadro de domótica o un cuadro auxiliar."""

    id: str
    nombre: str
    distancia_m: float = 0

    def es_cuadro_principal(self):
        return self.id == ID_CUADRO_PRINCIPAL

    def a_diccionario(self):
        return {"id": self.id, "nombre": self.nombre, "distancia_m": self.distancia_m}

    @staticmethod
    def desde_diccionario(datos):
        return Ubicacion(
            id=datos.get("id", ""),
            nombre=datos.get("nombre", ""),
            distancia_m=datos.get("distancia_m", 0),
        )


@dataclass
class Carga:
    """Un circuito de iluminación o un motor que hay que controlar.

    - funcion: "iluminacion_no_regulable", "iluminacion_regulable" o "motor".
    - tipo: tipo de luminaria ("led" o "incandescente") o elemento que mueve
      el motor ("persiana" o "estor").
    - potencia_w: potencia total del circuito en vatios. En los motores es None,
      porque su consumo no se tiene en cuenta (regla RD-06).
    - ubicacion: id de la ubicación donde irá el módulo que controla la carga.
    """

    id: str
    nombre: str
    funcion: str
    tipo: str
    potencia_w: float | None = None
    ubicacion: str = ID_CUADRO_PRINCIPAL

    def es_motor(self):
        return self.funcion == FUNCION_MOTOR

    def a_diccionario(self):
        datos = {
            "id": self.id,
            "nombre": self.nombre,
            "funcion": self.funcion,
            nombre_campo_tipo(self.funcion): self.tipo,
        }
        # La potencia solo se guarda si la carga la tiene (los motores no).
        if self.potencia_w is not None:
            datos["potencia_w"] = self.potencia_w
        datos["ubicacion"] = self.ubicacion
        return datos

    @staticmethod
    def desde_diccionario(datos):
        funcion = datos.get("funcion", "")
        return Carga(
            id=datos.get("id", ""),
            nombre=datos.get("nombre", ""),
            funcion=funcion,
            tipo=datos.get(nombre_campo_tipo(funcion), ""),
            potencia_w=datos.get("potencia_w"),
            ubicacion=datos.get("ubicacion", ID_CUADRO_PRINCIPAL),
        )


@dataclass
class Estancia:
    """Una habitación o zona de la vivienda con sus cargas."""

    id: str
    nombre: str
    cargas: list[Carga] = field(default_factory=list)

    def cargas_de_funcion(self, funcion):
        """Cargas de la estancia que son de una función, en el orden en que se añadieron."""
        resultado = []
        for carga in self.cargas:
            if carga.funcion == funcion:
                resultado.append(carga)
        return resultado


    def a_diccionario(self):
        cargas = []
        for carga in self.cargas:
            cargas.append(carga.a_diccionario())
        return {"id": self.id, "nombre": self.nombre, "cargas": cargas}

    @staticmethod
    def desde_diccionario(datos):
        cargas = []
        for datos_carga in datos.get("cargas", []):
            cargas.append(Carga.desde_diccionario(datos_carga))
        return Estancia(id=datos.get("id", ""), nombre=datos.get("nombre", ""), cargas=cargas)


def crear_cuadro_principal():
    return Ubicacion(id=ID_CUADRO_PRINCIPAL, nombre=NOMBRE_CUADRO_PRINCIPAL, distancia_m=0)


@dataclass
class Proyecto:
    """Requisitos completos de una vivienda: es lo que se guarda en el fichero JSON.

    Al crear un proyecto se añade el cuadro principal de domótica (U00) a 0 m.
    """

    nombre: str
    calibre_cable: str = "18AWG"
    version_esquema: str = VERSION_ESQUEMA
    ubicaciones: list[Ubicacion] = field(default_factory=lambda: [crear_cuadro_principal()])
    estancias: list[Estancia] = field(default_factory=list)

    # --- Búsquedas sencillas -------------------------------------------------

    def buscar_estancia(self, id_estancia):
        for estancia in self.estancias:
            if estancia.id == id_estancia:
                return estancia
        return None

    def buscar_ubicacion(self, id_ubicacion):
        for ubicacion in self.ubicaciones:
            if ubicacion.id == id_ubicacion:
                return ubicacion
        return None

    def buscar_carga(self, id_carga):
        """Devuelve la carga y la estancia que la contiene, o (None, None)."""
        for estancia in self.estancias:
            for carga in estancia.cargas:
                if carga.id == id_carga:
                    return carga, estancia
        return None, None

    def todas_las_cargas(self):
        cargas = []
        for estancia in self.estancias:
            cargas.extend(estancia.cargas)
        return cargas

    
    def cargas_con_estancia(self):
        """Lista de pares (carga, estancia), en el orden en que se introdujeron."""
        pares = []
        for estancia in self.estancias:
            for carga in estancia.cargas:
                pares.append((carga, estancia))
        return pares


    # --- Conversión a JSON ---------------------------------------------------

    def a_diccionario(self):
        ubicaciones = []
        for ubicacion in self.ubicaciones:
            ubicaciones.append(ubicacion.a_diccionario())
        estancias = []
        for estancia in self.estancias:
            estancias.append(estancia.a_diccionario())
        return {
            "proyecto": {
                "nombre": self.nombre,
                "version_esquema": self.version_esquema,
                "calibre_cable": self.calibre_cable,
            },
            "ubicaciones": ubicaciones,
            "estancias": estancias,
        }

    @staticmethod
    def desde_diccionario(datos):
        """Crea un proyecto a partir del contenido de un fichero JSON.

        No comprueba si los datos son correctos: de eso se encarga el módulo
        validacion/datos_entrada.py, que se llama justo después al abrir un fichero.
        """
        cabecera = datos.get("proyecto", {})
        ubicaciones = []
        for datos_ubicacion in datos.get("ubicaciones", []):
            ubicaciones.append(Ubicacion.desde_diccionario(datos_ubicacion))
        estancias = []
        for datos_estancia in datos.get("estancias", []):
            estancias.append(Estancia.desde_diccionario(datos_estancia))
        return Proyecto(
            nombre=cabecera.get("nombre", ""),
            calibre_cable=cabecera.get("calibre_cable", "18AWG"),
            version_esquema=cabecera.get("version_esquema", ""),
            ubicaciones=ubicaciones,
            estancias=estancias,
        )
