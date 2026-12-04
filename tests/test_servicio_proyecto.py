"""Pruebas de los casos de uso CU-01 y CU-02 a través del servicio del proyecto.

Las reglas de validación se prueban en test_datos_entrada.py. Aquí se comprueba
que cada operación funciona y que, si los datos no son válidos, el proyecto
no cambia.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

import json

import pytest

from chplanner.servicio_proyecto import ErrorValidacion

# --- CU-01 Gestionar proyecto -----------------------------------------------------


def test_nuevo_proyecto(servicio):
    with pytest.raises(ErrorValidacion):
        servicio.nuevo_proyecto("", "18AWG")
    assert not servicio.hay_proyecto()

    servicio.nuevo_proyecto("  Casa Pérez ", "18AWG")
    assert servicio.proyecto.nombre == "Casa Pérez"
    assert servicio.modificado and servicio.ruta is None


def test_modificar_datos_del_proyecto(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    servicio.guardar_proyecto(servicio.ruta_para("casa"))
    servicio.modificar_datos_proyecto("Vivienda prueba", "18AWG")  # sin cambios
    assert not servicio.modificado
    with pytest.raises(ErrorValidacion):
        servicio.modificar_datos_proyecto("", "18AWG")
    servicio.modificar_datos_proyecto("Vivienda García", "12AWG")
    assert (servicio.proyecto.nombre, servicio.proyecto.calibre_cable) == ("Vivienda García", "12AWG")
    assert servicio.modificado


def test_guardar_cerrar_y_abrir(servicio_con_proyecto, tmp_path):
    servicio = servicio_con_proyecto
    servicio.anadir_ubicacion("Cuadro garaje", 35)
    with pytest.raises(ValueError):
        servicio.guardar_proyecto()  # un proyecto nuevo necesita un nombre de fichero

    assert servicio.nombre_fichero_propuesto() == "vivienda_prueba.json"
    ruta = servicio.guardar_proyecto(servicio.ruta_para("Reforma Pérez"))
    assert ruta == tmp_path / "reforma_perez" / "reforma_perez.json" and not servicio.modificado
    assert servicio.proyectos_guardados() == [ruta]

    servicio.anadir_estancia("Cocina")
    assert servicio.guardar_proyecto() == ruta  # guardar otra vez usa el mismo fichero

    servicio.cerrar_proyecto()
    servicio.abrir_proyecto(ruta)
    assert [e.nombre for e in servicio.proyecto.estancias] == ["Salón", "Cocina"]
    assert servicio.proyecto.buscar_ubicacion("U01").distancia_m == 35
    assert not servicio.modificado


def test_abrir_un_fichero_no_valido_no_cambia_el_proyecto_abierto(servicio_con_proyecto, ruta_ejemplo, tmp_path):
    datos = json.loads(ruta_ejemplo.read_text(encoding="utf-8"))
    datos["estancias"][1]["nombre"] = "salón"  # nombre repetido
    ruta_mala = tmp_path / "malo.json"
    ruta_mala.write_text(json.dumps(datos), encoding="utf-8")

    with pytest.raises(ErrorValidacion) as error:
        servicio_con_proyecto.abrir_proyecto(ruta_mala)
    assert "ya existe" in error.value.errores[0]

    ruta_rota = tmp_path / "roto.json"
    ruta_rota.write_text("no es json", encoding="utf-8")
    with pytest.raises(ErrorValidacion):
        servicio_con_proyecto.abrir_proyecto(ruta_rota)
    assert servicio_con_proyecto.proyecto.nombre == "Vivienda prueba"


# --- CU-02 Gestionar estancias ----------------------------------------------------


def test_anadir_renombrar_y_eliminar_estancias(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    servicio.guardar_proyecto(servicio.ruta_para("casa"))
    servicio.renombrar_estancia("E01", "Salón")  # mismo nombre: no cuenta como cambio
    assert not servicio.modificado

    assert servicio.anadir_estancia("Cocina").id == "E02"
    servicio.renombrar_estancia("E01", "Salón comedor")
    servicio.eliminar_estancia("E01")
    assert servicio.anadir_estancia("Garaje").id == "E03"  # no se repite ningún id existente
    assert [e.nombre for e in servicio.proyecto.estancias] == ["Cocina", "Garaje"]


def test_estancia_no_valida_no_cambia_nada(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    with pytest.raises(ErrorValidacion):
        servicio.anadir_estancia("salón")
    with pytest.raises(ErrorValidacion):
        servicio.renombrar_estancia("E01", ".Salón")
    assert [e.nombre for e in servicio.proyecto.estancias] == ["Salón"]


# --- CU-02 Gestionar estancias: ubicaciones de montaje (RF-16) ---------------------


def test_anadir_modificar_y_eliminar_ubicaciones(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    assert servicio.anadir_ubicacion("Cuadro garaje", 35).id == "U01"
    servicio.modificar_ubicacion("U01", "Cuadro garaje", 40)
    assert servicio.proyecto.buscar_ubicacion("U01").distancia_m == 40
    servicio.eliminar_ubicacion("U01")
    assert [u.id for u in servicio.proyecto.ubicaciones] == ["U00"]


def test_ubicacion_no_valida_no_cambia_nada(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    servicio.anadir_ubicacion("Cuadro garaje", 35)
    with pytest.raises(ErrorValidacion):
        servicio.modificar_ubicacion("U01", "Cuadro garaje", -3)
    with pytest.raises(ErrorValidacion):
        servicio.eliminar_ubicacion("U00")  # el cuadro principal no se puede eliminar
    assert servicio.proyecto.buscar_ubicacion("U01").distancia_m == 35
    assert len(servicio.proyecto.ubicaciones) == 2


# --- CU-06 Calcular configuración -------------------------------------------------


def test_no_se_calcula_un_proyecto_sin_cargas(servicio_con_proyecto):
    """Faltan datos, así que no se ejecuta el motor."""
    with pytest.raises(ErrorValidacion, match="no tiene cargas"):
        servicio_con_proyecto.calcular_configuracion()
    assert servicio_con_proyecto.configuracion is None


def test_cualquier_cambio_borra_la_configuracion_calculada(servicio_con_proyecto):
    servicio = servicio_con_proyecto
    servicio.anadir_varias_cargas("E01", 3, "iluminacion_no_regulable", "led", 20, "U00")
    configuracion = servicio.calcular_configuracion()
    assert servicio.configuracion is configuracion and configuracion.procesador == "MC4-R"
    servicio.anadir_estancia("Cocina")
    assert servicio.configuracion is None


def test_exportar_la_configuracion_junto_al_proyecto(servicio_con_proyecto, tmp_path):
    servicio = servicio_con_proyecto
    servicio.anadir_varias_cargas("E01", 3, "iluminacion_no_regulable", "led", 20, "U00")
    servicio.guardar_proyecto(tmp_path / "casa.json")
    servicio.calcular_configuracion()
    assert servicio.exportar_configuracion() == tmp_path / "casa_configuracion.json"
    assert (tmp_path / "casa_configuracion.json").exists()


def test_generar_el_listado_en_la_carpeta_documentacion(servicio_con_proyecto, tmp_path):
    servicio = servicio_con_proyecto
    servicio.anadir_varias_cargas("E01", 3, "iluminacion_no_regulable", "led", 20, "U00")
    servicio.guardar_proyecto(tmp_path / "casa" / "casa.json")
    servicio.calcular_configuracion()
    ruta = servicio.generar_listado()
    assert ruta == tmp_path / "casa" / "documentacion" / "casa_listado_materiales.pdf"
    assert ruta.exists()


def test_no_se_genera_el_listado_si_la_configuracion_no_es_valida(servicio_con_proyecto):
    """Dos luces de 2400 W no caben en un canal (RD-04): el usuario ve el motivo y no se genera el PDF."""
    servicio = servicio_con_proyecto
    servicio.anadir_varias_cargas("E01", 2, "iluminacion_no_regulable", "incandescente", 2400, "U00")
    servicio.calcular_configuracion()
    with pytest.raises(ErrorValidacion, match="no es válida"):
        servicio.generar_listado()
    assert not servicio.ruta_listado().exists()


def test_no_se_puede_escribir_el_pdf_del_listado(servicio_con_proyecto, tmp_path):
    """Si el PDF no se puede escribir (en Windows, porque está abierto en el visor), el usuario ve un mensaje claro.

    Para provocar el error en cualquier sistema, se crea una carpeta con el nombre del PDF.
    """
    servicio = servicio_con_proyecto
    servicio.anadir_varias_cargas("E01", 3, "iluminacion_no_regulable", "led", 20, "U00")
    servicio.guardar_proyecto(tmp_path / "casa" / "casa.json")
    servicio.calcular_configuracion()
    servicio.ruta_listado().mkdir(parents=True)
    with pytest.raises(ErrorValidacion, match="ciérralo"):
        servicio.generar_listado()


def test_generar_el_conexionado_en_la_carpeta_documentacion(servicio_con_proyecto, tmp_path):
    servicio = servicio_con_proyecto
    servicio.anadir_varias_cargas("E01", 3, "iluminacion_no_regulable", "led", 20, "U00")
    servicio.guardar_proyecto(tmp_path / "casa" / "casa.json")
    servicio.calcular_configuracion()
    ruta = servicio.generar_conexionado()
    assert ruta == tmp_path / "casa" / "documentacion" / "casa_conexionado.pdf"
    assert ruta.exists()
