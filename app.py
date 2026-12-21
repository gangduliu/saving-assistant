import math
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from matplotlib.colors import LinearSegmentedColormap

# 页面基础配置（顶部输入为主，默认收起侧边栏）
st.set_page_config(
    page_title="储蓄与定投助手",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="collapsed",
)

TEAL_CMAP = LinearSegmentedColormap.from_list("custom_teal", ["#F0FDFA", "#0F766E"])


def detect_theme_mode() -> str:
    """跟随 Streamlit 自带主题切换（light / dark），不可用时回退 light。"""
    try:
        theme_type = getattr(getattr(st.context, "theme", None), "type", None)
        if theme_type in ("light", "dark"):
            return theme_type
    except Exception:
        pass
    return "light"


def get_theme_palette(mode: str) -> dict[str, str]:
    if mode == "dark":
        return {
            "title": "#2DD4BF",
            "subtitle": "#94A3B8",
            "preset_label": "#CBD5E1",
            "metric": "#2DD4BF",
            "grid": "rgba(148, 163, 184, 0.22)",
            "axis_text": "#CBD5E1",
            "subplot_title": "#E2E8F0",
            "bar_text": "#5EEAD4",
            "target_line": "#94A3B8",
            "target_text": "#F8FAFC",
            "target_badge": "#0F172A",
            "target_border": "rgba(148, 163, 184, 0.55)",
            "legend_text": "#E2E8F0",
            "init_bar": "#0F766E",
            "contrib_bar": "#14B8A6",
            "interest_bar": "#5EEAD4",
        }
    return {
        "title": "#0F766E",
        "subtitle": "#475569",
        "preset_label": "#475569",
        "metric": "#0F766E",
        "grid": "#E2E8F0",
        "axis_text": "#334155",
        "subplot_title": "#0F172A",
        "bar_text": "#0F766E",
        "target_line": "#334155",
        "target_text": "#1E293B",
        "target_badge": "#FFFFFF",
        "target_border": "rgba(51, 65, 85, 0.30)",
        "legend_text": "#0F172A",
        "init_bar": "#0F766E",
        "contrib_bar": "#14B8A6",
        "interest_bar": "#99F6E4",
    }


def calculate_monthly_pmt(
    target_fv: float,
    initial_pv: float,
    annual_rate: float,
    years: int,
) -> float:
    """
    计算达成目标金额所需的每月期末定投金额 (PMT)。
    若初始投资在复利滚存后已超过目标金额，则返回 0.0。
    """
    months = years * 12
    monthly_rate = annual_rate / 12.0

    fv_initial = initial_pv * ((1 + monthly_rate) ** months)
    remaining_fv = target_fv - fv_initial

    if remaining_fv <= 0:
        return 0.0

    if monthly_rate == 0:
        return remaining_fv / months

    annuity_factor = ((1 + monthly_rate) ** months - 1) / monthly_rate
    return remaining_fv / annuity_factor


def style_pmt_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """
    为定投矩阵生成自定义青绿渐变与「无需定投」高亮样式，
    底层保持数值/NaN，避免字符串污染样式与排序。
    """
    styles = pd.DataFrame("", index=df.index, columns=df.columns)
    numeric_vals = df.to_numpy(dtype=float)
    valid_mask = ~np.isnan(numeric_vals)

    if not np.any(valid_mask):
        styles.loc[:, :] = (
            "background-color: #ECFDF5; color: #0F766E; font-weight: 600;"
        )
        return styles

    vmin = float(np.nanmin(numeric_vals))
    vmax = float(np.nanmax(numeric_vals))
    span = vmax - vmin

    for r in range(df.shape[0]):
        for c in range(df.shape[1]):
            val = numeric_vals[r, c]
            if np.isnan(val):
                styles.iloc[r, c] = (
                    "background-color: #ECFDF5; color: #0F766E; font-weight: 600;"
                )
            else:
                norm = 0.5 if span == 0 else (val - vmin) / span
                rgba = TEAL_CMAP(norm)
                hex_bg = "#{:02x}{:02x}{:02x}".format(
                    int(rgba[0] * 255),
                    int(rgba[1] * 255),
                    int(rgba[2] * 255),
                )
                text_color = "#FFFFFF" if norm > 0.62 else "#0F172A"
                styles.iloc[r, c] = (
                    f"background-color: {hex_bg}; color: {text_color};"
                )
    return styles


def format_pmt_cell(val: float) -> str:
    if pd.isna(val):
        return "无需定投"
    return f"{val:,.0f}"


def format_compact_pmt(pmt: float) -> str:
    if pmt <= 0:
        return "免投"
    if pmt >= 10_000:
        return f"¥{pmt / 10_000:.1f}w/m"
    return f"¥{pmt:,.0f}/m"


def build_multi_rate_breakdown_chart(
    target_fv: float,
    initial_pv: float,
    selected_rates: list[tuple[str, float]],
    years_list: list[int],
    palette: dict[str, str],
) -> go.Figure:
    """
    多档年化收益率资金来源拆解（堆叠柱状图 + 目标参考线）。
    当选中超过 4 档时自动分成 2 行子图；禁用默认主题抢色，显式统一文字对比度。
    """
    is_dark = palette["subplot_title"] == "#E2E8F0"
    n_rates = len(selected_rates)
    n_rows = 2 if n_rates > 4 else 1
    n_cols = math.ceil(n_rates / n_rows) if n_rows == 2 else n_rates
    labels = [f"{y}年" for y in years_list]

    subplot_titles = []
    for rate_label, annual_rate in selected_rates:
        pmt_5y = calculate_monthly_pmt(target_fv, initial_pv, annual_rate, 5)
        summary = "免投" if pmt_5y <= 0 else f"5年约{format_compact_pmt(pmt_5y)}"
        subplot_titles.append(f"{rate_label} · {summary}")

    if n_rows == 2 and len(subplot_titles) < n_rows * n_cols:
        subplot_titles.extend([""] * (n_rows * n_cols - len(subplot_titles)))

    fig = make_subplots(
        rows=n_rows,
        cols=n_cols,
        subplot_titles=subplot_titles,
        shared_yaxes=True,
        horizontal_spacing=0.09 if n_rows == 2 else 0.07,
        vertical_spacing=0.24 if n_rows == 2 else 0.10,
    )

    max_y = target_fv
    for idx, (rate_label, annual_rate) in enumerate(selected_rates):
        row = (idx // n_cols) + 1 if n_rows == 2 else 1
        col = (idx % n_cols) + 1 if n_rows == 2 else idx + 1

        monthly_rate = annual_rate / 12.0
        init_parts, contrib_parts, interest_parts, pmt_texts = [], [], [], []

        for y in years_list:
            months = y * 12
            fv_initial = initial_pv * ((1 + monthly_rate) ** months)
            pmt = calculate_monthly_pmt(target_fv, initial_pv, annual_rate, y)
            total_contrib = pmt * months

            if fv_initial >= target_fv:
                init_parts.append(fv_initial)
                contrib_parts.append(0.0)
                interest_parts.append(0.0)
                pmt_texts.append("无需定投")
            else:
                fv_contrib = (
                    pmt * (((1 + monthly_rate) ** months - 1) / monthly_rate)
                    if monthly_rate > 0
                    else total_contrib
                )
                final_val = fv_initial + fv_contrib
                total_principal = initial_pv + total_contrib
                interest_gain = max(0.0, final_val - total_principal)

                init_parts.append(initial_pv)
                contrib_parts.append(total_contrib)
                interest_parts.append(interest_gain)
                pmt_texts.append(f"¥{pmt:,.0f}/月")

        totals = [
            init_parts[i] + contrib_parts[i] + interest_parts[i]
            for i in range(len(years_list))
        ]
        max_y = max(max_y, max(totals))

        show_legend = idx == 0
        custom_hover = [
            (
                f"{rate_label} · {lbl}<br>月定投：{pmt_txt}"
                f"<br>初始本金部分：¥{init_v:,.0f}"
                f"<br>累计定投：¥{contrib_v:,.0f}"
                f"<br>复利增值：¥{int_v:,.0f}<extra></extra>"
            )
            for lbl, pmt_txt, init_v, contrib_v, int_v in zip(
                labels, pmt_texts, init_parts, contrib_parts, interest_parts
            )
        ]

        fig.add_trace(
            go.Bar(
                name="初始本金（超额含复利）",
                x=labels,
                y=init_parts,
                marker_color=palette["init_bar"],
                showlegend=show_legend,
                legendgroup="init",
                customdata=pmt_texts,
                hovertemplate=custom_hover,
            ),
            row=row,
            col=col,
        )
        fig.add_trace(
            go.Bar(
                name="累计定投本金",
                x=labels,
                y=contrib_parts,
                marker_color=palette["contrib_bar"],
                showlegend=show_legend,
                legendgroup="contrib",
                hovertemplate=f"{rate_label} · %{{x}}<br>累计定投：¥%{{y:,.0f}}<extra></extra>",
            ),
            row=row,
            col=col,
        )
        fig.add_trace(
            go.Bar(
                name="复利增值",
                x=labels,
                y=interest_parts,
                marker_color=palette["interest_bar"],
                showlegend=show_legend,
                legendgroup="interest",
                hovertemplate=f"{rate_label} · %{{x}}<br>复利增值：¥%{{y:,.0f}}<extra></extra>",
            ),
            row=row,
            col=col,
        )

        # 仅在「无需定投」时补极短标记，其余由悬停展示，减少柱顶拥挤
        for x_lbl, total_h, pmt_txt in zip(labels, totals, pmt_texts):
            if pmt_txt == "无需定投":
                fig.add_annotation(
                    x=x_lbl,
                    y=total_h,
                    text="免投",
                    showarrow=False,
                    yshift=6,
                    font={"size": 10, "color": palette["bar_text"]},
                    row=row,
                    col=col,
                )

    # 先统一所有子图标题颜色（make_subplots 默认生成的 annotations）
    fig.update_annotations(font={"size": 11, "color": palette["subplot_title"]})

    # 每行子图绘制目标金额虚线；标签放最右侧并加适配主题的底色
    for r in range(1, n_rows + 1):
        row_slots = [
            (r - 1) * n_cols + c
            for c in range(n_cols)
            if (r - 1) * n_cols + c < n_rates
        ]
        if not row_slots:
            continue

        yref = "y" if r == 1 else f"y{(r - 1) * n_cols + 1}"
        for slot_idx in row_slots:
            xref = "x" if slot_idx == 0 else f"x{slot_idx + 1}"
            fig.add_shape(
                type="line",
                xref=xref,
                yref=yref,
                x0=-0.5,
                x1=len(labels) - 0.5,
                y0=target_fv,
                y1=target_fv,
                line={"dash": "dash", "color": palette["target_line"], "width": 1.4},
            )

        last_slot = row_slots[-1]
        last_xref = "x" if last_slot == 0 else f"x{last_slot + 1}"
        fig.add_annotation(
            xref=last_xref,
            yref=yref,
            x=len(labels) - 0.45,
            y=target_fv,
            text=f"目标 ¥{target_fv:,.0f}",
            showarrow=False,
            xanchor="right",
            yshift=14,
            bgcolor=palette["target_badge"],
            bordercolor=palette["target_border"],
            borderwidth=1,
            borderpad=3,
            font={"size": 10, "color": palette["target_text"]},
        )

    fig.update_layout(
        template="plotly_dark" if is_dark else "plotly_white",
        barmode="stack",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": palette["axis_text"]},
        height=780 if n_rows == 2 else 460,
        margin={"l": 24, "r": 24, "t": 75 if n_rows == 2 else 65, "b": 24},
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.10 if n_rows == 2 else 1.14,
            "xanchor": "right",
            "x": 1,
            "bgcolor": "rgba(0,0,0,0)",
            "font": {"size": 11, "color": palette["legend_text"]},
        },
    )
    fig.update_xaxes(
        tickfont={"size": 10, "color": palette["axis_text"]},
        showline=False,
    )
    fig.update_yaxes(
        gridcolor=palette["grid"],
        tickformat=",",
        tickfont={"size": 10, "color": palette["axis_text"]},
        range=[0, max_y * 1.22],
    )
    return fig


def set_target_preset(amount: float) -> None:
    st.session_state["target_amount"] = float(amount)


def set_initial_preset(amount: float) -> None:
    st.session_state["initial_amount"] = float(amount)


# 初始化 session_state（默认目标 50 万、初始本金 5 万）
if "target_amount" not in st.session_state:
    st.session_state["target_amount"] = 500_000.0
if "initial_amount" not in st.session_state:
    st.session_state["initial_amount"] = 50_000.0

palette = get_theme_palette(detect_theme_mode())

# 简洁高对比度青绿色系样式（跟随 Streamlit 自带主题）
st.markdown(
    f"""
    <style>
    .main-title {{
        color: {palette["title"]};
        font-size: 2rem;
        font-weight: 700;
        margin-bottom: 0.2rem;
    }}
    .sub-title {{
        color: {palette["subtitle"]};
        font-size: 0.95rem;
        margin-bottom: 1.2rem;
    }}
    div[data-testid="stMetricValue"] {{
        color: {palette["metric"]};
    }}
    .preset-label {{
        font-size: 0.85rem;
        color: {palette["preset_label"]};
        margin-bottom: 0.35rem;
        font-weight: 500;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# --- 主界面头部与顶部参数输入区 ---
st.markdown('<div class="main-title">储蓄与定投助手</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">输入目标金额与初始本金，生成不同投资周期与年化收益率下的每月定投计划表</div>',
    unsafe_allow_html=True,
)

with st.container(border=True):
    in_col1, in_col2 = st.columns([1.2, 1.2])
    with in_col1:
        target_amount = st.number_input(
            "🎯 目标金额 (元)",
            min_value=1000.0,
            max_value=100_000_000.0,
            step=50_000.0,
            format="%.0f",
            key="target_amount",
        )
        st.markdown('<div class="preset-label">目标快捷预设</div>', unsafe_allow_html=True)
        p_col1, p_col2, p_col3 = st.columns(3)
        with p_col1:
            st.button(
                "50万",
                key="target_preset_50",
                use_container_width=True,
                on_click=set_target_preset,
                args=(500_000.0,),
            )
        with p_col2:
            st.button(
                "100万",
                key="target_preset_100",
                use_container_width=True,
                on_click=set_target_preset,
                args=(1_000_000.0,),
            )
        with p_col3:
            st.button(
                "300万",
                key="target_preset_300",
                use_container_width=True,
                on_click=set_target_preset,
                args=(3_000_000.0,),
            )
    with in_col2:
        initial_amount = st.number_input(
            "🌱 初始投资额 (元)",
            min_value=0.0,
            max_value=100_000_000.0,
            step=10_000.0,
            format="%.0f",
            key="initial_amount",
        )
        st.markdown('<div class="preset-label">本金快捷预设</div>', unsafe_allow_html=True)
        i_col1, i_col2, i_col3 = st.columns(3)
        with i_col1:
            st.button(
                "0",
                key="initial_preset_0",
                use_container_width=True,
                on_click=set_initial_preset,
                args=(0.0,),
            )
        with i_col2:
            st.button(
                "5万",
                key="initial_preset_5",
                use_container_width=True,
                on_click=set_initial_preset,
                args=(50_000.0,),
            )
        with i_col3:
            st.button(
                "20万",
                key="initial_preset_20",
                use_container_width=True,
                on_click=set_initial_preset,
                args=(200_000.0,),
            )

# 核心指标概览
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("目标金额", f"¥ {target_amount:,.0f}")
with col2:
    st.metric("初始投资额", f"¥ {initial_amount:,.0f}")
with col3:
    gap = max(0.0, target_amount - initial_amount)
    st.metric("初始本金缺口", f"¥ {gap:,.0f}")

st.markdown("---")

# 定义固定周期与收益率
years_list = [1, 3, 5, 10, 20]
rates_list = [0.01, 0.03, 0.05, 0.08, 0.10, 0.12, 0.15]
rate_map = {f"{int(r * 100)}%": r for r in rates_list}

# 底层保持 float + np.nan（无需定投记为 NaN，便于排序与样式控制）
matrix_data = {}
for rate in rates_list:
    col_name = f"{rate * 100:.0f}%"
    values = []
    for y in years_list:
        pmt = calculate_monthly_pmt(target_amount, initial_amount, rate, y)
        values.append(np.nan if pmt <= 0 else pmt)
    matrix_data[col_name] = values

df_pmt = pd.DataFrame(matrix_data, index=[f"{y}年" for y in years_list])
df_pmt.index.name = "投资期限"

# --- 定投矩阵表 ---
st.subheader("📊 每月定投金额测算表（单位：元）")
styled_pmt = df_pmt.style.apply(style_pmt_matrix, axis=None).format(
    {col: format_pmt_cell for col in df_pmt.columns} # type: ignore
)
st.dataframe(styled_pmt, use_container_width=True)

# --- CSV 导出 ---
df_export = df_pmt.round(2).astype(object).where(df_pmt.notna(), "无需定投")
csv_data = df_export.to_csv().encode("utf-8-sig")
st.download_button(
    label="📥 下载测算表 (CSV)",
    data=csv_data,
    file_name=f"savings_plan_target_{int(target_amount)}.csv",
    mime="text/csv",
)

# --- 多档收益率资金来源拆解 ---
st.subheader("🧱 多档收益率资金来源拆解")
selected_labels = st.multiselect(
    "选择要对比的年化收益率（可多选，超过 4 档自动分 2 行）",
    options=list(rate_map.keys()),
    default=["5%", "8%", "12%"],
)

if not selected_labels:
    st.warning("请至少选择 1 档年化收益率以显示拆解图。")
else:
    ordered_selected = [
        (lbl, rate_map[lbl]) for lbl in rate_map if lbl in selected_labels
    ]
    st.plotly_chart(
        build_multi_rate_breakdown_chart(
            target_amount, initial_amount, ordered_selected, years_list, palette
        ),
        use_container_width=True,
        theme=None,
    )

# --- 关键提示 ---
st.markdown("---")
st.info(
    "**关键提示**\n"
    "- **无需定投 / 免投**：表示初始投资额按对应月复利滚存到期后已超过目标金额，无需额外定投；矩阵表底层以 `NaN` 保留以维持排序与样式稳定。\n"
    "- **计息口径**：默认采用期末定投（每月底存入、下月计息）按月复利计算。\n"
    "- **假设边界**：忽略通胀、股息/资本利得预扣税、外汇点差与买卖佣金，高收益率档位仅作压力测试参考。"
)