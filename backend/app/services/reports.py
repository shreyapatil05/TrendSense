"""Create a plain-language PDF from persisted TrendSense pipeline results."""
from html import escape
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from app.services.presentation import plain_decision, plain_result


def build_pdf(run, rows) -> bytes:
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=letter, rightMargin=.65*inch, leftMargin=.65*inch,
                            topMargin=.55*inch, bottomMargin=.55*inch,
                            title=f"TrendSense report - run {run.id}", author="TrendSense")
    styles = getSampleStyleSheet()
    title = ParagraphStyle("ReportTitle", parent=styles["Title"], alignment=TA_LEFT,
                           textColor=colors.HexColor("#283b30"), fontSize=22, leading=27, spaceAfter=7)
    intro = ParagraphStyle("ReportIntro", parent=styles["BodyText"], fontSize=9, leading=14,
                           textColor=colors.HexColor("#59645a"), spaceAfter=3)
    section = ParagraphStyle("ReportSection", parent=styles["Heading2"], fontSize=13, leading=17,
                             textColor=colors.HexColor("#344a3c"), spaceBefore=10, spaceAfter=7)
    keyword_style = ParagraphStyle("KeywordHeading", parent=styles["Heading3"], fontSize=12,
                                   leading=15, textColor=colors.HexColor("#283b30"), spaceAfter=6)
    body = ParagraphStyle("ReportBody", parent=styles["BodyText"], fontSize=8.5, leading=12,
                          textColor=colors.HexColor("#39423b"))
    label = ParagraphStyle("ReportLabel", parent=body, textColor=colors.HexColor("#647064"), fontSize=8)

    story = [Paragraph("TrendSense - Trend Report", title),
             Paragraph(f"{escape(str(run.industry))} trends | Report for run {run.id}", intro),
             Paragraph(f"Created {escape(str(run.created_at))} | Overall suggestion: {escape(plain_decision(run.overall_decision))}", intro),
             Spacer(1, 8), Paragraph("What this report covers", section)]
    setup = [
        [Paragraph("History reviewed", label), Paragraph(f"{run.analysis_days} days", body)],
        [Paragraph("Past period used to check the outlook", label), Paragraph(f"{run.test_days} days", body)],
        [Paragraph("Outlook period", label), Paragraph(f"{run.horizon_days} days", body)],
        [Paragraph("Trends in this report", label), Paragraph(str(len(rows)), body)],
    ]
    meta = Table(setup, colWidths=[1.65*inch, 5.05*inch], hAlign="LEFT")
    meta.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f0f3ed")),
                              ("BOX", (0, 0), (-1, -1), .4, colors.HexColor("#e3e6de")),
                              ("INNERGRID", (0, 0), (-1, -1), .3, colors.HexColor("#e3e6de")),
                              ("VALIGN", (0, 0), (-1, -1), "TOP"),
                              ("LEFTPADDING", (0, 0), (-1, -1), 8),
                              ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                              ("TOPPADDING", (0, 0), (-1, -1), 6),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.extend([meta, Spacer(1, 10), Paragraph("Results by trend", section)])

    if not rows:
        story.append(Paragraph("No trend results were saved for this run.", body))

    for row in rows:
        view = plain_result(row.result or {})
        fields = [
            ("Forecast direction", view["movement"] + ". " + view["movement_note"]),
            ("Decision", view["decision"] + ". " + view["recommendation_note"]),
            ("Current lifecycle stage", view["phase"] + ". " + view["phase_note"]),
            ("Authenticity check", view["authenticity"] + ". " + view["authenticity_note"]),
            ("Sources reviewed", view["authenticity_source_note"]),
        ]
        if view["predicted_interest"] is not None:
            fields.insert(1, ("Expected search interest", f"{view['predicted_interest']} on the {view['interest_unit']}"))
        content = [[Paragraph(escape(name), label), Paragraph(escape(value), body)] for name, value in fields]
        card = Table(content, colWidths=[1.55*inch, 5.15*inch], hAlign="LEFT")
        card.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f5f6f1")),
                                  ("BOX", (0, 0), (-1, -1), .4, colors.HexColor("#e3e6de")),
                                  ("INNERGRID", (0, 0), (-1, -1), .3, colors.HexColor("#e3e6de")),
                                  ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 8),
                                  ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                                  ("TOPPADDING", (0, 0), (-1, -1), 6),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        story.append(KeepTogether([Paragraph(escape(view["keyword"]), keyword_style), card, Spacer(1, 10)]))

    story.extend([Spacer(1, 8), Paragraph("A note about these results", section),
                  Paragraph("Google Trends numbers show relative search interest, not sales, revenue, or market share. The authenticity check cannot prove that attention is genuine; when evidence is insufficient, this report says so. Suggestions are decision support and do not guarantee commercial results.", body)])
    doc.build(story)
    return output.getvalue()
