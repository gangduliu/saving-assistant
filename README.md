# Savings & DCA Assistant

A lightweight Streamlit web app for compound savings and dollar-cost averaging (DCA) planning. Enter a target balance and starting principal to generate a monthly contribution matrix across investment horizons and annual returns, export it to CSV, and inspect an interactive single-rate funding source breakdown with 5Y / 10Y / 20Y summary metrics.

- **Repository:** https://github.com/gangduliu/saving-assistant
- **Overview & Notes:** https://buymeacoffee.com/qingning618/saving-assistant-run-numbers-before-you-save

## Features

- **Quick Presets & Inputs:** Target balance and starting principal inputs with one-click preset buttons and gap KPIs.
- **Monthly Contribution Matrix:** Multi-horizon (`1Y`, `3Y`, `5Y`, `10Y`, `20Y`) by annual return (`1%`–`15%`) table with teal gradient styling, `No PMT needed` highlights, and UTF-8 BOM CSV export.
- **Funding Source Breakdown:** Interactive stacked bar chart (`width=0.45`) with integer formatting across bars, hover templates, target line, and top-of-bar totals/exempt labels.
- **Horizon Summary Cards:** 5-year, 10-year, and 20-year monthly contribution cards paired with compounding share deltas.
- **Teal Visual System:** Custom `#0F766E` accent styling across headings, metrics, inputs, buttons, and `st.segmented_control` states.

## Project Structure

```text
saving-assistant/
├── app.py       # Layout, inputs, session state, theme injection, matrix, chart, and metrics
├── finance.py   # Compound PMT solver, matrix builder, horizon summaries, and CSV export
├── charts.py    # Plotly stacked funding-source breakdown chart
└── theme.py     # Teal CSS injection and matrix gradient styling