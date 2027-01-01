"""Generate grade cards from already published student results."""
from io import BytesIO
from decimal import Decimal
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_grade_card_pdf(result: dict) -> bytes:
    if result["status"] != "PUBLISHED":
        raise ValueError("Only published grade cards can be downloaded.")

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=36, rightMargin=36,
        topMargin=36, bottomMargin=36,
        title="Examination Grade Card", author="Academic ERP System",
    )
    styles = getSampleStyleSheet()
    title = ParagraphStyle("GradeTitle", parent=styles["Heading1"],
                           alignment=TA_CENTER, fontSize=19, leading=24,
                           textColor=colors.HexColor("#17324d"))
    subtitle = ParagraphStyle("GradeSubtitle", parent=styles["Normal"],
                              alignment=TA_CENTER, fontSize=11, leading=15)
    body = ParagraphStyle("GradeBody", parent=styles["Normal"], fontSize=9.5, leading=13)
    cell = ParagraphStyle("GradeCell", parent=body, fontSize=8.5, leading=11)
    head = ParagraphStyle("GradeTableHeader", parent=cell, fontName="Helvetica-Bold", textColor=colors.white)

    def p(value, style=body):
        return Paragraph(escape(str(value if value is not None else "—")), style)

    def decimal_text(value):
        return "—" if value is None else format(Decimal(str(value)), ".2f")

    def info_table(rows):
        table = Table([[p(key), p(value)] for key, value in rows],
                      colWidths=[155, document.width - 155], hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#edf2f7")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        return table

    story = [
        p("Academic ERP System", title),
        p("Examination Department", subtitle),
        Spacer(1, 8),
        p("EXAMINATION GRADE CARD", title),
        p(result["examination_name"], subtitle),
        Spacer(1, 16),
        info_table([
            ("Student name", result["student_name"]),
            ("Registration number", result["registration_number"]),
            ("Examination", result["examination_name"]),
            ("Result status", result["status"]),
        ]),
        Spacer(1, 15),
        p("Course-wise Results", styles["Heading2"]),
    ]
    rows = [[p(label, head) for label in
             ("Course Code", "Course Name", "Credits", "Percentage", "Grade", "Grade Point", "Outcome")]]
    for course in result["courses"]:
        rows.append([
            p(course["course_code"], cell), p(course["course_name"], cell),
            p(decimal_text(course["credits"]), cell),
            p(decimal_text(course["percentage"]) + "%" if course["percentage"] is not None else "—", cell),
            p(course["letter_grade"], cell), p(decimal_text(course["grade_point"]), cell),
            p(course["outcome"], cell),
        ])
    if len(rows) == 1:
        rows.append([p("—", cell), p("No course results", cell)] + [p("—", cell)] * 5)
    widths = [68, 145, 43, 63, 43, 60]
    widths.append(document.width - sum(widths))
    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17324d")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.extend([
        table, Spacer(1, 15), p("Result Summary", styles["Heading2"]),
        info_table([
            ("Total credits", decimal_text(result["total_credits"])),
            ("Earned credits", decimal_text(result["earned_credits"])),
            ("SGPA", decimal_text(result["sgpa"])),
            ("Overall outcome", result["outcome"]),
        ])
    ])
    if result.get("remarks"):
        story.extend([Spacer(1, 10), p("Remarks: " + str(result["remarks"]))])
    if result.get("published_at"):
        value = result["published_at"]
        published = value.strftime("%d %b %Y") if hasattr(value, "strftime") else str(value)[:10]
        story.extend([Spacer(1, 8), p("Published on: " + published)])
    story.extend([
        Spacer(1, 20),
        p("Computer-generated academic result for the listed examination courses."),
        p("Academic ERP demonstration document — not an official institutional transcript."),
    ])

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748b"))
        canvas.drawRightString(A4[0] - 36, 20, f"Page {doc.page}")

    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
