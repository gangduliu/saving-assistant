import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

TEAL_CMAP = LinearSegmentedColormap.from_list("custom_teal", ["#F0FDFA", "#0F766E"])


def style_pmt_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """为定投矩阵生成自定义青绿渐变与「无需定投」高亮样式。"""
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