import plotly.graph_objects as go
from plotly.subplots import make_subplots

from finance import calculate_monthly_pmt, compute_breakdown_series, format_compact_pmt

BAR_COLORS = ("#0F766E", "#14B8A6", "#5EEAD4")
BAR_NAMES = ("初始本金", "累计定投", "复利增值")


def _add_bars(fig, labels, series, rate_label, pmt_texts, row=None, col=None, show_legend=True):
    init_p, contrib_p, interest_p = series
    hover = [
        f"{rate_label} · {lbl}<br>月定投：{pmt}<br>本金：¥{i:,.0f}｜定投：¥{c:,.0f}｜复利：¥{g:,.0f}<extra></extra>"
        for lbl, pmt, i, c, g in zip(labels, pmt_texts, init_p, contrib_p, interest_p)
    ]
    for idx, (name, vals, color) in enumerate(zip(BAR_NAMES, (init_p, contrib_p, interest_p), BAR_COLORS)):
        kw = {"row": row, "col": col} if row else {}
        fig.add_trace(
            go.Bar(
                name=name,
                x=labels,
                y=vals,
                marker_color=color,
                showlegend=show_legend,
                legendgroup=name,
                hovertemplate=hover if idx == 0 else None,
            ),
            **kw,
        )


def build_single_chart(target_fv: float, initial_pv: float, label: str, rate: float) -> go.Figure:
    labels, init_p, contrib_p, interest_p, pmt_texts, totals = compute_breakdown_series(target_fv, initial_pv, rate)
    fig = go.Figure()
    _add_bars(fig, labels, (init_p, contrib_p, interest_p), label, pmt_texts)

    for x_lbl, tot, pmt in zip(labels, totals, pmt_texts):
        if pmt == "无需定投":
            fig.add_annotation(x=x_lbl, y=tot, text="免投", showarrow=False, yshift=8)

    fig.add_hline(
        y=target_fv,
        line_dash="dash",
        line_width=1.4,
        annotation_text=f"目标 ¥{target_fv:,.0f}",
        annotation_position="top right",
    )
    pmt_5y = calculate_monthly_pmt(target_fv, initial_pv, rate, 5)
    summary = "免投" if pmt_5y <= 0 else f"5年约{format_compact_pmt(pmt_5y)}"
    fig.update_layout(
        title=f"{label} 年化拆解（{summary}）",
        barmode="stack",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=420,
        margin={"l": 16, "r": 16, "t": 60, "b": 16},
        legend={"orientation": "h", "y": 1.12, "x": 1, "xanchor": "right"},
    )
    fig.update_yaxes(tickformat=",", range=[0, max([target_fv, *totals]) * 1.18])
    return fig


def build_tiers_chart(target_fv: float, initial_pv: float, tiers) -> go.Figure:
    titles, cache = [], []
    max_y = target_fv
    for name, label, rate in tiers:
        pmt_5y = calculate_monthly_pmt(target_fv, initial_pv, rate, 5)
        summary = "免投" if pmt_5y <= 0 else f"5年约{format_compact_pmt(pmt_5y)}"
        titles.append(f"{name} {label} · {summary}")
        data = compute_breakdown_series(target_fv, initial_pv, rate)
        cache.append(data)
        max_y = max(max_y, max(data[-1]))

    fig = make_subplots(rows=1, cols=len(tiers), subplot_titles=titles, shared_yaxes=True, horizontal_spacing=0.06)
    for col, ((_, label, _), (labels, init_p, contrib_p, interest_p, pmt_texts, totals)) in enumerate(zip(tiers, cache), 1):
        _add_bars(fig, labels, (init_p, contrib_p, interest_p), label, pmt_texts, row=1, col=col, show_legend=col == 1)
        for x_lbl, tot, pmt in zip(labels, totals, pmt_texts):
            if pmt == "无需定投":
                fig.add_annotation(x=x_lbl, y=tot, text="免投", showarrow=False, yshift=8, row=1, col=col)
        fig.add_hline(y=target_fv, line_dash="dash", line_width=1.2, row=1, col=col)

    fig.update_layout(
        barmode="stack",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=420,
        margin={"l": 16, "r": 16, "t": 68, "b": 16},
        legend={"orientation": "h", "y": 1.15, "x": 1, "xanchor": "right"},
    )
    fig.update_yaxes(tickformat=",", range=[0, max_y * 1.18])
    return fig