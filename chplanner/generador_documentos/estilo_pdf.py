"""Estilo común de los documentos PDF: colores, títulos, tablas, cabecera y pie de página.

Lo usan el listado de materiales (incremento 5) y el documento de conexionado
(incremento 6), para que los dos tengan el mismo aspecto. Cada generador
prepara una lista de elementos (títulos, tablas…) con estas funciones y la
pasa a generar_pdf, que escribe el fichero en A4 vertical.

Los textos que escribe el usuario (nombres de proyectos, estancias, cargas…) se
escapan antes de ponerlos en el PDF, porque reportlab interpreta los caracteres
& y < como marcas de formato.

Proyecto desarrollado como parte del Trabajo Fin de Estudio del Grado en
Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR).
"""

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

AZUL = colors.HexColor("#4172A0")
GRIS_LINEA = colors.HexColor("#BFBFBF")
GRIS_TEXTO = colors.HexColor("#595959")
FONDO_ALTERNO = colors.HexColor("#F2F6FA")
MARGEN = 18 * mm
ANCHO_UTIL = A4[0] - 2 * MARGEN  # 174 mm

TEXTO = ParagraphStyle("texto", fontName="Helvetica", fontSize=9, leading=11)
TEXTO_CENTRADO = ParagraphStyle("texto_centrado", parent=TEXTO, alignment=1)
TEXTO_NEGRITA = ParagraphStyle("texto_negrita", parent=TEXTO, fontName="Helvetica-Bold")
TEXTO_TOTAL = ParagraphStyle("texto_total", parent=TEXTO_NEGRITA, alignment=2, spaceBefore=4)
TEXTO_GRIS = ParagraphStyle("texto_gris", parent=TEXTO, textColor=GRIS_TEXTO)
TEXTO_DETALLE = ParagraphStyle("texto_detalle", parent=TEXTO_GRIS, spaceAfter=3, keepWithNext=1)
CABECERA_TABLA = ParagraphStyle("cabecera_tabla", parent=TEXTO_NEGRITA, textColor=colors.white)
CABECERA_TABLA_CENTRADA = ParagraphStyle("cabecera_tabla_centrada", parent=CABECERA_TABLA, alignment=1)
TITULO_DOCUMENTO = ParagraphStyle(
    "titulo_documento", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=AZUL, spaceAfter=6
)
# keepWithNext: el título no se queda solo al final de una página, sino que pasa con lo que le sigue
TITULO_SECCION = ParagraphStyle(
    "titulo_seccion",
    fontName="Helvetica-Bold",
    fontSize=13,
    leading=16,
    textColor=AZUL,
    spaceBefore=10,
    spaceAfter=6,
    keepWithNext=1,
)
TITULO_SUBSECCION = ParagraphStyle(
    "titulo_subseccion",
    fontName="Helvetica-Bold",
    fontSize=11,
    leading=14,
    textColor=AZUL,
    spaceBefore=8,
    spaceAfter=2,
    keepWithNext=1,
)
TITULO_APARTADO = ParagraphStyle(
    "titulo_apartado", fontName="Helvetica-Bold", fontSize=10, leading=12, spaceBefore=4, spaceAfter=4, keepWithNext=1
)


def parrafo(texto, estilo=TEXTO):
    """Párrafo con el texto escapado, para que un & o un < del usuario no se tomen como formato."""
    return Paragraph(escape(str(texto)), estilo)


def cabecera(titulo, datos):
    """Título del documento y tabla de datos del proyecto: [("Proyecto", "Casa López"), ("Fecha", ...)]."""
    filas = []
    for etiqueta, valor in datos:
        filas.append([parrafo(etiqueta, TEXTO_NEGRITA), parrafo(valor)])
    tabla_datos = Table(filas, colWidths=[35 * mm, ANCHO_UTIL - 35 * mm], hAlign="LEFT")
    tabla_datos.setStyle(TableStyle([("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    return [parrafo(titulo, TITULO_DOCUMENTO), tabla_datos, Spacer(1, 4 * mm)]


def tabla(columnas, filas, anchos, centradas=()):
    """Tabla con la cabecera en azul y las filas alternando el fondo.

    columnas: títulos de las columnas
    filas: listas de valores (textos o números)
    anchos: ancho de cada columna en puntos
    centradas: posiciones de las columnas que se centran (por ejemplo, la de unidades).
    """
    contenido = [_fila(columnas, centradas, CABECERA_TABLA, CABECERA_TABLA_CENTRADA)]
    for fila in filas:
        contenido.append(_fila(fila, centradas, TEXTO, TEXTO_CENTRADO))

    resultado = Table(contenido, colWidths=anchos, repeatRows=1, hAlign="LEFT")
    resultado.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), AZUL),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LINEBELOW", (0, 1), (-1, -1), 0.25, GRIS_LINEA),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, FONDO_ALTERNO]),
            ]
        )
    )
    return resultado


def apartado(titulo, tabla_apartado, detalle=()):
    """Título de apartado, líneas de detalle opcionales, su tabla y un espacio debajo, para separarlo del siguiente.

    El título no se separa de la tabla, ni de los títulos de sección que vayan
    justo antes, porque todos tienen keepWithNext: si no caben en la página,
    pasan juntos a la siguiente. Devuelve una lista de elementos: se añade con
    elementos += apartado(...).
    """
    elementos = [parrafo(titulo, TITULO_APARTADO)]
    for linea in detalle:
        elementos.append(parrafo(linea, TEXTO_DETALLE))
    elementos += [tabla_apartado, Spacer(1, 4 * mm)]
    return elementos


def _fila(valores, centradas, estilo, estilo_centrado):
    """Celdas de una fila: un párrafo por valor, centrado si su columna está en centradas."""
    celdas = []
    for posicion, valor in enumerate(valores):
        if posicion in centradas:
            celdas.append(parrafo(valor, estilo_centrado))
        else:
            celdas.append(parrafo(valor, estilo))
    return celdas


def generar_pdf(ruta, titulo, elementos, texto_pie):
    """Escribe el PDF en A4 vertical, con el texto del pie y el número de página en cada página."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)

    def pie(lienzo, documento):
        lienzo.setFont("Helvetica", 8)
        lienzo.setFillColor(GRIS_TEXTO)
        lienzo.drawString(MARGEN, 10 * mm, texto_pie)
        lienzo.drawRightString(A4[0] - MARGEN, 10 * mm, f"Página {documento.page}")

    documento = SimpleDocTemplate(
        str(ruta),
        pagesize=A4,
        leftMargin=MARGEN,
        rightMargin=MARGEN,
        topMargin=MARGEN,
        bottomMargin=MARGEN,
        title=titulo,
    )
    documento.build(elementos, onFirstPage=pie, onLaterPages=pie)
    return ruta
