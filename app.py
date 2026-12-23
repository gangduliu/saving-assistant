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

st.set_page_config(
    page_title="Savings & DCA Assistant",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.session_state.setdefault("target_amount", 500_000.0)
st.session_state.setdefault("initial_amount", 50_000.0)
inject_teal_theme()

st.title("Savings & DCA Assistant")
st.caption("Enter a target balance and starting principal to generate monthly contribution schedules across horizons and returns.")

with st.container(border=True):
    c1, c2 = st.columns(2)
    with c1:
        target = st.number_input("🎯 Target Amount", 1000.0, 100_000_000.0, step=50_000.0, format="%.0f", key="target_amount")
        for col, label, val in zip(st.columns(3), ["$500K", "$1M", "$3M"], [500_000.0, 1_000_000.0, 3_000_000.0]):
            col.button(label, key=f"t_{label}", use_container_width=True, on_click=lambda v=val: st.session_state.update({"target_amount": v}))
    with c2:
        initial = st.number_input("🌱 Initial Investment", 0.0, 100_000_000.0, step=10_000.0, format="%.0f", key="initial_amount")
        for col, label, val in zip(st.columns(3), ["$0", "$50K", "$200K"], [0.0, 50_000.0, 200_000.0]):
            col.button(label, key=f"i_{label}", use_container_width=True, on_click=lambda v=val: st.session_state.update({"initial_amount": v}))

m1, m2, m3 = st.columns(3)
m1.metric("Target Amount", f"${target:,.0f}")
m2.metric("Initial Investment", f"${initial:,.0f}")
m3.metric("Initial Principal Gap", f"${max(0.0, target - initial):,.0f}")

st.divider()

df_pmt = build_pmt_matrix(target, initial)
st.subheader("📊 Monthly Contribution Matrix")
st.dataframe(df_pmt.style.apply(style_pmt_matrix, axis=None).format(format_pmt_cell), use_container_width=True)
st.download_button("📥 Download Matrix (CSV)", build_csv_bytes(df_pmt), f"savings_plan_{int(target)}.csv", "text/csv")

st.subheader("🧱 Funding Source Breakdown")
rate_label = st.radio(
    "Select Annual Return",
    list(RATE_MAP.keys()),
    index=3,  # default "8%"
    horizontal=True,
)
rate = RATE_MAP[rate_label]
st.plotly_chart(build_single_chart(target, initial, rate_label, rate), use_container_width=True)

horizon_cols = st.columns(3)
for col, (label, value, ratio_text) in zip(horizon_cols, summarize_horizon_metrics(target, initial, rate)):
    col.metric(label, value, ratio_text)

st.divider()
st.info("End-of-period monthly contributions are solved via compound math; scenarios where initial principal exceeds the target are marked 'No PMT needed'. Inflation, taxes, and trading costs are excluded.")