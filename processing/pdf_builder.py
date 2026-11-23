"""Render an email payload (the JSON dict) into a PDF with reportlab."""
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

_styles = getSampleStyleSheet()
H1 = _styles["Heading1"]
H2 = _styles["Heading2"]
BODY = ParagraphStyle("Body", parent=_styles["BodyText"], fontSize=10, leading=13)
MONO = ParagraphStyle("Mono", parent=BODY, fontName="Courier", fontSize=9, leading=11)
CELL = ParagraphStyle("Cell", parent=BODY, fontSize=9)


def _text(value):
    """Escape for reportlab Paragraph and keep line breaks."""
    return escape(value or "").replace("\r\n", "\n").replace("\n", "<br/>")


def build_pdf(payload, path):
    doc = SimpleDocTemplate(
        path, pagesize=LETTER, leftMargin=0.8 * inch, rightMargin=0.8 * inch,
        topMargin=0.8 * inch, bottomMargin=0.8 * inch,
        title=payload.get("subject") or "Email", author=payload.get("from") or "",
    )
    story = [Paragraph(_text(payload.get("subject") or "(no subject)"), H1)]

    rows = [
        ("From", payload.get("from")),
        ("To", payload.get("to")),
        ("Received", payload.get("received_at")),
        ("Attachments", str(len(payload.get("attachments", [])))),
    ]
    table = Table(
        [[Paragraph(f"<b>{k}</b>", CELL), Paragraph(_text(v), CELL)] for k, v in rows],
        colWidths=[1.1 * inch, 5.7 * inch],
    )
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.lightgrey),
    ]))
    story += [table, Spacer(1, 12), HRFlowable(width="100%", color=colors.grey), Spacer(1, 10)]
    story += [Paragraph("Message", H2), Paragraph(_text(payload.get("text") or "(empty)"), BODY)]

    for i, att in enumerate(payload.get("attachments", []), start=1):
        story += [Spacer(1, 14), Paragraph(f"Attachment {i}: {_text(att.get('filename') or 'unnamed')}", H2)]
        meta = f"{_text(att.get('content_type'))} - {att.get('size', 0) / (1024 * 1024):.4f} MB"
        story.append(Paragraph(meta, CELL))
        status = att.get("ocr_status", "skipped")
        if status == "ok":
            engine = att.get("ocr_engine")
            story += [Spacer(1, 4), Paragraph("OCR text" + (f" ({_text(engine)})" if engine else ""), CELL),
                      Paragraph(_text(att.get("ocr_text")) or "(no text detected)", MONO)]
        elif status == "skipped":
            story.append(Paragraph("Not OCR'd (unsupported file type).", CELL))
        else:
            story.append(Paragraph(f"OCR failed: {_text(status)}", CELL))

    doc.build(story)
