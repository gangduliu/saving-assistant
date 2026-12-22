import plotly.graph_objects as go

from finance import calculate_monthly_pmt, compute_breakdown_series, format_compact_pmt

BAR_COLORS = ("#0F766E", "#14B8A6", "#5EEAD4")
BAR_NAMES = ("初始本金", "累计定投", "复利增值")


def _format_total_label(total: int) -> str:
    if total >= 100_000_000:
        return f"¥{round(total / 100_000_000):,}亿"
    if total >= 10_000:
        return f"¥{round(total / 10_000):,}万"
    return f"¥{total:,}"


def build_single_chart(target_fv: float, initial_pv: float, label: str, rate: float) -> go.Figure:
    labels, init_p, contrib_p, interest_p, pmt_texts, _ = compute_breakdown_series(target_fv, initial_pv, rate)
    init_int = [round(v) for v in init_p]
    contrib_int = [round(v) for v in contrib_p]
    interest_int = [round(v) for v in interest_p]
    totals_int = [i + c + g for i, c, g in zip(init_int, contrib_int, interest_int)]

    hover = [
        f"{label} · {lbl}<br>月定投：{pmt}<br>本金：¥{i:,}｜定投：¥{c:,}｜复利：¥{g:,}<extra></extra>"
        for lbl, pmt, i, c, g in zip(labels, pmt_texts, init_int, contrib_int, interest_int)
    ]

    fig = go.Figure()
    for idx, (name, vals, color) in enumerate(zip(BAR_NAMES, (init_int, contrib_int, interest_int), BAR_COLORS)):
        fig.add_trace(
            go.Bar(
                name=name,
                x=labels,
                y=vals,
                width=0.45,
                marker_color=color,
                hovertemplate=hover if idx == 0 else None,
            )
        )

    for x_lbl, tot, pmt in zip(labels, totals_int, pmt_texts):
        text = "免投" if pmt == "无需定投" else _format_total_label(tot)
        fig.add_annotation(
            x=x_lbl,
            y=tot,
            text=text,
            showarrow=False,
            yshift=10,
            font={"size": 12},
        )

    fig.add_hline(
        y=target_fv,
        line_dash="dash",
        line_width=1.4,
        annotation_text=f"目标 ¥{round(target_fv):,}",
        annotation_position="top right",
    )
    pmt_5y = calculate_monthly_pmt(target_fv, initial_pv, rate, 5)
    summary = "免投" if pmt_5y <= 0 else f"5年约{format_compact_pmt(pmt_5y)}"
    fig.update_layout(
        title=f"{label} 年化拆解（{summary}）",
        barmode="stack",
        bargap=0.5,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=440,
        margin={"l": 16, "r": 16, "t": 68, "b": 16},
        legend={"orientation": "h", "y": 1.12, "x": 1, "xanchor": "right"},
    )
    fig.update_yaxes(tickformat=",", range=[0, max([target_fv, *totals_int]) * 1.24])
    return fig