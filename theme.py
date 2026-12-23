import numpy as np
import pandas as pd
import streamlit as st
from matplotlib.colors import LinearSegmentedColormap

TEAL_CMAP = LinearSegmentedColormap.from_list("custom_teal", ["#F0FDFA", "#0F766E"])


def inject_teal_theme() -> None:
    """Inject teal accent CSS compatible with Streamlit heading containers."""
    st.markdown(
        """
        <style>
        :root { --primary-color: #0F766E; }
        [data-testid="stHeading"] h1,
        [data-testid="stHeading"] h3,
        [data-testid="stHeading"] h1 *,
        [data-testid="stHeading"] h3 *,
        h1,
        h3 {
            color: #0F766E !important;
        }
        [data-testid="stMetricValue"] {
            color: #0F766E !important;
        }
        [data-testid="stRadio"] [data-testid="stRadioOption"][data-selected="true"] > span + div > div:first-child {
            background-color: #0F766E !important;
            border-color: #0F766E !important;
        }
        [data-testid="stRadio"] [data-testid="stRadioOption"][data-selected="true"] [data-testid="stMarkdownContainer"] p {
            color: #0F766E !important;
            font-weight: 600 !important;
        }
        [data-testid="stNumberInput"] [data-testid="stNumberInputContainer"]:focus-within {
            border-color: #0F766E !important;
            border-width: 2px;
        }
        [data-testid="stNumberInput"] [data-testid="stNumberInputStepDown"]:hover,
        [data-testid="stNumberInput"] [data-testid="stNumberInputStepUp"]:hover {
            background-color: #F0FDFA !important;
            color: #0F766E !important;
        }
        [data-testid="stNumberInput"] [data-testid="stNumberInputStepDown"]:focus,
        [data-testid="stNumberInput"] [data-testid="stNumberInputStepUp"]:focus {
            background-color: #0F766E !important;
            color: #FFFFFF !important;
        }
        [data-testid="stNumberInput"] [data-testid="stNumberInputStepDown"]:active,
        [data-testid="stNumberInput"] [data-testid="stNumberInputStepUp"]:active {
            background-color: #0F766E !important;
            color: #FFFFFF !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def style_pmt_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Apply a teal gradient and highlight cells where no monthly contribution is needed."""
    styles = pd.DataFrame("", index=df.index, columns=df.columns)
    vals = df.to_numpy(dtype=float)
    valid_mask = ~np.isnan(vals)

    if not np.any(valid_mask):
        styles.loc[:, :] = "background-color: #ECFDF5; color: #0F766E; font-weight: 600;"
        return styles

    vmin = float(np.nanmin(vals))
    vmax = float(np.nanmax(vals))
    span = vmax - vmin

    for r in range(df.shape[0]):
        for c in range(df.shape[1]):
            v = vals[r, c]
            if np.isnan(v):
                styles.iloc[r, c] = "background-color: #ECFDF5; color: #0F766E; font-weight: 600;"
            else:
                norm = 0.5 if span == 0 else (v - vmin) / span
                rgba = TEAL_CMAP(norm)
                hex_bg = "#{:02x}{:02x}{:02x}".format(*(int(x * 255) for x in rgba[:3]))
                fg = "#FFFFFF" if norm > 0.62 else "#0F172A"
                styles.iloc[r, c] = f"background-color: {hex_bg}; color: {fg};"
    return styles