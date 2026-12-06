"""Pruebas del motor de reglas (chplanner/motor_reglas/).

Al menos un caso por regla y los límites de las reglas con umbrales.
Cada prueba indica en su nombre o en su docstring la regla que comprueba.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import math

import pytest

from chplanner.dominio.configuracion import ModuloAsignado
from chplanner.dominio.modelo import Carga, Estancia, Proyecto, Ubicacion
from chplanner.motor_reglas import calculo_configuracion
from chplanner.motor_reglas.reglas_cresnet import distribuir_modulos, longitud_maxima_m, potencia_util_w
from chplanner.motor_reglas.reglas_modulos import asignar_cargas
from chplanner.motor_reglas.reglas_procesador import contar_recursos_requeridos, seleccionar_procesador

# ----- Funciones auxiliares para las pruebas ------------


def crear_proyecto(cargas):
    """Proyecto con el cuadro principal (U00), un cuadro en el garaje (U01) y las cargas dadas en el Salón."""
    proyecto = Proyecto(nombre="Prueba")
    proyecto.ubicaciones.append(Ubicacion(id="U01", nombre="Cuadro garaje", distancia_m=35))
    proyecto.estancias.append(Estancia(id="E01", nombre="Salón", cargas=cargas))
    return proyecto


def luces_no_regulables(cantidad, potencia=20, ubicacion="U00", primer_numero=1):
    """Lista de luces on/off LED iguales, con ids consecutivos."""
    resultado = []
    for numero in range(primer_numero, primer_numero + cantidad):
        resultado.append(
            Carga(f"C{numero:03d}", f"Luz on/off {numero}", "iluminacion_no_regulable", "led", potencia, ubicacion)
        )
    return resultado


def luces_regulables(potencias, tipo="incandescente", ubicacion="U00"):
    """Luces regulables con las potencias dadas, en ese orden y con ids consecutivos."""
    resultado = []
    for potencia in potencias:
        numero = len(resultado) + 1
        nombre = f"Luz regulable {numero}"
        resultado.append(Carga(f"C{numero:03d}", nombre, "iluminacion_regulable", tipo, potencia, ubicacion))
    return resultado


def motores(cantidad, tipo="persiana", ubicacion="U00", primer_numero=1):
    """Lista de motores iguales (sin potencia), con ids consecutivos."""
    resultado = []
    for numero in range(primer_numero, primer_numero + cantidad):
        resultado.append(Carga(f"C{numero:03d}", f"Motor {numero}", "motor", tipo, None, ubicacion))
    return resultado


# --- Reglas de módulos (RD) ------------------------------------------------------


def test_las_cargas_llenan_un_modulo_antes_de_usar_otro(catalogo):
    """RD-03 y algoritmo de primer ajuste: 9 luces ocupan un DIN-8SW8-I completo y un canal de otro."""
    modulos, incidencias = asignar_cargas(crear_proyecto(luces_no_regulables(9)), catalogo)
    assert incidencias == []
    assert [(m.id, m.modelo, len(m.canales)) for m in modulos] == [("M01", "DIN-8SW8-I", 8), ("M02", "DIN-8SW8-I", 1)]
    assert [c.canal for c in modulos[0].canales] == [1, 2, 3, 4, 5, 6, 7, 8]
    assert modulos[0].canales[0].nombre_carga == "Luz on/off 1"


def test_cada_ubicacion_y_cada_funcion_tienen_sus_propios_modulos(catalogo):
    """RD-01 y RD-02: las cargas de otra ubicación o de otra función no comparten módulo."""
    cargas = luces_no_regulables(2) + luces_no_regulables(1, ubicacion="U01", primer_numero=3)
    cargas.append(Carga("C004", "Motor 1", "motor", "persiana", None, "U00"))
    modulos, incidencias = asignar_cargas(crear_proyecto(cargas), catalogo)
    assert incidencias == []
    assert [(m.modelo, m.ubicacion, len(m.canales)) for m in modulos] == [
        ("DIN-8SW8-I", "U00", 2),
        ("DIN-2MC2", "U00", 1),
        ("DIN-8SW8-I", "U01", 1),
    ]


def test_los_motores_van_de_dos_en_dos_a_modulos_din_2mc2(catalogo):
    """RD-01 y RD-03 con motores: 5 motores (persianas y estores) ocupan 3 DIN-2MC2 de 2 canales.

    Los motores no llevan potencia: el DIN-2MC2 no tiene límites de potencia en el catálogo.
    """
    cargas = motores(3) + motores(2, tipo="estor", primer_numero=4)
    modulos, incidencias = asignar_cargas(crear_proyecto(cargas), catalogo)
    assert incidencias == []
    assert [(m.modelo, [c.id_carga for c in m.canales]) for m in modulos] == [
        ("DIN-2MC2", ["C001", "C002"]),
        ("DIN-2MC2", ["C003", "C004"]),
        ("DIN-2MC2", ["C005"]),
    ]
    assert modulos[1].canales[1].tipo == "estor"


@pytest.mark.parametrize(
    "potencia, asignada",
    [
        pytest.param(2300, True, id="justo-en-el-maximo"),
        pytest.param(2301, False, id="un-vatio-por-encima"),
    ],
)
def test_potencia_maxima_por_canal(catalogo, potencia, asignada):
    """RD-04: cada canal del DIN-8SW8-I admite como máximo 2300 W."""
    proyecto = crear_proyecto(luces_no_regulables(1, potencia=potencia))
    modulos, incidencias = asignar_cargas(proyecto, catalogo)
    if asignada:
        assert len(modulos) == 1 and incidencias == []
    else:
        assert modulos == []
        assert [i.regla for i in incidencias] == ["RD-04"]
        assert "Luz on/off 1" in incidencias[0].mensaje and "Salón" in incidencias[0].mensaje


def test_limites_del_modulo_regulable(catalogo):
    """RD-05 y RD-06 con el DIN-1DIMU4: mínimo por canal y máximo por módulo."""
    cargas = [
        Carga("C001", "Luz regulable 1", "iluminacion_regulable", "led", 40, "U00"),  # por debajo de 50 W
        Carga("C002", "Luz regulable 2", "iluminacion_regulable", "incandescente", 1000, "U00"),
        Carga("C003", "Luz regulable 3", "iluminacion_regulable", "incandescente", 1000, "U00"),
        Carga("C004", "Luz regulable 4", "iluminacion_regulable", "incandescente", 1000, "U00"),
    ]
    modulos, incidencias = asignar_cargas(crear_proyecto(cargas), catalogo)
    assert [i.regla for i in incidencias] == ["RD-05"]
    # 1000 + 1000 = 2000 W caben en un módulo de 2300 W; la tercera ya no, y va a otro módulo
    assert [[c.id_carga for c in m.canales] for m in modulos] == [["C002", "C003"], ["C004"]]


def test_primero_las_cargas_de_mas_potencia(catalogo):
    """Primer ajuste decreciente con el DIN-1DIMU4 (2300 W por módulo): 2 módulos en lugar de 3.

    En el orden de entrada (250, 600, 900, 750, 900, 1150 W), el primer ajuste usaría 3 módulos,
    porque el 1150 ya no cabría en ninguno. Ordenadas de mayor a menor caben en 2.
    """
    cargas = luces_regulables([250, 600, 900, 750, 900, 1150])
    modulos, incidencias = asignar_cargas(crear_proyecto(cargas), catalogo)
    assert incidencias == []
    assert [[c.potencia_w for c in m.canales] for m in modulos] == [[1150, 900, 250], [900, 750, 600]]
    assert [m.potencia_total_w() for m in modulos] == [2300, 2250]


def test_con_la_misma_potencia_se_mantiene_el_orden_de_entrada(catalogo):
    """La ordenación es estable: con potencias iguales, las cargas siguen en el orden en que se introdujeron."""
    cargas = luces_no_regulables(3, potencia=20) + luces_no_regulables(1, potencia=60, primer_numero=4)
    modulos, _ = asignar_cargas(crear_proyecto(cargas), catalogo)
    assert [c.id_carga for c in modulos[0].canales] == ["C004", "C001", "C002", "C003"]


# --- Red Cresnet (RC) ---------------------------------------------------------------

# ------- Funciones auxiliares para pruebas reparto modulos y subredes  -----------


def proyecto_con_cuadros(*distancias):
    """Proyecto con el cuadro principal y un cuadro secundario por cada distancia: U01, U02..."""
    proyecto = Proyecto(nombre="Prueba")  # calibre 18AWG
    for numero, distancia in enumerate(distancias, start=1):
        proyecto.ubicaciones.append(Ubicacion(id=f"U{numero:02d}", nombre=f"Cuadro {numero}", distancia_m=distancia))
    return proyecto


def modulos(cantidad, ubicacion="U00", regulables=False, primer_numero=1):
    """Módulos sin cargas, como los que devuelve asignar_cargas: DIN-8SW8-I (5,4 W) o DIN-1DIMU4 (0,6 W)."""
    modelo, consumo = ("DIN-1DIMU4", 0.6) if regulables else ("DIN-8SW8-I", 5.4)
    resultado = []
    for numero in range(primer_numero, primer_numero + cantidad):
        resultado.append(ModuloAsignado(f"M{numero:02d}", modelo, "", ubicacion, "", 4, consumo))
    return resultado


def reparto(bridges):
    """Resumen de la distribución: (bridge, subred, número de módulos) de cada subred."""
    resultado = []
    for bridge in bridges:
        for subred in bridge.subredes:
            resultado.append((bridge.id, subred.numero, len(subred.modulos())))
    return resultado


# ---------------------------------


@pytest.mark.parametrize(
    "calibre, esperada_m",
    [
        pytest.param("18AWG", 70.56, id="18AWG"),
        pytest.param("12AWG", 264.58, id="12AWG"),
    ],
)
def test_longitud_maxima_de_una_subred(catalogo, calibre, esperada_m):
    """RC-05: 12 dispositivos de 2,4 W (28,8 W). Con cable más grueso (menor R), la subred puede ser más larga."""
    resistencia = catalogo.resistencia_cable(calibre)
    longitud = longitud_maxima_m(28.8, resistencia, catalogo.parametros_cresnet())
    assert longitud == pytest.approx(esperada_m, abs=0.01)


def test_una_subred_sin_consumo_no_tiene_limite_de_longitud(catalogo):
    assert longitud_maxima_m(0, 6, catalogo.parametros_cresnet()) == math.inf


def test_potencia_util_de_la_fuente(catalogo):
    """RC-03: la DIN-PWS60 de 60 W se usa como máximo hasta 54 W (margen del 10 %)."""
    assert potencia_util_w(catalogo.fuente()) == 54


def test_una_subred_admite_como_maximo_20_dispositivos(catalogo):
    """RC-01: con módulos de poco consumo, el límite es el número de dispositivos."""
    bridges, _, incidencias = distribuir_modulos(modulos(21, regulables=True), proyecto_con_cuadros(), catalogo)
    assert incidencias == []
    assert reparto(bridges) == [("B01", 1, 20), ("B01", 2, 1)]


def test_cada_subred_consume_como_maximo_54_w_y_cada_bridge_tiene_dos_subredes(catalogo):
    """RC-03 y RC-02: 10 módulos de 5,4 W son justo 54 W; la tercera subred necesita otro bridge."""
    bridges, _, incidencias = distribuir_modulos(modulos(21), proyecto_con_cuadros(), catalogo)
    assert incidencias == []
    assert reparto(bridges) == [("B01", 1, 10), ("B01", 2, 10), ("B02", 1, 1)]


@pytest.mark.parametrize(
    "distancia, subred",
    [
        pytest.param(35, 1, id="cabe-en-la-subred-1"),
        pytest.param(50, 2, id="pasa-a-la-subred-2"),
    ],
)
def test_la_longitud_maxima_depende_del_consumo_de_toda_la_subred(catalogo, distancia, subred):
    """RC-05 y RC-06: con 9 módulos en el cuadro principal, la subred 1 llegaría a 54 W y su máximo sería 37,6 m.

    Un módulo en un cuadro a 35 m cabe en ella a 50 m tiene que ir a la subred 2 donde está solo (máximo 376 m).
    """
    lista = modulos(9) + modulos(1, ubicacion="U01", primer_numero=10)
    _, _, incidencias = distribuir_modulos(lista, proyecto_con_cuadros(distancia), catalogo)
    assert all(i.nivel == "aviso" for i in incidencias)  # a 35 m salta el aviso del 80 %, pero no hay errores
    assert (lista[-1].bridge, lista[-1].subred) == ("B01", subred)


def test_la_suma_de_cables_de_una_subred_no_supera_457_m(catalogo):
    """RC-04: dos cuadros a 300 m y 200 m no caben en la misma subred (500 m), aunque consuman poco."""
    lista = modulos(1, regulables=True) + modulos(1, "U01", True, 2) + modulos(1, "U02", True, 3)
    _, _, incidencias = distribuir_modulos(lista, proyecto_con_cuadros(300, 200), catalogo)
    assert incidencias == []
    assert [(m.ubicacion, m.subred) for m in lista] == [("U00", 1), ("U01", 1), ("U02", 2)]


def test_un_cuadro_demasiado_lejano_lleva_su_propio_bridge(catalogo):
    """RC-07: a 400 m, ni solo en una subred (máximo 376 m con 5,4 W) llega el cable: el bridge va en su cuadro."""
    lista = modulos(1) + modulos(1, ubicacion="U01", primer_numero=2)
    bridges, _, incidencias = distribuir_modulos(lista, proyecto_con_cuadros(400), catalogo)
    assert incidencias == []
    remoto = bridges[1]
    assert (remoto.id, remoto.ubicacion) == ("B02", "U01")
    assert remoto.subredes[0].cuadros[0].distancia_m == 0  # el bridge está en el mismo cuadro


def test_los_cuadros_alcanzables_comparten_un_bridge_en_el_cuadro_principal(catalogo):
    """Sin módulos en el cuadro principal, cuatro cuadros a 100 m caben en un bridge nuevo allí, y el quinto
    pasa a la subred 2 porque superaría los 457 m de longitud agregada (RC-04). Con cable 12AWG, la longitud
    máxima por consumo (RC-05) no llega a limitar antes."""
    proyecto = proyecto_con_cuadros(100, 100, 100, 100, 100)
    proyecto.calibre_cable = "12AWG"
    lista = []
    for numero in range(1, 6):
        lista += modulos(1, ubicacion=f"U{numero:02d}", primer_numero=numero)
    bridges, _, incidencias = distribuir_modulos(lista, proyecto, catalogo)
    assert incidencias == []
    assert [(bridge.id, bridge.ubicacion) for bridge in bridges] == [("B01", "U00")]
    assert reparto(bridges) == [("B01", 1, 4), ("B01", 2, 1)]


def test_un_cuadro_secundario_va_entero_a_una_subred(catalogo):
    """Con 6 módulos en el cuadro principal, los 8 de un cuadro a 30 m no caben todos en la subred 1 (54 W),
    así que van juntos a la subred 2 en lugar de repartirse entre las dos."""
    lista = modulos(6) + modulos(8, ubicacion="U01", primer_numero=7)
    bridges, _, incidencias = distribuir_modulos(lista, proyecto_con_cuadros(30), catalogo)
    assert incidencias == []
    assert reparto(bridges) == [("B01", 1, 6), ("B01", 2, 8)]


def test_un_cuadro_que_no_cabe_entero_lleva_su_propio_bridge(catalogo):
    """Los 11 módulos de un cuadro a 30 m consumen 59,4 W: no caben juntos en ninguna subred desde el cuadro
    principal, así que el cuadro recibe su propio bridge (RC-07), con sus módulos en sus dos subredes."""
    lista = modulos(2) + modulos(11, ubicacion="U01", primer_numero=3)
    bridges, _, incidencias = distribuir_modulos(lista, proyecto_con_cuadros(30), catalogo)
    assert incidencias == []
    assert [(bridge.id, bridge.ubicacion) for bridge in bridges] == [("B01", "U00"), ("B02", "U01")]
    assert reparto(bridges) == [("B01", 1, 2), ("B02", 1, 10), ("B02", 2, 1)]


@pytest.mark.parametrize(
    "lista, distancias, subredes_por_fuente",
    [
        pytest.param(modulos(21, regulables=True), (), [[1, 2]], id="una-fuente-para-las-dos-subredes"),
        pytest.param(modulos(20), (), [[1], [2]], id="108-w-no-caben-en-una-fuente"),
        pytest.param(
            modulos(9) + modulos(1, ubicacion="U01", primer_numero=10), (50,), [[1], [2]], id="no-llega-a-50-m"
        ),
    ],
)
def test_una_fuente_alimenta_las_dos_subredes_solo_si_cumple_consumo_y_longitud(
    catalogo, lista, distancias, subredes_por_fuente
):
    """RC-03: 21 reguladores consumen 12,6 W y caben en una fuente. 20 relés suman 108 W: una por subred.

    Con 9 relés en el cuadro principal y uno a 50 m, las dos subredes suman 54 W, que caben en la fuente,
    pero con 54 W la longitud máxima es 37,6 m y el cuadro está a 50 m: cada subred lleva su fuente.
    """
    bridges, fuentes, _ = distribuir_modulos(lista, proyecto_con_cuadros(*distancias), catalogo)
    assert [f.subredes for f in fuentes] == subredes_por_fuente
    assert all(subred.fuente is not None for subred in bridges[0].subredes)


@pytest.mark.parametrize(
    "distancia, avisa",
    [
        pytest.param(30, False, id="30-m-es-el-80-por-ciento"),
        pytest.param(31, True, id="31-m-pasa-del-80-por-ciento"),
    ],
)
def test_aviso_cuando_una_subred_pasa_del_80_por_ciento_de_su_longitud(catalogo, distancia, avisa):
    """RC-05 de CU-06: 10 relés (54 W) tienen un máximo de 37,6 m; el 80 % son 30,1 m."""
    lista = modulos(9) + modulos(1, ubicacion="U01", primer_numero=10)
    _, _, incidencias = distribuir_modulos(lista, proyecto_con_cuadros(distancia), catalogo)
    assert [i.regla for i in incidencias] == (["RC-05"] if avisa else [])
    if avisa:
        assert incidencias[0].nivel == "aviso"


# --- Procesador (RS) ---------------------------------------------------------------


def test_recursos_requeridos_cuenta_estancias_cargas_por_categoria_y_bridges(catalogo):
    """RS-01: los motores cuentan en persianas y cortinas; las luces, regulables o no, en cargas de iluminación."""
    cargas = luces_no_regulables(2)
    cargas.append(Carga("C003", "Luz regulable 1", "iluminacion_regulable", "led", 100, "U00"))
    cargas.append(Carga("C004", "Motor 1", "motor", "persiana", None, "U00"))
    proyecto = crear_proyecto(cargas)
    recursos_requeridos = contar_recursos_requeridos(proyecto, 1, catalogo)
    assert recursos_requeridos == {"estancias": 1, "cargas_iluminacion": 3, "persianas_cortinas": 1, "bridges": 1}


@pytest.mark.parametrize(
    "luces, procesador",
    [
        pytest.param(200, "MC4-R", id="200-luces-caben-en-el-mas-pequeno"),
        pytest.param(201, "DIN-AP4-R", id="201-luces-necesitan-el-siguiente"),
        pytest.param(301, "CP4-R", id="301-luces-necesitan-el-mayor"),
    ],
)
def test_se_elige_el_procesador_mas_pequeno_que_cumple_los_limites(catalogo, luces, procesador):
    """RS-02: límites de cargas de iluminación de 200 (MC4-R), 300 (DIN-AP4-R) y 500 (CP4-R)."""
    proyecto = crear_proyecto(luces_no_regulables(luces))
    modelo, _, limites, incidencias = seleccionar_procesador(proyecto, 1, catalogo)
    assert (modelo, incidencias) == (procesador, [])
    assert limites["cargas_iluminacion"] >= luces


@pytest.mark.parametrize(
    "numero_motores, procesador",
    [
        pytest.param(50, "MC4-R", id="50-motores-caben-en-el-mas-pequeno"),
        pytest.param(51, "CP4-R", id="51-motores-necesitan-el-mayor"),
        pytest.param(101, None, id="101-motores-no-caben-en-ninguno"),
    ],
)
def test_limite_de_persianas_y_cortinas(catalogo, numero_motores, procesador):
    """RS-02 y RS-03: el MC4-R y el DIN-AP4-R admiten 50 persianas y cortinas, y el CP4-R, 100."""
    proyecto = crear_proyecto(motores(numero_motores))
    modelo, _, _, incidencias = seleccionar_procesador(proyecto, 1, catalogo)
    assert modelo == procesador
    if procesador is None:
        assert [i.regla for i in incidencias] == ["RS-03"]
        assert "persianas y cortinas: 101 (máximo 100)" in incidencias[0].mensaje


def test_ningun_procesador_basta_con_15_bridges(catalogo):
    """RS-03: todos los procesadores admiten como máximo 14 bridges."""
    modelo, _, _, incidencias = seleccionar_procesador(crear_proyecto([]), 15, catalogo)
    assert modelo is None
    assert [i.regla for i in incidencias] == ["RS-03"]
    assert "bridges cableados: 15 (máximo 14)" in incidencias[0].mensaje


# --- Cálculo completo ----------------------------------------------------------


def test_calculo_completo_de_una_vivienda(catalogo):
    """Las tres etapas en orden: 12 luces en el cuadro principal y 1 en el garaje (a 35 m)."""
    cargas = luces_no_regulables(12) + luces_no_regulables(1, ubicacion="U01", primer_numero=13)
    configuracion = calculo_configuracion.calcular(crear_proyecto(cargas), catalogo)
    assert [(m.id, m.ubicacion, len(m.canales), m.bridge, m.subred) for m in configuracion.modulos] == [
        ("M01", "U00", 8, "B01", 1),
        ("M02", "U00", 4, "B01", 1),
        ("M03", "U01", 1, "B01", 1),
    ]
    assert configuracion.modulos[2].nombre_ubicacion == "Cuadro garaje"
    assert len(configuracion.bridges) == 1 and len(configuracion.fuentes) == 1
    assert configuracion.procesador == "MC4-R"
    assert configuracion.recursos_requeridos["cargas_iluminacion"] == 13
    assert configuracion.es_valida()


def test_calculo_completo_con_luces_y_motores(catalogo):
    """Los DIN-2MC2 consumen 3 W en la red Cresnet (RC-03): 4 luces y 37 motores son 1 DIN-8SW8-I y 19 DIN-2MC2.

    En la subred 1 caben el módulo de luces (5,4 W) y 16 de motores (48 W): 53,4 W de 54 W; los otros 3, en la 2.
    """
    configuracion = calculo_configuracion.calcular(
        crear_proyecto(luces_no_regulables(4) + motores(37, primer_numero=5)), catalogo
    )
    assert configuracion.es_valida()
    assert configuracion.cantidades() == {
        "MC4-R": 1,
        "DIN-CENCN-2-POE": 1,
        "DIN-PWS60": 2,
        "DIN-8SW8-I": 1,
        "DIN-2MC2": 19,
    }
    assert [len(subred.modulos()) for subred in configuracion.bridges[0].subredes] == [17, 3]
    assert configuracion.recursos_requeridos["persianas_cortinas"] == 37


def test_con_una_fuente_para_dos_subredes_la_longitud_se_calcula_con_las_dos(catalogo):
    """RC-03 y RC-05: 1 DIN-8SW8-I y 20 DIN-1DIMU4 llenan la subred 1 por número de dispositivos (RC-01).

    El módulo 21 va a la subred 2. Entre las dos consumen 17,4 W, así que una sola fuente las alimenta,
    y la longitud máxima de las dos se calcula con esos 17,4 W, no con el consumo de cada una.
    """
    cargas = luces_no_regulables(1) + luces_regulables([60] * 80)
    configuracion = calculo_configuracion.calcular(crear_proyecto(cargas), catalogo)
    subred_1, subred_2 = configuracion.bridges[0].subredes
    assert len(configuracion.fuentes) == 1
    assert (subred_1.consumo_w(), subred_2.consumo_w()) == (16.8, 0.6)
    assert subred_1.consumo_calculo_longitud_w == subred_2.consumo_calculo_longitud_w == 17.4
    assert subred_1.longitud_maxima_m == subred_2.longitud_maxima_m


def test_un_error_no_detiene_el_calculo(catalogo):
    """La luz de 2400 W no cabe en ningún canal (RD-04), pero el resto se calcula y se informa del error."""
    cargas = luces_no_regulables(2)
    cargas.append(Carga("C003", "Luz on/off 3", "iluminacion_no_regulable", "incandescente", 2400, "U00"))
    configuracion = calculo_configuracion.calcular(crear_proyecto(cargas), catalogo)
    assert len(configuracion.modulos) == 1 and configuracion.procesador == "MC4-R"
    assert [i.regla for i in configuracion.errores()] == ["RD-04"]
    assert not configuracion.es_valida()
    assert configuracion.numero_cargas_asignadas() == 2
    assert configuracion.recursos_requeridos["cargas_iluminacion"] == 3
