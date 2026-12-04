"""PDF generation service with Tamil Unicode font support (Nirmala / Noto Sans Tamil)."""

import os
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import get_settings

settings = get_settings()

_FONT_REGISTERED = False
_UNICODE_FONT_NAME = "Helvetica"


def _ensure_tamil_unicode_font() -> str:
    global _FONT_REGISTERED, _UNICODE_FONT_NAME
    if _FONT_REGISTERED:
        return _UNICODE_FONT_NAME

    candidate_paths = [
        r"C:\Windows\Fonts\Nirmala.ttc",
        r"C:\Windows\Fonts\NirmalaUI.ttf",
        r"C:\Windows\Fonts\latha.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansTamil-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    ]
    for path in candidate_paths:
        if os.path.exists(path):
            try:
                if path.lower().endswith(".ttc"):
                    pdfmetrics.registerFont(TTFont("KalaiUnicode", path, subfontIndex=0))
                else:
                    pdfmetrics.registerFont(TTFont("KalaiUnicode", path))
                _UNICODE_FONT_NAME = "KalaiUnicode"
                _FONT_REGISTERED = True
                return _UNICODE_FONT_NAME
            except Exception:
                continue

    _FONT_REGISTERED = True
    return _UNICODE_FONT_NAME


def generate_heritage_magazine_pdf(
    *,
    publication_code: str,
    title: str,
    artisan_name: str,
    village: str,
    craft_category: str,
    personal_journey: str,
    family_lineage: str,
    traditional_techniques: str,
    cultural_significance: str,
    advice_for_youth: str,
    tools_and_materials: list[str],
    title_ta: Optional[str] = None,
    source_classification: str = "ORAL_TESTIMONY",
) -> str:
    """Create a styled Heritage Digital Magazine PDF with Tamil Unicode rendering."""
    font_name = _ensure_tamil_unicode_font()
    pdf_dir = settings.upload_path / "pdfs"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    safe_code = "".join(ch for ch in publication_code if ch.isalnum() or ch in ("-", "_"))
    out_file = pdf_dir / f"{safe_code}.pdf"

    doc = SimpleDocTemplate(
        str(out_file),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()
    espresso = colors.HexColor("#35241D")
    terracotta = colors.HexColor("#B85C38")
    gold = colors.HexColor("#C49A56")
    ivory = colors.HexColor("#F6F0E5")

    eyebrow_style = ParagraphStyle(
        "KalaiEyebrow",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=9,
        textColor=terracotta,
        spaceAfter=4,
    )
    title_style = ParagraphStyle(
        "KalaiTitle",
        parent=styles["Title"],
        fontName=font_name,
        fontSize=20,
        leading=26,
        textColor=espresso,
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "KalaiHeading",
        parent=styles["Heading2"],
        fontName=font_name,
        fontSize=13,
        leading=18,
        textColor=terracotta,
        spaceBefore=12,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "KalaiBody",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=10.5,
        leading=16,
        textColor=espresso,
        spaceAfter=6,
    )

    story = [
        Paragraph("KALAI CONNECT AI · LIVING HERITAGE ARCHIVE", eyebrow_style),
        Paragraph(title, title_style),
    ]
    if title_ta:
        story.append(Paragraph(title_ta, heading_style))

    meta_table = Table(
        [
            ["Artisan / கலைஞர்", artisan_name],
            ["Village / ஊர்", village],
            ["Craft / கலை", craft_category],
            ["Classification", f"{source_classification} (Artisan-Approved Record)"],
        ],
        colWidths=[50 * mm, 115 * mm],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), ivory),
                ("TEXTCOLOR", (0, 0), (-1, -1), espresso),
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("BOX", (0, 0), (-1, -1), 0.75, gold),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E4D4BC")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(Spacer(1, 6))
    story.append(meta_table)
    story.append(Spacer(1, 10))

    sections = [
        ("Personal Craft Journey", personal_journey),
        ("Family & Guild Lineage", family_lineage),
        ("Traditional Techniques & Process", traditional_techniques),
        ("Tools & Natural Materials", ", ".join(tools_and_materials) if tools_and_materials else "Handcrafted traditional tools"),
        ("Cultural Significance", cultural_significance),
        ("Message for Next Generation", advice_for_youth),
    ]
    for sec_title, sec_body in sections:
        if sec_body:
            story.append(Paragraph(sec_title, heading_style))
            story.append(Paragraph(sec_body.replace("\n", "<br/>"), body_style))

    story.append(Spacer(1, 12))
    story.append(
        Paragraph(
            f"Publication ID: {publication_code} · Generated with artisan consent under Kalai Connect AI Heritage Consent Control.",
            eyebrow_style,
        )
    )
    doc.build(story)
    return f"/uploads/pdfs/{safe_code}.pdf"


def generate_commitment_pdf(
    *,
    commitment_code: str,
    artisan_name: str,
    terms: dict,
    readback_en: str,
    readback_ta: str,
    record_hash: str,
    confirmed_at: str,
) -> str:
    """Create a bilingual Voice-Bound Commitment Certificate PDF."""
    font_name = _ensure_tamil_unicode_font()
    pdf_dir = settings.upload_path / "pdfs"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    safe_code = "".join(ch for ch in commitment_code if ch.isalnum() or ch in ("-", "_"))
    out_file = pdf_dir / f"{safe_code}.pdf"

    doc = SimpleDocTemplate(str(out_file), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm)
    styles = getSampleStyleSheet()
    espresso = colors.HexColor("#35241D")
    terracotta = colors.HexColor("#B85C38")

    title_style = ParagraphStyle("CTitle", parent=styles["Title"], fontName=font_name, fontSize=17, textColor=espresso)
    body_style = ParagraphStyle("CBody", parent=styles["Normal"], fontName=font_name, fontSize=10.5, leading=16, textColor=espresso)
    sub_style = ParagraphStyle("CSub", parent=styles["Heading3"], fontName=font_name, fontSize=12, textColor=terracotta)

    story = [
        Paragraph("KALAI CONNECT AI — BILINGUAL VOICE-BOUND COMMITMENT RECORD", title_style),
        Spacer(1, 8),
        Paragraph(f"Commitment ID: {commitment_code} | Confirmed At: {confirmed_at}", body_style),
        Paragraph(f"Artisan: {artisan_name}", body_style),
        Spacer(1, 8),
        Paragraph("Confirmed Terms (Structured)", sub_style),
        Paragraph(
            f"Quantity: {terms.get('quantity')} units | Unit Price: ₹{terms.get('unit_price')} | Deadline: {terms.get('deadline')}",
            body_style,
        ),
        Spacer(1, 8),
        Paragraph("English Readback Confirmation", sub_style),
        Paragraph(readback_en, body_style),
        Spacer(1, 8),
        Paragraph("தமிழ் உறுதிமொழி வாசிப்பு (Tamil Readback Confirmation)", sub_style),
        Paragraph(readback_ta, body_style),
        Spacer(1, 12),
        Paragraph(f"SHA-256 Audit Digest: {record_hash}", body_style),
    ]
    doc.build(story)
    return f"/uploads/pdfs/{safe_code}.pdf"
