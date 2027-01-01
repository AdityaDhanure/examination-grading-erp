"""Create a standalone, printable hall ticket without frontend CSS."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_hall_ticket_pdf(ticket: dict) -> bytes:
    if ticket["status"] != "ISSUED":
        raise ValueError("Only issued hall tickets can be downloaded.")
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=36, rightMargin=36,
        topMargin=36, bottomMargin=36, title="Examination Hall Ticket",
        author="Academic ERP System",
    )
    styles = getSampleStyleSheet()
    title = ParagraphStyle("TicketTitle", parent=styles["Heading1"],
                           alignment=TA_CENTER, fontSize=19, leading=24,
                           textColor=colors.HexColor("#17324d"))
    subtitle = ParagraphStyle("TicketSubtitle", parent=styles["Normal"],
                              alignment=TA_CENTER, fontSize=11, leading=15)
    body = ParagraphStyle("TicketBody", parent=styles["Normal"], fontSize=9.5, leading=13)
    cell = ParagraphStyle("TicketCell", parent=body, fontSize=9, leading=12)
    header_cell = ParagraphStyle("TicketHeaderCell", parent=cell, textColor=colors.white,
                                 fontName="Helvetica-Bold")

    def p(value, style=body):
        return Paragraph(escape(str(value if value is not None else "—")), style)

    def info_row(label, value):
        return [p(label), p(value)]

    issued_at = ticket["issued_at"]
    issued = issued_at.strftime("%d %b %Y") if hasattr(issued_at, "strftime") else str(issued_at)[:10]
    story = [
        p("Academic ERP System", title),
        p("Examination Department", subtitle),
        Spacer(1, 8),
        p("EXAMINATION HALL TICKET", title),
        p(ticket["examination_name"], subtitle),
        Spacer(1, 16),
    ]
    info = Table([
        info_row("Student name", ticket["student_name"]),
        info_row("Roll number", ticket["roll_number"]),
        info_row("Registration number", ticket["registration_number"]),
        info_row("Hall ticket number", ticket["ticket_number"]),
        info_row("Issued on", issued),
        info_row("Status", ticket["status"]),
    ], colWidths=[155, document.width - 155], hAlign="LEFT")
    info.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#edf2f7")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.extend([info, Spacer(1, 16), p("Eligible Course Examinations", styles["Heading2"])])
    rows = [[p(value, header_cell) for value in ("Code", "Course", "Date", "Time", "Room / Building")]]
    for item in ticket["items"]:
        rows.append([
            p(item["course_code"], cell), p(item["course_name"], cell),
            p(item["exam_date"], cell),
            p(f"{str(item['start_time'])[:5]} – {str(item['end_time'])[:5]}", cell),
            p(f"{item['room_code']} / {item['building']}", cell),
        ])
    if len(rows) == 1:
        rows.append([p("—", cell), p("No eligible course examinations", cell), p("—", cell), p("—", cell), p("—", cell)])
    table = Table(rows, colWidths=[78, 145, 72, 83, document.width - 378],
                  repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17324d")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.extend([table, Spacer(1, 16), p("General Instructions", styles["Heading2"])])
    for index, text in enumerate((
        "Carry the hall ticket and a valid student identity card.",
        "Verify the examination date, time and room before attending.",
        "Follow the instructions issued by the examination authority.",
        "This ticket lists only eligible course examinations.",
    ), 1):
        story.append(p(f"{index}. {text}"))
        story.append(Spacer(1, 4))
    story.extend([
        Spacer(1, 20),
        p("Examination Department — Computer-generated hall ticket"),
        Spacer(1, 12),
        p("Student signature: _______________________"),
        Spacer(1, 16),
        p("Academic ERP demonstration document — not an official institutional hall ticket."),
    ])

    def page_footer(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748b"))
        canvas.drawRightString(A4[0] - 36, 20, f"Page {doc.page}")

    document.build(story, onFirstPage=page_footer, onLaterPages=page_footer)
    return buffer.getvalue()
