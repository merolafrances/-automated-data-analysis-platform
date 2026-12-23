"""PDF report generation."""

import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)


def _table(rows, font_size=8):
    table = Table([[str(cell) for cell in row] for row in rows], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4C72B0")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF2F7")]),
    ]))
    return table


def build_pdf(path, title, summary_rows, quality_df, checks_df, figures=None, notes=None):
    """Write a PDF report to path."""
    document = SimpleDocTemplate(
        str(path), pagesize=A4,
        leftMargin=1.7 * cm, rightMargin=1.7 * cm,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    story = [Paragraph(title, styles["Title"]), Spacer(1, 10)]

    if notes:
        story.append(Paragraph(notes, styles["Normal"]))
        story.append(Spacer(1, 10))

    story.append(Paragraph("Dataset summary", styles["Heading2"]))
    story.append(_table([["Metric", "Value"]] + list(summary_rows)))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Column quality", styles["Heading2"]))
    story.append(_table([list(quality_df.columns)] + quality_df.values.tolist()))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Checks", styles["Heading2"]))
    story.append(_table([list(checks_df.columns)] + checks_df.values.tolist()))

    for caption, figure in figures or []:
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png", dpi=110, bbox_inches="tight")
        buffer.seek(0)
        reader = ImageReader(buffer)
        iw, ih = reader.getSize()
        width = 16 * cm
        height = width * ih / iw
        if height > 11 * cm:
            height = 11 * cm
            width = height * iw / ih
        story.append(KeepTogether([
            Paragraph(caption, styles["Heading3"]),
            Image(buffer, width=width, height=height),
        ]))

    document.build(story)
    return path
