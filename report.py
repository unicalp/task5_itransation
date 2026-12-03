import io
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from analysis import summary_stats, chart_table, stack_table, day_details
from charts import series_chart, stacked_chart, mine_colors, TOTAL_COLOR

FONT = "Helvetica"
BOLD = "Helvetica-Bold"
INK = colors.HexColor("#191919")
SOFT_INK = colors.HexColor("#666666")
GRID = colors.HexColor("#e7e7e7")
HEADER_FILL = colors.HexColor("#f9f9f9")

TITLE = ParagraphStyle("title", fontName=BOLD, fontSize=20, leading=25, textColor=INK)
HEADING = ParagraphStyle("heading", fontName=BOLD, fontSize=13, leading=17, textColor=INK, spaceBefore=14, spaceAfter=6)
TEXT = ParagraphStyle("text", fontName=FONT, fontSize=9.5, leading=13, textColor=SOFT_INK, spaceAfter=4)
SMALL_HEADING = ParagraphStyle("small heading", fontName=BOLD, fontSize=10, leading=13, textColor=INK, spaceBefore=9, spaceAfter=3)

def short(name, limit=28):
    # a very long mine name would run into the next column of a table
    return name if len(name) <= limit else name[:limit - 3] + "..."


def table(rows, widths, text_columns=1):
    # the first row is the header; text columns stay on the left, number columns go to the right
    result = Table(rows, colWidths=widths, hAlign="LEFT", repeatRows=1)
    result.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), FONT, 9),
        ("FONT", (0, 0), (-1, 0), BOLD, 9),
        ("TEXTCOLOR", (0, 0), (-1, -1), INK),
        ("BACKGROUND", (0, 0), (-1, 0), HEADER_FILL),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, GRID),
        ("ALIGN", (text_columns, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return result


def picture(chart, height=250):
    # the same Altair chart as on the page, saved as a PNG image for the PDF
    png = io.BytesIO()
    chart.properties(width=760, height=height).save(png, format="png", scale_factor=2)
    png.seek(0)
    return Image(png, width=170 * mm, height=110 * mm, kind="proportional")


def footer(canvas, document):
    canvas.setFont(FONT, 8)
    canvas.setFillColor(SOFT_INK)
    canvas.drawString(20 * mm, 12 * mm, "Mining Ops Report")
    canvas.drawRightString(190 * mm, 12 * mm, f"Page {document.page}")


def build_report(daily, mines, anomalies, settings, degree):
    tests = list(anomalies.columns[2:])
    window = settings["ma_window"]
    made_at = datetime.now(timezone.utc)
    story = [
        Paragraph("Mining Ops Report", TITLE),
        Paragraph(f"Weyland-Yutani Corporation. {len(mines)} mines, {len(daily)} days, "
                  f"{daily.index.min():%Y-%m-%d} to {daily.index.max():%Y-%m-%d}. Generated {made_at:%Y-%m-%d %H:%M} UTC.", TEXT),
    ]

    story.append(Paragraph("Summary statistics", HEADING))
    stats = summary_stats(daily)
    rows = [["Mine"] + list(stats.columns)] + [[short(name)] + [f"{value:,.2f}" for value in row] for name, row in stats.iterrows()]
    story.append(table(rows, [50 * mm] + [30 * mm] * 4))

    story.append(Paragraph("Anomaly tests", HEADING))
    story.append(Paragraph("A day is an anomaly when at least one of these tests flags it.", TEXT))
    story.append(table([
        ["Test", "A day is flagged when", "Setting"],
        ["IQR", "output is outside Q1 - k*IQR ... Q3 + k*IQR", f"k = {settings['iqr_k']}"],
        ["Z-score", "output is too many standard deviations from the mean", f"limit = {settings['z_limit']}"],
        ["Moving avg", f"output is too far from the average of the last {window} days", f"limit = {settings['ma_percent']}%"],
        ["Grubbs", "Grubbs' test calls it an outlier (repeated until none is left)", f"alpha = {settings['alpha']}"],
    ], [30 * mm, 105 * mm, 35 * mm], text_columns=3))

    story.append(Paragraph("Anomalies found", HEADING))
    counts = anomalies.groupby("mine")[tests].sum().reindex(daily.columns, fill_value=0)
    counts["Any test"] = anomalies.groupby("mine").size().reindex(daily.columns, fill_value=0)
    rows = [["Mine"] + list(counts.columns)] + [[short(name)] + [str(int(value)) for value in row] for name, row in counts.iterrows()]
    story.append(table(rows, [50 * mm] + [24 * mm] * 5))

    story.append(Spacer(1, 6 * mm))
    colors_by_mine = mine_colors(mines)
    total = chart_table(daily, anomalies, "Total", degree)
    story.append(picture(stacked_chart(stack_table(daily, mines), total, "All mines: daily output", colors_by_mine, degree), height=260))

# one part per mine (and Total): its chart, then one small section for every anomaly
    for name in daily.columns:
        story.append(PageBreak())
        story.append(Paragraph(escape(name), HEADING))
        chart_data = chart_table(daily, anomalies, name, degree)
        story.append(picture(series_chart(chart_data, f"{name}: daily output", colors_by_mine.get(name, TOTAL_COLOR), degree)))
        found = anomalies[anomalies["mine"] == name]
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph(f"{len(found)} anomalies in {escape(name)}.", TEXT))
        details = day_details(daily[name], window)
        trend = chart_data.set_index("date")["trend"]
        for day, row in found.iterrows():
            numbers = details.loc[day]
            section = [
                Paragraph(f"{escape(name)}, {day:%Y-%m-%d} ({day:%A})", SMALL_HEADING),
                table([
                    ["Flagged by", "Output", "Z-score", f"{window}-day average", "From average", "Trend"],
                    [", ".join(test for test in tests if row[test]), f"{row['output']:,.2f}", f"{numbers['z_score']:+.2f}",
                     f"{numbers['average']:,.2f}", f"{numbers['distance']:+.1f}%", f"{trend[day]:,.2f}"],
                ], [56 * mm, 22 * mm, 20 * mm, 26 * mm, 24 * mm, 22 * mm]),
            ]
            story.append(KeepTogether(section))

    pdf = io.BytesIO()
    document = SimpleDocTemplate(pdf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                                 title="Mining Ops Report")
    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return pdf.getvalue()