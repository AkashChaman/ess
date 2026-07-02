import io
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_payslip_pdf(
    *,
    employee_name: str,
    employee_code: str,
    pay_period: str,
    gross: Decimal,
    deductions: Decimal,
    net_pay: Decimal,
) -> bytes:
    """Generate a payslip PDF using ReportLab. Returns raw PDF bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    accent = colors.HexColor("#1d4ed8")  # matches Tailwind primary-700

    def header_para(text: str) -> Paragraph:
        style = styles["Heading1"]
        style.textColor = accent
        return Paragraph(text, style)

    def body_para(text: str) -> Paragraph:
        return Paragraph(text, styles["BodyText"])

    story = []

    # Organization header
    story.append(header_para("ESS Portal"))
    story.append(body_para("<b>Payslip</b>"))
    story.append(HRFlowable(width="100%", thickness=1, color=accent))
    story.append(Spacer(1, 6 * mm))

    # Employee details
    detail_data = [
        ["Employee", employee_name],
        ["Employee Code", employee_code],
        ["Pay Period", pay_period],
    ]
    detail_table = Table(detail_data, colWidths=[50 * mm, 120 * mm])
    detail_table.setStyle(
        TableStyle([
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])
    )
    story.append(detail_table)
    story.append(Spacer(1, 8 * mm))

    # Earnings / Deductions / Net pay
    story.append(header_para("Earnings & Deductions"))
    story.append(Spacer(1, 3 * mm))

    pay_data = [
        ["Description", "Amount (₹)"],
        ["Gross Earnings", f"{gross:,.2f}"],
        ["Total Deductions", f"({deductions:,.2f})"],
        ["", ""],
        ["Net Pay", f"{net_pay:,.2f}"],
    ]
    pay_table = Table(pay_data, colWidths=[120 * mm, 50 * mm])
    pay_table.setStyle(
        TableStyle([
            # Header row
            ("BACKGROUND", (0, 0), (-1, 0), accent),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            # Right-align amounts column
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            # Light stripe on gross/deductions rows
            ("BACKGROUND", (0, 1), (-1, 2), colors.HexColor("#eff6ff")),
            # Separator before net pay
            ("LINEABOVE", (0, 4), (-1, 4), 1, accent),
            ("FONTNAME", (0, 4), (-1, 4), "Helvetica-Bold"),
            ("TEXTCOLOR", (0, 4), (-1, 4), accent),
            # Grid for rows 0-2
            ("GRID", (0, 0), (-1, 2), 0.5, colors.HexColor("#d1d5db")),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(pay_table)
    story.append(Spacer(1, 10 * mm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#d1d5db")))
    story.append(Spacer(1, 4 * mm))
    story.append(body_para("<i>This is a system-generated payslip and does not require a signature.</i>"))

    doc.build(story)
    return buffer.getvalue()
