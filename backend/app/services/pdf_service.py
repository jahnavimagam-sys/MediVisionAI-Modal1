from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from app.core.config import settings


def generate_report_pdf(
    report_uid: str,
    status_label: str,
    is_ai_draft: bool,
    patient_info_section: str,
    examination_details_section: str,
    clinical_history_section: str,
    findings_section: str,
    impression_section: str,
    recommendations_section: str,
    reporting_radiologist: str,
    report_date_str: str,
    confidence_summary: Dict[str, Any],
    provenance_notes: str,
    disclaimer: str,
    xray_image_path: Optional[str] = None,
    gradcam_image_path: Optional[str] = None,
) -> str:
    """Render a professional structured clinical radiology PDF report using ReportLab."""
    pdf_filename = f"{report_uid}.pdf"
    pdf_path = settings.REPORTS_DIR / pdf_filename
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "MedTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#0F294A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "MedSub",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    banner_color = "#B45309" if is_ai_draft else "#047857"
    banner_bg = "#FEF3C7" if is_ai_draft else "#D1FAE5"
    banner_style = ParagraphStyle(
        "Banner",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor(banner_color),
        backColor=colors.HexColor(banner_bg),
        borderPadding=6,
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "MedBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=6,
    )

    story: List[Any] = []
    story.append(Paragraph("MedVision AI — Clinical Chest Radiology Report", title_style))
    story.append(
        Paragraph(
            f"Report UID: <b>{escape(report_uid)}</b> | Status: <b>{escape(status_label.upper())}</b> | "
            f"Report Date: {escape(report_date_str)} | Radiologist: {escape(reporting_radiologist)}",
            subtitle_style,
        )
    )
    story.append(Paragraph(escape(disclaimer), banner_style))

    sections = [
        ("1. Patient Information", patient_info_section),
        ("2. Examination Details", examination_details_section),
        ("3. Clinical History", clinical_history_section),
        ("4. AI-Assisted Radiographic Findings", findings_section),
        ("5. Impression", impression_section),
        ("6. Recommendations for Professional Review", recommendations_section),
    ]
    for heading, content in sections:
        story.append(Paragraph(heading, h2_style))
        formatted = escape(content or "Not specified").replace("\n", "<br/>")
        story.append(Paragraph(formatted, body_style))

    if confidence_summary:
        story.append(Paragraph("7. Model Confidence Summary (TorchXRayVision DenseNet-121)", h2_style))
        table_data = [["Thoracic Pathology", "Model Score", "Threshold Status", "Severity Indicator"]]
        for pathology, info in confidence_summary.items():
            table_data.append(
                [
                    str(pathology),
                    f"{info.get('confidence_percent', 0)}%",
                    "Detected (>=50%)" if info.get("detected") else "Below Threshold",
                    str(info.get("severity_indicator", "Low")),
                ]
            )
        tbl = Table(table_data, colWidths=[2.1 * inch, 1.1 * inch, 1.6 * inch, 2.2 * inch])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F294A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tbl)
        story.append(Spacer(1, 8))

    # Optional visual side-by-side images
    img_cells = []
    if xray_image_path and Path(xray_image_path).exists():
        img_cells.append(RLImage(xray_image_path, width=2.9 * inch, height=2.9 * inch, kind="proportional"))
    if gradcam_image_path and Path(gradcam_image_path).exists():
        img_cells.append(RLImage(gradcam_image_path, width=2.9 * inch, height=2.9 * inch, kind="proportional"))
    if img_cells:
        story.append(Paragraph("8. Radiograph & Grad-CAM Explainability Overlay", h2_style))
        if len(img_cells) == 1:
            img_cells.append(Paragraph("Grad-CAM unavailable", body_style))
        img_tbl = Table([img_cells], colWidths=[3.4 * inch, 3.4 * inch])
        story.append(img_tbl)
        story.append(Spacer(1, 6))

    story.append(Paragraph("Provenance & Clinical Governance", h2_style))
    story.append(Paragraph(escape(provenance_notes or ""), body_style))

    doc.build(story)
    return str(pdf_path)
