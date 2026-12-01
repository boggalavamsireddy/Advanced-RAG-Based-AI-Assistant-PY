"""Module 9: Report Intelligence — Real PDF Report Generation using ReportLab."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import uuid
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import get_settings


def _build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="NexusTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=20,
            textColor=colors.HexColor("#0F172A"),
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="NexusSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            textColor=colors.HexColor("#475569"),
            spaceAfter=14,
        )
    )
    styles.add(
        ParagraphStyle(
            name="NexusH2",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            textColor=colors.HexColor("#1E293B"),
            spaceBefore=12,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="NexusBody",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#334155"),
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="NexusDisclaimer",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#64748B"),
            spaceBefore=14,
        )
    )
    return styles


def generate_pdf_report(
    user_id: str,
    user_name: str,
    user_email: str,
    report_type: str,
    title: str,
    sections: List[Dict[str, Any]],
    disclaimer: Optional[str] = None,
) -> Tuple[str, int, Path]:
    """Render a multi-section commercial-grade PDF report and store privately.

    Returns (stored_filename, file_size_bytes, full_path).
    """
    settings = get_settings()
    user_dir = settings.reports_dir / user_id
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4()}.pdf"
    dest_path = (user_dir / stored_filename).resolve()

    styles = _build_styles()
    doc = SimpleDocTemplate(
        str(dest_path),
        pagesize=LETTER,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=title,
        author="NEXUS AI",
    )

    story: List[Any] = []
    generated_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(Paragraph(escape(title), styles["NexusTitle"]))
    story.append(
        Paragraph(
            f"NEXUS AI — Intelligent Career Operating System | Prepared for {escape(user_name)} ({escape(user_email)}) | {generated_ts}",
            styles["NexusSubtitle"],
        )
    )

    for sec in sections:
        heading = sec.get("heading")
        if heading:
            story.append(Paragraph(escape(str(heading)), styles["NexusH2"]))

        body_text = sec.get("text")
        if body_text:
            story.append(Paragraph(escape(str(body_text)), styles["NexusBody"]))

        bullets = sec.get("bullets") or []
        for item in bullets:
            story.append(Paragraph(f"• {escape(str(item))}", styles["NexusBody"]))

        table_rows = sec.get("table")
        if table_rows and len(table_rows) >= 1:
            safe_rows = [[escape(str(cell)) for cell in row] for row in table_rows]
            tbl = Table(safe_rows, hAlign="LEFT")
            tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 9),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                        ("LEFTPADDING", (0, 0), (-1, -1), 8),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(Spacer(1, 4))
            story.append(tbl)
            story.append(Spacer(1, 8))

    if disclaimer:
        story.append(Paragraph(escape(disclaimer), styles["NexusDisclaimer"]))

    doc.build(story)
    size_bytes = dest_path.stat().st_size
    return stored_filename, size_bytes, dest_path
