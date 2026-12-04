"""Pruebas de la línea de órdenes (python -m chplanner).

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from chplanner import linea_de_ordenes


def fichero_proyecto(servicio, carpeta, potencia):
    """Guarda en la carpeta un proyecto con dos luces de la potencia indicada y devuelve su ruta."""
    servicio.anadir_varias_cargas("E01", 2, "iluminacion_no_regulable", "incandescente", potencia, "U00")
    ruta = carpeta / "proyecto.json"
    servicio.guardar_proyecto(ruta)
    return ruta


def test_configuracion_valida(servicio_con_proyecto, tmp_path, capsys):
    salida = tmp_path / "configuracion.json"
    proyecto = fichero_proyecto(servicio_con_proyecto, tmp_path, 60)
    assert linea_de_ordenes.main([str(proyecto), "-o", str(salida)]) == linea_de_ordenes.VALIDA
    assert "1 x MC4-R" in capsys.readouterr().out
    assert salida.exists()


def test_generar_el_listado(servicio_con_proyecto, tmp_path, capsys):
    proyecto = fichero_proyecto(servicio_con_proyecto, tmp_path, 60)
    assert linea_de_ordenes.main([str(proyecto), "--listado"]) == linea_de_ordenes.VALIDA
    assert "Listado de materiales generado" in capsys.readouterr().out
    assert (tmp_path / "documentacion" / "proyecto_listado_materiales.pdf").exists()


def test_generar_los_dos_documentos(servicio_con_proyecto, tmp_path, capsys):
    proyecto = fichero_proyecto(servicio_con_proyecto, tmp_path, 60)
    assert linea_de_ordenes.main([str(proyecto), "--listado", "--conexionado"]) == linea_de_ordenes.VALIDA
    salida = capsys.readouterr().out
    assert "Listado de materiales generado" in salida and "Documento de conexionado generado" in salida
    assert (tmp_path / "documentacion" / "proyecto_conexionado.pdf").exists()


def test_configuracion_no_valida(servicio_con_proyecto, tmp_path, capsys):
    proyecto = fichero_proyecto(servicio_con_proyecto, tmp_path, 2400)
    assert linea_de_ordenes.main([str(proyecto)]) == linea_de_ordenes.NO_VALIDA
    assert "[ERROR RD-04]" in capsys.readouterr().out


def test_fichero_que_no_es_un_proyecto(tmp_path, capsys):
    fichero = tmp_path / "roto.json"
    fichero.write_text("no es json", encoding="utf-8")
    assert linea_de_ordenes.main([str(fichero)]) == linea_de_ordenes.NO_SE_PUEDE_CALCULAR
    assert "no es un JSON válido" in capsys.readouterr().err
