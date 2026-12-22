import numpy as np
import pandas as pd

YEARS_LIST = [1, 3, 5, 10, 20]
RATES_LIST = [0.01, 0.03, 0.05, 0.08, 0.10, 0.12, 0.15]
RATE_MAP = {f"{int(r * 100)}%": r for r in RATES_LIST}


def calculate_monthly_pmt(target_fv: float, initial_pv: float, annual_rate: float, years: int) -> float:
    months = years * 12
    r = annual_rate / 12.0
    remaining = target_fv - initial_pv * ((1 + r) ** months)
    if remaining <= 0:
        return 0.0
    if r == 0:
        return remaining / months
    return remaining / (((1 + r) ** months - 1) / r)


def build_pmt_matrix(target_fv: float, initial_pv: float) -> pd.DataFrame:
    data = {
        f"{r * 100:.0f}%": [
            np.nan if (pmt := calculate_monthly_pmt(target_fv, initial_pv, r, y)) <= 0 else pmt
            for y in YEARS_LIST
        ]
        for r in RATES_LIST
    }
    df = pd.DataFrame(data, index=[f"{y}Y" for y in YEARS_LIST])
    df.index.name = "Horizon"
    return df


def format_pmt_cell(val: float) -> str:
    return "No PMT needed" if pd.isna(val) else f"{val:,.0f}"


def format_compact_pmt(pmt: float) -> str:
    if pmt <= 0:
        return "None"
    return f"${pmt / 1_000:.1f}k/mo" if pmt >= 10_000 else f"${pmt:,.0f}/mo"


def compute_breakdown_series(target_fv: float, initial_pv: float, annual_rate: float):
    labels = [f"{y}Y" for y in YEARS_LIST]
    r = annual_rate / 12.0
    init_p, contrib_p, interest_p, pmt_texts, totals = [], [], [], [], []

    for y in YEARS_LIST:
        months = y * 12
        fv_init = initial_pv * ((1 + r) ** months)
        pmt = calculate_monthly_pmt(target_fv, initial_pv, annual_rate, y)
        contrib = pmt * months

        if fv_init >= target_fv:
            init_p.append(fv_init)
            contrib_p.append(0.0)
            interest_p.append(0.0)
            pmt_texts.append("No PMT needed")
        else:
            fv_contrib = contrib if r == 0 else pmt * (((1 + r) ** months - 1) / r)
            init_p.append(initial_pv)
            contrib_p.append(contrib)
            interest_p.append(max(0.0, fv_init + fv_contrib - initial_pv - contrib))
            pmt_texts.append(f"${pmt:,.0f}/mo")

        totals.append(init_p[-1] + contrib_p[-1] + interest_p[-1])

    return labels, init_p, contrib_p, interest_p, pmt_texts, totals


def summarize_horizon_metrics(target_fv: float, initial_pv: float, annual_rate: float, horizons=(5, 10, 20)):
    """Return monthly contribution and compounding share metrics for given horizons."""
    r = annual_rate / 12.0
    rows = []
    for y in horizons:
        months = y * 12
        fv_init = initial_pv * ((1 + r) ** months)
        pmt = calculate_monthly_pmt(target_fv, initial_pv, annual_rate, y)

        if fv_init >= target_fv:
            rows.append((f"{y}Y Monthly PMT", "None", "Compounding 100% (Exceeded)"))
            continue

        contrib = pmt * months
        fv_contrib = contrib if r == 0 else pmt * (((1 + r) ** months - 1) / r)
        total = fv_init + fv_contrib
        interest = max(0.0, total - initial_pv - contrib)
        ratio = (interest / total * 100) if total > 0 else 0.0
        rows.append((f"{y}Y Monthly PMT", f"${pmt:,.0f}/mo", f"Compounding {ratio:.0f}%"))
    return rows


def build_csv_bytes(df_pmt: pd.DataFrame) -> bytes:
    return df_pmt.round(2).astype(object).where(df_pmt.notna(), "No PMT needed").to_csv().encode("utf-8-sig")