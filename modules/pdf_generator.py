"""
modules/pdf_generator.py
Genera fichas técnicas en PDF para uno o varios productos, usando reportlab.
Cada ficha incluye: imagen (si está descargada), modelo, categoría, precio
y descripción.
"""

import os
from datetime import datetime

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
    Table, TableStyle, PageBreak, HRFlowable,
)
from reportlab.lib.enums import TA_CENTER


def _get_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="FichaTitulo", parent=styles["Title"], fontSize=20, spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        name="FichaSubtitulo", parent=styles["Normal"], fontSize=12,
        textColor=colors.HexColor("#555555"), alignment=TA_CENTER, spaceAfter=16,
    ))
    styles.add(ParagraphStyle(
        name="FichaPrecio", parent=styles["Normal"], fontSize=18,
        textColor=colors.HexColor("#0EA5E9"), alignment=TA_CENTER, spaceAfter=14,
    ))
    styles.add(ParagraphStyle(
        name="FichaSeccion", parent=styles["Heading2"], fontSize=13, spaceBefore=10, spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        name="FichaTexto", parent=styles["Normal"], fontSize=10.5, leading=15,
    ))
    return styles


def _build_producto_flowables(row, styles, empresa=""):
    flowables = []

    flowables.append(Paragraph(row["modelo"], styles["FichaTitulo"]))
    flowables.append(Paragraph(row["categoria"] or "Sin categoría", styles["FichaSubtitulo"]))

    imagen_local = row["imagen_local"]
    if imagen_local and os.path.exists(imagen_local):
        try:
            img = RLImage(imagen_local, width=8 * cm, height=8 * cm, kind="proportional")
            img.hAlign = "CENTER"
            flowables.append(img)
            flowables.append(Spacer(1, 12))
        except Exception:
            pass  # si la imagen está corrupta, se omite sin romper el PDF

    flowables.append(Paragraph(f"${row['precio']:,.2f} MXN", styles["FichaPrecio"]))

    flowables.append(HRFlowable(width="100%", color=colors.HexColor("#E5E7EB"), thickness=1))
    flowables.append(Spacer(1, 10))

    flowables.append(Paragraph("Descripción", styles["FichaSeccion"]))
    descripcion = row["descripcion"] or "Sin descripción disponible."
    flowables.append(Paragraph(descripcion, styles["FichaTexto"]))
    flowables.append(Spacer(1, 10))

    datos_tabla = [
        ["Modelo", row["modelo"]],
        ["Categoría", row["categoria"] or "—"],
        ["Precio", f"${row['precio']:,.2f} MXN"],
    ]
    tabla = Table(datos_tabla, colWidths=[4 * cm, 10 * cm])
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F3F4F6")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#374151")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
    ]))
    flowables.append(tabla)

    if empresa:
        flowables.append(Spacer(1, 20))
        pie = Paragraph(
            f"{empresa} — Generado el {datetime.now().strftime('%d/%m/%Y')}",
            ParagraphStyle(name="Pie", fontSize=8, textColor=colors.grey, alignment=TA_CENTER),
        )
        flowables.append(pie)

    return flowables


def generar_ficha_pdf(row, output_path, empresa=""):
    """Genera un PDF de una sola página con la ficha técnica de un producto."""
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    doc = SimpleDocTemplate(
        output_path, pagesize=letter,
        leftMargin=2.5 * cm, rightMargin=2.5 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
    )
    styles = _get_styles()
    story = _build_producto_flowables(row, styles, empresa=empresa)
    doc.build(story)
    return output_path


def generar_catalogo_pdf(productos, output_path, empresa=""):
    """Genera un solo PDF con una ficha técnica por producto (una por página)."""
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    doc = SimpleDocTemplate(
        output_path, pagesize=letter,
        leftMargin=2.5 * cm, rightMargin=2.5 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
    )
    styles = _get_styles()

    story = []
    for i, row in enumerate(productos):
        story.extend(_build_producto_flowables(row, styles, empresa=empresa))
        if i < len(productos) - 1:
            story.append(PageBreak())

    doc.build(story)
    return output_path
