import altair as alt

SURFACE = "#ffffff"
INK = "#191919EB"
SOFT_INK = "#6C6868"
GRID = "#e9e6e6"
AXIS = "#bab7b7"
ANOMALY = "#e12f2f"
TOTAL_COLOR = "#666666"
MINE_COLORS = ["#257de0", "#f47230", "#048e73", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]


def mine_colors(mines):
    #one fixed color per mine; the palette has 8 colors, so with more mines the last ones share one gray
    keep = len(MINE_COLORS) if len(mines) <= len(MINE_COLORS) else len(MINE_COLORS) - 1
    return {name: MINE_COLORS[i] if i < keep else AXIS for i, name in enumerate(mines)}


def style(chart, title, subtitle):
    # similar quiet look for every chart: white surface, thin gray grid, gray axis text
    title = alt.TitleParams(title, subtitle=subtitle, anchor="start", color=INK, subtitleColor=SOFT_INK)
    return (
        chart.properties(title=title, height=320)
        .configure(background=SURFACE)
        .configure_view(stroke=None)
        .configure_axis(grid=False, domainColor=AXIS, tickColor=AXIS, labelColor=SOFT_INK, titleColor=SOFT_INK, titleFontWeight="normal")
        .configure_axisY(grid=True, gridColor=GRID, domain=False, ticks=False)
        .configure_legend(orient="top", title=None, labelColor=SOFT_INK, symbolType="square")
    )


def series_chart(table, title, color, degree, kind="Line"):
    # table columns: date, output, trend, anomaly (True/False), tests (text)
    days = alt.X("yearmonthdate(date):T", title=None, axis=alt.Axis(format="%b %d"))
    base = alt.Chart(table).encode(x=days.bandPosition(0.5))
    if kind == "Bar":
        main = alt.Chart(table).mark_bar(color=color, width=alt.RelativeBandSize(0.75), cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=days, y=alt.Y("output:Q", title="Output"))
    else:
        main = base.mark_line(strokeWidth=2, color=color).encode(y=alt.Y("output:Q", title="Output"))
    trend = base.mark_line(strokeWidth=1.5, strokeDash=[6, 4], color=INK).encode(y="trend:Q")
    marks = base.transform_filter("datum.anomaly").mark_point(
        shape="diamond", size=110, filled=True, opacity=1, color=ANOMALY, stroke=SURFACE, strokeWidth=2,
        yOffset=-9 if kind == "Bar" else 0).encode(y="output:Q")
    # a thin vertical line follows the mouse and shows the numbers of the nearest day
    hover = alt.selection_point(fields=["date"], nearest=True, on="pointerover", empty=False, clear="pointerout")
    rule = base.mark_rule(color=AXIS).encode(
        opacity=alt.condition(hover, alt.value(1), alt.value(0)),
        tooltip=[alt.Tooltip("date:T", format="%Y-%m-%d"), alt.Tooltip("output:Q", format=".2f"),
                 alt.Tooltip("trend:Q", format=".2f"), alt.Tooltip("tests:N", title="anomaly tests")],
    ).add_params(hover)
    subtitle = f"Dashed line: polynomial trend, degree {degree}. Red diamonds: anomalies (at least one test)."
    return style(alt.layer(main, trend, rule, marks), title, subtitle)


def stacked_chart(tall, total, title, colors, degree):
    # tall columns: date, mine, output, order ; total: the same table as in series_chart, for the Total column
    names = list(tall["mine"].unique())
    days = alt.X("yearmonthdate(date):T", title=None, axis=alt.Axis(format="%b %d"))
    bars = alt.Chart(tall).transform_joinaggregate(total="sum(output)", groupby=["date"]).mark_bar(
        width=alt.RelativeBandSize(0.75), stroke=SURFACE, strokeWidth=1).encode(
        x=days,
        y=alt.Y("output:Q", title="Output"),
        color=alt.Color("mine:N", scale=alt.Scale(domain=names, range=[colors.get(name, AXIS) for name in names])),
        order=alt.Order("order:Q"),
        tooltip=[alt.Tooltip("date:T", format="%Y-%m-%d"), alt.Tooltip("mine:N"),
                 alt.Tooltip("output:Q", format=".2f"), alt.Tooltip("total:Q", format=".2f")],
    )
    base = alt.Chart(total).encode(x=days.bandPosition(0.5))
    trend = base.mark_line(strokeWidth=1.5, strokeDash=[6, 4], color=INK).encode(y="trend:Q")
    marks = base.transform_filter("datum.anomaly").mark_point(
        shape="diamond", size=110, filled=True, opacity=1, color=ANOMALY, stroke=SURFACE, strokeWidth=2, yOffset=-9).encode(
        y="output:Q",
        tooltip=[alt.Tooltip("date:T", format="%Y-%m-%d"), alt.Tooltip("output:Q", format=".2f", title="total"),
                 alt.Tooltip("tests:N", title="anomaly tests")])
    subtitle = f"Dashed line: polynomial trend of the total, degree {degree}. Red diamonds: anomalies in the total."
    return style(alt.layer(bars, trend, marks), title, subtitle)