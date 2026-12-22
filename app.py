import streamlit as st

from charts import build_single_chart
from finance import (
    RATE_MAP,
    build_csv_bytes,
    build_pmt_matrix,
    format_pmt_cell,
    summarize_horizon_metrics,
)
from theme import inject_teal_theme, style_pmt_matrix

st.set_page_config(page_title="储蓄与定投助手", page_icon="💰", layout="wide", initial_sidebar_state="collapsed")
st.session_state.setdefault("target_amount", 500_000.0)
st.session_state.setdefault("initial_amount", 50_000.0)
inject_teal_theme()

st.title("储蓄与定投助手")
st.caption("输入目标金额与初始本金，生成不同投资周期与年化收益率下的每月定投计划表")

with st.container(border=True):
    c1, c2 = st.columns(2)
    with c1:
        target = st.number_input("🎯 目标金额 (元)", 1000.0, 100_000_000.0, step=50_000.0, format="%.0f", key="target_amount")
        for col, label, val in zip(st.columns(3), ["50万", "100万", "300万"], [500_000.0, 1_000_000.0, 3_000_000.0]):
            col.button(label, key=f"t_{label}", use_container_width=True, on_click=lambda v=val: st.session_state.update({"target_amount": v}))
    with c2:
        initial = st.number_input("🌱 初始投资额 (元)", 0.0, 100_000_000.0, step=10_000.0, format="%.0f", key="initial_amount")
        for col, label, val in zip(st.columns(3), ["0", "5万", "20万"], [0.0, 50_000.0, 200_000.0]):
            col.button(label, key=f"i_{label}", use_container_width=True, on_click=lambda v=val: st.session_state.update({"initial_amount": v}))

m1, m2, m3 = st.columns(3)
m1.metric("目标金额", f"¥ {target:,.0f}")
m2.metric("初始投资额", f"¥ {initial:,.0f}")
m3.metric("初始本金缺口", f"¥ {max(0.0, target - initial):,.0f}")

st.divider()

df_pmt = build_pmt_matrix(target, initial)
st.subheader("📊 每月定投金额测算表（单位：元）")
st.dataframe(df_pmt.style.apply(style_pmt_matrix, axis=None).format(format_pmt_cell), use_container_width=True)
st.download_button("📥 下载测算表 (CSV)", build_csv_bytes(df_pmt), f"savings_plan_{int(target)}.csv", "text/csv")

st.subheader("🧱 资金来源拆解")
rate_label = st.segmented_control("选择年化收益率", list(RATE_MAP.keys()), default="8%") or "8%"
rate = RATE_MAP[rate_label]
st.plotly_chart(build_single_chart(target, initial, rate_label, rate), use_container_width=True)

horizon_cols = st.columns(3)
for col, (label, value, ratio_text) in zip(horizon_cols, summarize_horizon_metrics(target, initial, rate)):
    col.metric(label, value, ratio_text)

st.divider()
st.info("期末定投按月复利反推；初始本金滚超目标记为「无需定投 / 免投」。未计入通胀、税费与交易成本。")