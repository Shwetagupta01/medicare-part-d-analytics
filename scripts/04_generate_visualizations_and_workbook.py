"""Days 7-10: Publication-Grade Visualizations (300 DPI) & Multi-Tab Executive Excel Workbook.

Strictly reads verified outputs from:
  - data/processed/sql_outputs/q01..q20.csv
  - data/processed/powerbi_star_schema/fact_2023_drug_summary.csv
  - data/processed/powerbi_star_schema/fact_drug_spending_2020_2024.csv

Outputs:
  - visualizations/01_spend_vs_volume_brand_generic_2023.png
  - visualizations/02_five_year_spend_and_glp1_surge_2020_2024.png
  - visualizations/03_who_atc_therapeutic_architecture_2023.png
  - visualizations/04_state_per_capita_vs_total_spend_2023.png
  - visualizations/05_specialty_prescribing_economics_2023.png
  - visualizations/06_pareto_and_specialty_quadrant_2023.png
  - data/processed/Medicare_Part_D_Executive_Workbook.xlsx (7 formatted tabs with live Excel formulas)
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.ticker as mticker
import numpy as np
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = PROJECT_ROOT / "data" / "processed" / "sql_outputs"
PBI_DIR = PROJECT_ROOT / "data" / "processed" / "powerbi_star_schema"
VIZ_DIR = PROJECT_ROOT / "visualizations"
WORKBOOK_PATH = PROJECT_ROOT / "data" / "processed" / "Medicare_Part_D_Executive_Workbook.xlsx"

# Colorblind-safe consulting palette (Okabe-Ito + Navy/Slate)
NAVY = "#0F2C59"
BLUE = "#2563EB"
STEEL = "#3B6E9C"
TEAL = "#0D9488"
CORAL = "#D95F02"
AMBER = "#D97706"
PURPLE = "#6D28D9"
CRIMSON = "#B91C1C"
SLATE = "#475569"
LIGHT_SLATE = "#94A3B8"
GRID_GRAY = "#E2E8F0"
BG_SOFT = "#F8FAFC"


def configure_mpl() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "text.parse_math": False,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.8,
            "xtick.color": "#334155",
            "ytick.color": "#1E293B",
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
            "savefig.facecolor": "#FFFFFF",
            "savefig.dpi": 300,
        }
    )


def style_clean_axes(ax: plt.Axes, grid_axis: str = "x") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if grid_axis in ("x", "both"):
        ax.xaxis.grid(True, linestyle="--", linewidth=0.6, color=GRID_GRAY, alpha=0.9)
    if grid_axis in ("y", "both"):
        ax.yaxis.grid(True, linestyle="--", linewidth=0.6, color=GRID_GRAY, alpha=0.9)
    ax.set_axisbelow(True)


def add_footer(fig: plt.Figure, text: str) -> None:
    fig.text(
        0.015,
        0.012,
        text,
        fontsize=8.2,
        color="#475569",
        ha="left",
        va="bottom",
        style="italic",
    )


def save_chart(fig: plt.Figure, filename: str) -> Path:
    VIZ_DIR.mkdir(parents=True, exist_ok=True)
    out = VIZ_DIR / filename
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    print(f"  [CHART OK] {out}")
    return out


# ---------------------------------------------------------------------------
# CHART 01: Brand vs Generic Asymmetry & Top 10 Spend vs Volume Leaders (2023)
# ---------------------------------------------------------------------------
def build_chart_01(q04: pd.DataFrame, q06: pd.DataFrame) -> Path:
    grouped = (
        q04.groupby("brand_generic_proxy", as_index=False)[
            ["distinct_brand_generic_pairs", "total_claims", "total_30day_fills", "total_drug_cost_usd"]
        ]
        .sum()
    )
    grouped["claims_pct"] = grouped["total_claims"] / grouped["total_claims"].sum() * 100.0
    grouped["fills_pct"] = grouped["total_30day_fills"] / grouped["total_30day_fills"].sum() * 100.0
    grouped["spend_pct"] = grouped["total_drug_cost_usd"] / grouped["total_drug_cost_usd"].sum() * 100.0
    grouped["fill_cost"] = grouped["total_drug_cost_usd"] / grouped["total_30day_fills"]
    gmap = grouped.set_index("brand_generic_proxy")

    gen_sub = q04[q04["brand_generic_proxy"] == "Generic"]
    gen_fill_min = gen_sub["avg_cost_per_30day_fill_usd"].min()
    gen_fill_max = gen_sub["avg_cost_per_30day_fill_usd"].max()

    top10_spend = q06[q06["spend_rank"] <= 10].sort_values("spend_rank", ascending=True)
    top10_vol = q06[q06["claims_rank"] <= 10].sort_values("claims_rank", ascending=True)

    fig = plt.figure(figsize=(17.0, 9.2))
    gs = gridspec.GridSpec(2, 2, width_ratios=[1.0, 1.38], height_ratios=[1, 1], hspace=0.42, wspace=0.46)

    # Left column: Top (100% stacked bars) + Bottom (summary table callout) via nested subgridspec
    gs_left = gridspec.GridSpecFromSubplotSpec(2, 1, subplot_spec=gs[:, 0], height_ratios=[1.12, 0.98], hspace=0.25)
    ax_stack = fig.add_subplot(gs_left[0])
    ax_kpi = fig.add_subplot(gs_left[1])
    ax_spend = fig.add_subplot(gs[0, 1])
    ax_vol = fig.add_subplot(gs[1, 1])

    # Left-Top: 100% Stacked Horizontal Comparison
    metrics = ["Share of Gross Spend\n($212.69B)", "Share of 30-Day Fills\n(2.57B Fills)", "Share of Claims\n(1.39B Claims)"]
    brand_vals = [gmap.loc["Brand", "spend_pct"], gmap.loc["Brand", "fills_pct"], gmap.loc["Brand", "claims_pct"]]
    gen_vals = [gmap.loc["Generic", "spend_pct"], gmap.loc["Generic", "fills_pct"], gmap.loc["Generic", "claims_pct"]]
    dev_vals = [
        gmap.loc["Medical Device / Supply", "spend_pct"],
        gmap.loc["Medical Device / Supply", "fills_pct"],
        gmap.loc["Medical Device / Supply", "claims_pct"],
    ]

    y = np.arange(len(metrics))
    h = 0.48
    ax_stack.barh(y, brand_vals, height=h, color=CORAL, label="Brand Drugs")
    ax_stack.barh(y, gen_vals, left=brand_vals, height=h, color=TEAL, label="Generic Drugs")
    left_dev = np.array(brand_vals) + np.array(gen_vals)
    ax_stack.barh(y, dev_vals, left=left_dev, height=h, color=SLATE, label="Medical Device / Supply")

    for i in range(len(metrics)):
        if brand_vals[i] >= 15:
            ax_stack.text(
                brand_vals[i] / 2,
                y[i],
                f"{brand_vals[i]:.2f}%",
                ha="center",
                va="center",
                color="white",
                fontweight="bold",
                fontsize=9.8,
            )
        else:
            ax_stack.text(
                0.5,
                y[i] - 0.32,
                f"Brand: {brand_vals[i]:.2f}%",
                ha="left",
                va="bottom",
                color=CORAL,
                fontweight="bold",
                fontsize=8.4,
            )
        if gen_vals[i] >= 15:
            ax_stack.text(
                brand_vals[i] + gen_vals[i] / 2,
                y[i],
                f"{gen_vals[i]:.2f}%",
                ha="center",
                va="center",
                color="white",
                fontweight="bold",
                fontsize=9.8,
            )
        else:
            ax_stack.text(
                brand_vals[i] + gen_vals[i] / 2,
                y[i],
                f"{gen_vals[i]:.1f}%",
                ha="center",
                va="center",
                color="white",
                fontweight="bold",
                fontsize=8.8,
            )
        ax_stack.text(
            101.5,
            y[i],
            f"Device: {dev_vals[i]:.2f}%",
            ha="left",
            va="center",
            color=SLATE,
            fontsize=8.5,
            fontweight="bold" if i == 0 else "normal",
        )

    ax_stack.set_yticks(y)
    ax_stack.set_yticklabels(metrics, fontsize=9.3, fontweight="bold")
    ax_stack.set_ylim(-0.58, 2.45)
    ax_stack.invert_yaxis()
    ax_stack.set_xlim(0, 124)
    ax_stack.set_xticks([0, 25, 50, 75, 100])
    ax_stack.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax_stack.set_title("A. Volume vs. Cost Asymmetry by Product Type", loc="left", pad=10, color=NAVY)
    style_clean_axes(ax_stack, "x")
    ax_stack.legend(loc="upper center", bbox_to_anchor=(0.45, -0.13), ncol=3, frameon=False, fontsize=8.8)

    # Left-Bottom: Clean KPI Scorecard Table / Strategic Callout
    ax_kpi.axis("off")
    card_text = (
        "2023 PRODUCT ECONOMICS SCORECARD (26.79M Rows)\n"
        "───────────────────────────────────────────────────────\n"
        f"• Brand (1,887 pairs): {gmap.loc['Brand', 'claims_pct']:.2f}% claims → {gmap.loc['Brand', 'spend_pct']:.2f}% spend ($179.20B)\n"
        f"  Avg Cost / 30d Fill: ${gmap.loc['Brand', 'fill_cost']:,.2f} ($1,172.91 / claim)\n\n"
        f"• Generic (1,072 pairs): {gmap.loc['Generic', 'claims_pct']:.2f}% claims → {gmap.loc['Generic', 'spend_pct']:.2f}% spend ($33.01B)\n"
        f"  Avg Cost / 30d Fill: ${gmap.loc['Generic', 'fill_cost']:.2f} avg (${gen_fill_min:.2f}–${gen_fill_max:.2f} by tier)\n\n"
        f"• Device (185 pairs): {gmap.loc['Medical Device / Supply', 'claims_pct']:.2f}% claims → {gmap.loc['Medical Device / Supply', 'spend_pct']:.2f}% spend ($0.49B)\n"
        f"  Avg Cost / 30d Fill: ${gmap.loc['Medical Device / Supply', 'fill_cost']:.2f} (isolated from drugs)\n"
        "───────────────────────────────────────────────────────\n"
        "TAKEAWAY: Branded drugs cost 56x more per 30d fill\n"
        "than generics ($793.62 vs $14.13), driving 84.3% of spend."
    )
    ax_kpi.text(
        -0.06,
        0.95,
        card_text,
        ha="left",
        va="top",
        fontsize=8.2,
        family="DejaVu Sans",
        color="#1E293B",
        bbox=dict(boxstyle="round,pad=0.55", facecolor=BG_SOFT, edgecolor="#CBD5E1", linewidth=1.0),
    )

    # Right-Top: Top 10 Spend Leaders
    y_sp = np.arange(len(top10_spend))
    spend_b = top10_spend["total_drug_cost"].values / 1e9
    ax_spend.barh(y_sp, spend_b, height=0.64, color=NAVY)
    for idx, row in enumerate(top10_spend.itertuples()):
        lbl = f" ${row.total_drug_cost / 1e9:.2f}B  ({row.pct_of_2023_spend:.1f}% spend | ${row.avg_cost_per_30day_fill:,.0f}/fill)"
        ax_spend.text(row.total_drug_cost / 1e9 + 0.25, idx, lbl, va="center", ha="left", fontsize=8.5, color="#0F172A", fontweight="bold" if idx < 3 else "normal")
    ax_spend.set_yticks(y_sp)
    ax_spend.set_yticklabels([f"#{r.spend_rank} {r.brand_name}" for r in top10_spend.itertuples()], fontsize=9.2, fontweight="bold")
    ax_spend.invert_yaxis()
    ax_spend.set_xlim(0, spend_b.max() * 1.56)
    ax_spend.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:.0f}B"))
    ax_spend.set_title(f"B. Top 10 Gross Spend Leaders: All Branded ({top10_spend['pct_of_2023_spend'].sum():.1f}% of Total Spend)", loc="left", pad=8, color=NAVY)
    style_clean_axes(ax_spend, "x")

    # Right-Bottom: Top 10 Volume Workhorses
    y_vol = np.arange(len(top10_vol))
    claims_m = top10_vol["total_claims"].values / 1e6
    ax_vol.barh(y_vol, claims_m, height=0.64, color=TEAL)
    for idx, row in enumerate(top10_vol.itertuples()):
        lbl = f" {row.total_claims / 1e6:.1f}M claims  (${row.avg_cost_per_30day_fill:.2f}/fill | ${row.total_drug_cost / 1e6:.0f}M spend)"
        ax_vol.text(row.total_claims / 1e6 + 0.9, idx, lbl, va="center", ha="left", fontsize=8.5, color="#0F172A", fontweight="bold" if idx < 3 else "normal")
    ax_vol.set_yticks(y_vol)
    ax_vol.set_yticklabels([f"#{r.claims_rank} {r.brand_name}" for r in top10_vol.itertuples()], fontsize=9.2, fontweight="bold")
    ax_vol.invert_yaxis()
    ax_vol.set_xlim(0, claims_m.max() * 1.58)
    ax_vol.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}M"))
    ax_vol.set_title(f"C. Top 10 Prescription Volume Workhorses: All Generic ({top10_vol['pct_of_2023_claims'].sum():.1f}% of Claims)", loc="left", pad=8, color=NAVY)
    style_clean_axes(ax_vol, "x")

    fig.suptitle(
        "Medicare Part D 2023: Branded Drugs Drive 84.3% of Gross Spend While Generics Deliver 88.7% of Volume",
        fontsize=14.5,
        fontweight="bold",
        color=NAVY,
        y=0.985,
        x=0.015,
        ha="left",
    )
    fig.text(
        0.015,
        0.946,
        "Comparison of 3-way product tiers (salt/formulation-normalized) and Top 10 spend vs. prescription volume leaders",
        fontsize=10.2,
        color=SLATE,
        ha="left",
    )
    add_footer(
        fig,
        "Source: 2023 CMS Medicare Part D Prescribers - by Provider and Drug (26,794,878 rows; $212.69B gross spend; 1,393.6M claims; covers 77.11% of official CMS spend due to <11-claim rule). Pre-rebate gross cost.",
    )
    return save_chart(fig, "01_spend_vs_volume_brand_generic_2023.png")


# ---------------------------------------------------------------------------
# CHART 02: 5-Year Macro Part D Spending & GLP-1 / Cardiometabolic Surge (2020-2024)
# ---------------------------------------------------------------------------
def build_chart_02(q02: pd.DataFrame, sp_all: pd.DataFrame) -> Path:
    q02 = q02.sort_values("year").reset_index(drop=True)
    years = q02["year"].astype(int).values
    spend_b = q02["total_spending_usd"].values / 1e9
    yoy_pct = q02["yoy_spending_growth_pct"].values
    claims_b = q02["total_claims"].values / 1e9

    cagr_20_24 = ((q02["total_spending_usd"].iloc[-1] / q02["total_spending_usd"].iloc[0]) ** 0.25 - 1) * 100
    tot_growth_pct = (q02["total_spending_usd"].iloc[-1] / q02["total_spending_usd"].iloc[0] - 1) * 100
    tot_growth_b = spend_b[-1] - spend_b[0]

    target_drugs = ["Eliquis", "Ozempic", "Jardiance", "Mounjaro", "Trulicity", "Farxiga"]
    overall = sp_all[(sp_all["is_overall"] == True) & (sp_all["brand_name"].isin(target_drugs))].copy()

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(16.5, 7.8), gridspec_kw={"width_ratios": [1.0, 1.32], "wspace": 0.26})

    # Left: Macro Spending Bars
    bars = ax_l.bar(years, spend_b, width=0.56, color=[STEEL, STEEL, STEEL, BLUE, NAVY], edgecolor="none")
    for idx, (yr, val, yoy, clm) in enumerate(zip(years, spend_b, yoy_pct, claims_b)):
        ax_l.text(yr, val + 5.0, f"${val:.1f}B", ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=NAVY)
        if not np.isnan(yoy):
            badge_col = CRIMSON if yoy >= 14 else (TEAL if yoy < 6 else BLUE)
            ax_l.text(
                yr,
                val - 18.0,
                f"+{yoy:.1f}%\nYoY",
                ha="center",
                va="center",
                fontsize=8.6,
                fontweight="bold",
                color="white",
            )
        ax_l.text(yr, 12, f"{clm:.2f}B\nclaims", ha="center", va="bottom", fontsize=8.0, color="#E2E8F0")

    ax_l.set_xticks(years)
    ax_l.set_xticklabels([str(y) for y in years], fontsize=10.5, fontweight="bold")
    ax_l.set_ylim(0, 345)
    ax_l.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:.0f}B"))
    ax_l.set_title("A. Official Part D Gross Spend Trajectory (2020–2024)", loc="left", pad=10, color=NAVY)
    style_clean_axes(ax_l, "y")

    ax_l.text(
        2020.0,
        328,
        f"5-Year Expansion: +${tot_growth_b:.1f}B (+{tot_growth_pct:.1f}% | {cagr_20_24:.1f}% CAGR)\n"
        f"2024 Growth Moderated to +4.7% YoY even as claims rose +5.9%",
        fontsize=8.9,
        color="#0F172A",
        ha="left",
        va="top",
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#EFF6FF", edgecolor="#93C5FD", linewidth=0.9),
    )

    # Right: Multi-Year Line Trajectories of 6 Flagship Growth Drivers
    styles = {
        "Eliquis":   {"color": NAVY,   "marker": "o", "lw": 2.8, "end_y_offset": 0.0,  "note": "Eliquis (Anticoag.)"},
        "Ozempic":   {"color": CORAL,  "marker": "s", "lw": 3.0, "end_y_offset": 0.0,  "note": "Ozempic (GLP-1)"},
        "Jardiance": {"color": TEAL,   "marker": "^", "lw": 2.6, "end_y_offset": 0.0,  "note": "Jardiance (SGLT2)"},
        "Mounjaro":  {"color": PURPLE, "marker": "D", "lw": 2.8, "end_y_offset": 0.85, "note": "Mounjaro (GIP/GLP-1)"},
        "Trulicity": {"color": AMBER,  "marker": "v", "lw": 2.5, "end_y_offset": 0.15, "note": "Trulicity (GLP-1)"},
        "Farxiga":   {"color": BLUE,   "marker": "P", "lw": 2.4, "end_y_offset": -1.10,"note": "Farxiga (SGLT2)"},
    }

    for drug in target_drugs:
        sub = overall[overall["brand_name"] == drug].sort_values("year")
        st = styles[drug]
        x_vals = sub["year"].astype(int).values
        y_vals = sub["total_spending_usd"].values / 1e9

        if drug == "Mounjaro":
            # Show pre-launch $0 baseline from 2020-2021 then May 2022 launch trajectory
            ax_r.plot([2020, 2021], [0, 0], linestyle=":", color=st["color"], linewidth=1.8, alpha=0.7)
            ax_r.plot([2021, 2022], [0, y_vals[0]], linestyle="--", color=st["color"], linewidth=2.0, alpha=0.8)
            ax_r.scatter([2020, 2021], [0, 0], color=st["color"], s=28, alpha=0.7, zorder=4)
            ax_r.plot(x_vals, y_vals, color=st["color"], marker=st["marker"], linewidth=st["lw"], markersize=7, label=st["note"], zorder=5)
            start_lbl = "$0 (2020–21)"
        else:
            ax_r.plot(x_vals, y_vals, color=st["color"], marker=st["marker"], linewidth=st["lw"], markersize=7, label=st["note"], zorder=5)
            start_lbl = f"${y_vals[0]:.2f}B"

        end_val = y_vals[-1]
        y_lbl = end_val + st["end_y_offset"]
        if drug == "Mounjaro":
            end_text = f"{st['note']}: ${end_val:.2f}B ({start_lbl} → ${end_val:.2f}B)"
        elif drug == "Trulicity":
            end_text = f"{st['note']}: ${end_val:.2f}B (peaked $7.36B in '23)"
        else:
            end_text = f"{st['note']}: ${end_val:.2f}B (from {start_lbl})"

        if abs(y_lbl - end_val) > 0.25:
            ax_r.annotate(
                end_text,
                xy=(2024.03, end_val),
                xytext=(2024.16, y_lbl),
                fontsize=8.7,
                fontweight="bold",
                color=st["color"],
                va="center",
                ha="left",
                arrowprops=dict(arrowstyle="-", color=st["color"], lw=0.9, alpha=0.7),
            )
        else:
            ax_r.text(2024.14, y_lbl, end_text, fontsize=8.7, fontweight="bold", color=st["color"], va="center", ha="left")

    # Annotate Trulicity 2023 peak cleanly
    trul_23 = overall[(overall["brand_name"] == "Trulicity") & (overall["year"] == 2023)]["total_spending_usd"].iloc[0] / 1e9
    ax_r.annotate(
        f"Trulicity Peak\n${trul_23:.2f}B ('23)",
        xy=(2023, trul_23),
        xytext=(2022.45, trul_23 + 2.6),
        fontsize=8.3,
        color=AMBER,
        fontweight="bold",
        ha="center",
        arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.0),
    )

    ax_r.set_xticks(years)
    ax_r.set_xticklabels([str(y) for y in years], fontsize=10.5, fontweight="bold")
    ax_r.set_xlim(2019.8, 2026.55)
    ax_r.set_ylim(-0.6, 22.8)
    ax_r.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:.0f}B"))
    ax_r.set_title("B. Top Dollar-Growth Leaders: GLP-1/GIP & Cardiometabolic Surge", loc="left", pad=10, color=NAVY)
    style_clean_axes(ax_r, "y")

    fig.suptitle(
        "Medicare Part D Gross Spend Surged 48.7% ($194.1B → $288.7B) from 2020–2024, Driven by GLP-1 & Cardiometabolic Adoption",
        fontsize=14.0,
        fontweight="bold",
        color=NAVY,
        y=0.985,
        x=0.015,
        ha="left",
    )
    fig.text(
        0.015,
        0.942,
        "Official CMS 5-Year Spending by Drug (filtered strictly to is_overall = TRUE to prevent manufacturer double-counting)",
        fontsize=10.2,
        color=SLATE,
        ha="left",
    )
    add_footer(
        fig,
        "Source: Official CMS Medicare Part D Spending by Drug (2020–2024, DS_PTD_RY26_DY24; 3,625 drugs in 2024). Figures represent gross pre-rebate drug spending.",
    )
    return save_chart(fig, "02_five_year_spend_and_glp1_surge_2020_2024.png")


# ---------------------------------------------------------------------------
# CHART 03: WHO ATC Level 1 Therapeutic Architecture (2023)
# ---------------------------------------------------------------------------
def build_chart_03(q07: pd.DataFrame) -> Path:
    # Select top 12 lettered WHO ATC Level 1 classes by spend (captures >99% of spend)
    df = q07[~q07["atc_level_1_code"].isin(["DEVICE", "UNMAPPED"])].head(12).copy()

    short_names = {
        "A": "A · Alimentary Tract & Metabolism (Diabetes/GI)",
        "L": "L · Antineoplastic & Immunomodulating (Onc/Immuno)",
        "B": "B · Blood & Blood Forming Organs (Anticoagulants)",
        "N": "N · Nervous System (CNS/Pain/Psych)",
        "C": "C · Cardiovascular System (Statins/BP/HF)",
        "J": "J · Antiinfectives for Systemic Use (HIV/Vaccines)",
        "R": "R · Respiratory System (COPD/Asthma)",
        "S": "S · Sensory Organs (Ophthalmology)",
        "G": "G · Genito Urinary & Sex Hormones",
        "D": "D · Dermatologicals",
        "M": "M · Musculo-Skeletal System",
        "H": "H · Systemic Hormonal Preparations",
    }
    df["display_label"] = df["atc_level_1_code"].map(short_names).fillna(df["atc_level_1_label"])

    y = np.arange(len(df))
    h = 0.37

    fig, ax = plt.subplots(figsize=(15.5, 8.6))
    ax.barh(y - h / 2, df["spend_share_pct"], height=h, color=NAVY, label="Share of 2023 Gross Spend (%)")
    ax.barh(y + h / 2, df["claims_share_pct"], height=h, color=TEAL, label="Share of 2023 Claims (%)")

    max_x = max(df["spend_share_pct"].max(), df["claims_share_pct"].max())

    for i, row in enumerate(df.itertuples()):
        # Direct percentage labels next to each bar
        ax.text(
            row.spend_share_pct + 0.35,
            i - h / 2,
            f"{row.spend_share_pct:.2f}% (${row.total_drug_cost_usd / 1e9:.1f}B)",
            va="center",
            ha="left",
            fontsize=8.3,
            color=NAVY,
            fontweight="bold" if row.atc_level_1_code in ("A", "L", "B") else "normal",
        )
        ax.text(
            row.claims_share_pct + 0.35,
            i + h / 2,
            f"{row.claims_share_pct:.2f}% ({row.total_claims / 1e6:.1f}M clm)",
            va="center",
            ha="left",
            fontsize=8.3,
            color=TEAL,
            fontweight="bold" if row.atc_level_1_code in ("C", "N") else "normal",
        )

        # Right-hand Cost per 30d fill column
        fill_cost = row.avg_cost_per_30day_fill_usd
        is_l = row.atc_level_1_code == "L"
        is_c = row.atc_level_1_code == "C"
        pill_bg = "#FEE2E2" if is_l else ("#CCFBF1" if is_c else "#F1F5F9")
        pill_fg = CRIMSON if is_l else (TEAL if is_c else "#1E293B")
        ax.text(
            43.5,
            i,
            f"${fill_cost:,.2f} / fill",
            va="center",
            ha="center",
            fontsize=8.6,
            fontweight="bold" if (is_l or is_c) else "normal",
            color=pill_fg,
            bbox=dict(boxstyle="round,pad=0.25", facecolor=pill_bg, edgecolor="#CBD5E1" if not (is_l or is_c) else pill_fg, linewidth=0.8),
        )

    ax.text(43.5, -0.78, "Avg Cost /\n30-Day Fill", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=NAVY)
    ax.set_yticks(y)
    ax.set_yticklabels(df["display_label"], fontsize=9.4, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(0, 49.0)
    ax.set_xticks([0, 5, 10, 15, 20, 25, 30, 35])
    ax.set_xticklabels([f"{x}%" for x in [0, 5, 10, 15, 20, 25, 30, 35]])
    ax.set_xlabel("Percentage of 2023 Medicare Part D Provider-Reported Market (%)", fontweight="bold")
    style_clean_axes(ax, "x")
    ax.legend(loc="upper right", bbox_to_anchor=(0.82, 1.055), ncol=2, frameon=False, fontsize=9.8)

    # Consulting Callout Box highlighting the 160.6x gap
    l_row = df[df["atc_level_1_code"] == "L"].iloc[0]
    c_row = df[df["atc_level_1_code"] == "C"].iloc[0]
    ratio = l_row["avg_cost_per_30day_fill_usd"] / c_row["avg_cost_per_30day_fill_usd"]
    callout = (
        f"THERAPEUTIC VALUE DIVERGENCE ({ratio:.1f}x FILL-COST GAP)\n"
        "──────────────────────────────────────────────────\n"
        f"• Class L (Oncology/Immunology): {l_row['spend_share_pct']:.2f}% spend on just {l_row['claims_share_pct']:.2f}% claims\n"
        f"  → ${l_row['avg_cost_per_30day_fill_usd']:,.2f} / 30d fill ({l_row['brand_spend_share_pct']:.1f}% brand spend)\n"
        f"• Class C (Cardiovascular): {c_row['claims_share_pct']:.2f}% of ALL claims on {c_row['spend_share_pct']:.2f}% spend\n"
        f"  → ${c_row['avg_cost_per_30day_fill_usd']:.2f} / 30d fill ({c_row['generic_claims_share_pct']:.1f}% generic volume)\n"
        f"• Class A (Metabolism/Diabetes): #1 spend share ({df.iloc[0]['spend_share_pct']:.2f}%, $55.99B)\n"
        "  driven by GLP-1 & SGLT2 adoption ($48.15B in Diabetes A10 alone)."
    )
    ax.text(
        18.0,
        8.65,
        callout,
        ha="left",
        va="center",
        fontsize=8.7,
        color="#0F172A",
        bbox=dict(boxstyle="round,pad=0.6", facecolor="#FFF7ED", edgecolor=CORAL, linewidth=1.1),
    )

    fig.suptitle(
        "WHO ATC Therapeutic Architecture (2023): 160x Cost-per-Fill Gap Between Oncology/Immuno (L) and Cardiovascular (C)",
        fontsize=14.0,
        fontweight="bold",
        color=NAVY,
        y=0.98,
        x=0.015,
        ha="left",
    )
    fig.text(
        0.015,
        0.938,
        "Top 12 WHO ATC Level 1 classes mapped with route-aware clinical overrides (99.94% non-device drug spend matched)",
        fontsize=10.2,
        color=SLATE,
        ha="left",
    )
    add_footer(
        fig,
        "Source: 2023 CMS Part D Prescribers enriched with RxNav WHO ATC + 107 clinical/route overrides (e.g., Jakafi->L, Opzelura->D, Restasis->S). Medical Devices ($0.49B, 0.23%) & Unmapped ($0.12B, 0.06%) excluded from bars.",
    )
    return save_chart(fig, "03_who_atc_therapeutic_architecture_2023.png")


# ---------------------------------------------------------------------------
# CHART 04: State Per-Capita vs Total Spend Rankings (50 States + DC, 2023)
# ---------------------------------------------------------------------------
def build_chart_04(q11: pd.DataFrame) -> Path:
    top15_pc = q11.sort_values("spend_per_capita_2023_usd", ascending=False).head(15).copy()
    top10_tot = q11.sort_values("total_drug_cost_usd", ascending=False).head(10).copy()
    top10_share = top10_tot["pct_of_50dc_spend"].sum()

    region_colors = {
        "Northeast": NAVY,
        "South": CORAL,
        "Midwest": TEAL,
        "West": PURPLE,
    }

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(16.5, 8.2), gridspec_kw={"width_ratios": [1.08, 1.0], "wspace": 0.34})

    # Left: Top 15 by Per-Capita Spend
    y_l = np.arange(len(top15_pc))
    colors_l = [region_colors.get(r, SLATE) for r in top15_pc["census_region"]]
    ax_l.barh(y_l, top15_pc["spend_per_capita_2023_usd"], height=0.65, color=colors_l)
    for i, row in enumerate(top15_pc.itertuples()):
        ax_l.text(
            row.spend_per_capita_2023_usd + 10,
            i,
            f"${row.spend_per_capita_2023_usd:,.2f}  ({row.fills_30day_per_capita_2023:.1f} fills/cap)",
            va="center",
            ha="left",
            fontsize=8.4,
            fontweight="bold" if i < 5 else "normal",
            color="#0F172A",
        )
    ax_l.set_yticks(y_l)
    ax_l.set_yticklabels([f"#{r.rank_per_capita_spend} {r.state_name} ({r.state_code})" for r in top15_pc.itertuples()], fontsize=9.1, fontweight="bold")
    ax_l.invert_yaxis()
    ax_l.set_xlim(0, 1480)
    ax_l.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax_l.set_xlabel("2023 Gross Part D Spend per Census Resident (USD)", fontweight="bold")
    ax_l.set_title("A. Top 15 States by Per-Capita Spend (50 States + DC)", loc="left", pad=10, color=NAVY)
    style_clean_axes(ax_l, "x")

    # Legend for Census Region
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=region_colors[reg], label=reg) for reg in ["Northeast", "South", "Midwest", "West"]]
    ax_l.legend(handles=handles, title="Census Region", loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.4, title_fontsize=8.6)

    # Right: Top 10 by Total Spend
    y_r = np.arange(len(top10_tot))
    tot_b = top10_tot["total_drug_cost_usd"].values / 1e9
    colors_r = [region_colors.get(r, SLATE) for r in top10_tot["census_region"]]
    ax_r.barh(y_r, tot_b, height=0.62, color=colors_r)
    for i, row in enumerate(top10_tot.itertuples()):
        ax_r.text(
            row.total_drug_cost_usd / 1e9 + 0.35,
            i,
            f"${row.total_drug_cost_usd / 1e9:.2f}B ({row.pct_of_50dc_spend:.1f}% | ${row.spend_per_capita_2023_usd:,.0f}/cap, #{row.rank_per_capita_spend})",
            va="center",
            ha="left",
            fontsize=8.2,
            fontweight="bold" if i < 4 else "normal",
            color="#0F172A",
        )
    ax_r.set_yticks(y_r)
    ax_r.set_yticklabels([f"#{r.rank_total_spend} {r.state_name} ({r.state_code})" for r in top10_tot.itertuples()], fontsize=9.3, fontweight="bold")
    ax_r.invert_yaxis()
    ax_r.set_xlim(0, 44.5)
    ax_r.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:.0f}B"))
    ax_r.set_xlabel("2023 Total Gross Part D Spend (USD Billions)", fontweight="bold")
    ax_r.set_title(f"B. Top 10 States by Total Spend ({top10_share:.2f}% of 50+DC Spend)", loc="left", pad=10, color=NAVY)
    style_clean_axes(ax_r, "x")

    # Insight Box placed strictly to the right of bars 5-9 (zero overlap)
    ax_r.text(
        24.6,
        7.0,
        "POPULATION VS. INTENSITY\n"
        "───────────────────────────────\n"
        "• CA (#1 total: $20.90B) ranks #34\n"
        "  per-capita ($536/cap); TX (#4)\n"
        "  ranks #39 ($488/cap).\n"
        "• NY (#1 per-cap: $898) & KY/WV\n"
        "  combine high fill cost or volume.\n"
        "• 50 States+DC = $210.17B (98.81%);\n"
        "  Territories/Mil/Foreign = $2.52B.",
        ha="left",
        va="center",
        fontsize=8.1,
        color="#0F172A",
        bbox=dict(boxstyle="round,pad=0.52", facecolor=BG_SOFT, edgecolor="#CBD5E1", linewidth=0.9),
    )

    fig.suptitle(
        "Geographic Concentration (2023): NY, KY & CT Lead Per-Capita Spend While Top 10 Populous States Drive 55.4% of Dollars",
        fontsize=13.8,
        fontweight="bold",
        color=NAVY,
        y=0.985,
        x=0.015,
        ha="left",
    )
    fig.text(
        0.015,
        0.942,
        "Strictly filtered to 50 US States + DC (n = 51; $210.17B total) excluding Territories, Military (AA/AE/AP), and Foreign partitions",
        fontsize=10.2,
        color=SLATE,
        ha="left",
    )
    add_footer(
        fig,
        "METHODOLOGY CAVEAT: Per-capita spend uses 2023 US Census total resident population as denominator (NOT state Medicare Part D enrollee counts, absent from CMS file). States with older populations appear higher per resident.",
    )
    return save_chart(fig, "04_state_per_capita_vs_total_spend_2023.png")


# ---------------------------------------------------------------------------
# CHART 05: Specialty Prescribing Economics (2023)
# ---------------------------------------------------------------------------
def build_chart_05(q13: pd.DataFrame) -> Path:
    df = q13.head(15).copy().reset_index(drop=True)
    primary_care = {"Internal Medicine", "Nurse Practitioner", "Family Practice", "Physician Assistant"}
    df["tier_color"] = [STEEL if s in primary_care else CORAL for s in df["specialty"]]

    y = np.arange(len(df))
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(17.0, 8.8), sharey=True, gridspec_kw={"width_ratios": [1.14, 1.05], "wspace": 0.14})

    # Left: Total Spend ($B)
    spend_b = df["total_drug_cost_usd"].values / 1e9
    ax_l.barh(y, spend_b, height=0.64, color=df["tier_color"])
    for i, row in enumerate(df.itertuples()):
        ax_l.text(
            row.total_drug_cost_usd / 1e9 + 0.45,
            i,
            f"${row.total_drug_cost_usd / 1e9:.2f}B ({row.pct_of_spend:.1f}% spend | {row.pct_of_claims:.1f}% clm)",
            va="center",
            ha="left",
            fontsize=8.2,
            fontweight="bold" if i < 5 else "normal",
            color="#0F172A",
        )
    ax_l.set_yticks(y)
    ax_l.set_yticklabels([f"#{r.spend_rank} {r.specialty}" for r in df.itertuples()], fontsize=9.3, fontweight="bold")
    ax_l.invert_yaxis()
    ax_l.set_xlim(0, 56.0)
    ax_l.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:.0f}B"))
    ax_l.set_xlabel("2023 Gross Drug Spend (USD Billions)", fontweight="bold")
    ax_l.set_title("A. Total 2023 Gross Spend & Market Share", loc="left", pad=10, color=NAVY)
    style_clean_axes(ax_l, "x")

    # Right: Cost per 30-Day Fill (Lollipop + Brand Share %)
    fill_costs = df["avg_cost_per_30day_fill_usd"].values
    ax_r.hlines(y=y, xmin=0, xmax=fill_costs, color=df["tier_color"], linewidth=2.6, alpha=0.85)
    ax_r.scatter(fill_costs, y, color=df["tier_color"], s=72, zorder=4)
    for i, row in enumerate(df.itertuples()):
        fc = row.avg_cost_per_30day_fill_usd
        is_hi = fc >= 400
        ax_r.text(
            fc + 32,
            i,
            f"${fc:,.2f} / fill   ({row.brand_share_pct:.1f}% Brand)",
            va="center",
            ha="left",
            fontsize=8.3,
            fontweight="bold" if is_hi or i < 3 else "normal",
            color=CRIMSON if fc > 800 else "#0F172A",
        )
    ax_r.set_xlim(0, 2320)
    ax_r.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax_r.set_xlabel("Avg Cost per 30-Day Fill (USD) & Brand Spend Share (%)", fontweight="bold")
    ax_r.set_title("B. Cost per 30-Day Fill & Brand Dependency", loc="left", pad=10, color=NAVY)
    style_clean_axes(ax_r, "x")

    from matplotlib.patches import Patch
    handles = [
        Patch(facecolor=STEEL, label="Primary Care / Broad Access (IM, NP, FP, PA)"),
        Patch(facecolor=CORAL, label="Medical / Surgical Subspecialty"),
    ]
    ax_l.legend(handles=handles, loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.5)

    ax_r.text(
        960,
        11.35,
        "PRIMARY CARE VS. SPECIALTY ECONOMICS\n"
        "─────────────────────────────────────────\n"
        "• Top 3 Primary Care (IM, NP, FP) drive 45.4% of\n"
        "  spend ($96.46B) & 65.8% of claims at $41–$82/fill.\n"
        "• Hematology-Oncology generates 8.5% of spend\n"
        "  ($18.08B) from just 0.61% of claims ($1,444/fill).\n"
        "• Rheumatology ($422/fill, 95.5% brand) & Infectious\n"
        "  Disease ($819/fill) show extreme brand reliance.",
        ha="left",
        va="center",
        fontsize=8.1,
        color="#0F172A",
        bbox=dict(boxstyle="round,pad=0.48", facecolor="#FFF7ED", edgecolor=CORAL, linewidth=0.9),
    )

    top15_spend_b = df["total_drug_cost_usd"].sum() / 1e9
    top15_pct = df["pct_of_spend"].sum()
    fig.suptitle(
        "Prescribing Specialty Economics (2023): Primary Care Drives Volume While Subspecialties Drive 35x Fill-Cost Intensity",
        fontsize=13.8,
        fontweight="bold",
        color=NAVY,
        y=0.985,
        x=0.015,
        ha="left",
    )
    fig.text(
        0.015,
        0.942,
        f"Top 15 prescribing specialties represent {top15_pct:.1f}% (${top15_spend_b:.2f}B) of 2023 provider-reported spend across 174 CMS specialty groups",
        fontsize=10.2,
        color=SLATE,
        ha="left",
    )
    add_footer(
        fig,
        "Source: 2023 CMS Medicare Part D Prescribers (Provider-and-Drug, $212.69B gross spend). Brand share % = Brand spend / Total specialty spend; 30-day fills standardize 30-day vs. 90-day supply.",
    )
    return save_chart(fig, "05_specialty_prescribing_economics_2023.png")


# ---------------------------------------------------------------------------
# CHART 06: Pareto Curve (3,144 Drugs) & 4-Quadrant Spend Matrix (2023)
# ---------------------------------------------------------------------------
def build_chart_06(fact_drugs: pd.DataFrame, q19: pd.DataFrame, q03: pd.DataFrame) -> Path:
    fd = fact_drugs.sort_values(["total_drug_cost", "total_claims"], ascending=[False, False]).reset_index(drop=True)
    n_drugs = len(fd)
    fd["drug_pct"] = (fd.index + 1) / n_drugs * 100.0
    fd["cum_spend_pct"] = fd["total_drug_cost"].cumsum() / fd["total_drug_cost"].sum() * 100.0
    fd["cum_claims_pct"] = fd["total_claims"].cumsum() / fd["total_claims"].sum() * 100.0

    qs = q19[q19["row_type"] == "QUADRANT_SUMMARY"].copy()
    qs["claims_pct"] = qs["total_claims"] / qs["total_claims"].sum() * 100.0
    order = [
        "2. High Cost-per-Fill / High Volume (Blockbuster)",
        "1. High Cost-per-Fill / Low Volume (Ultra-Specialty)",
        "3. Low Cost-per-Fill / High Volume (Workhorse)",
        "4. Lower Cost-per-Fill / Lower Volume (Niche)",
    ]
    qs = qs.set_index("quadrant").loc[order].reset_index()

    rec = q03.iloc[0]  # Overall reconciliation row

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(16.5, 7.8), gridspec_kw={"width_ratios": [1.05, 1.12], "wspace": 0.25})

    # Left: Pareto Curve
    x = np.concatenate([[0.0], fd["drug_pct"].values])
    y_sp = np.concatenate([[0.0], fd["cum_spend_pct"].values])
    y_cl = np.concatenate([[0.0], fd["cum_claims_pct"].values])

    ax_l.plot(x, y_sp, color=NAVY, linewidth=2.8, label="Cumulative % of Gross Spend ($212.69B)")
    ax_l.plot(x, y_cl, color=TEAL, linewidth=2.2, linestyle="--", label="Cumulative % of Claims (1.39B)")
    ax_l.fill_between(x, y_cl, y_sp, color=BLUE, alpha=0.08)
    ax_l.plot([0, 100], [0, 100], color=LIGHT_SLATE, linestyle=":", linewidth=1.2, label="Equal Distribution Line")

    milestones = [
        (10,  (12, 24),  "Top 10 Drugs (0.32%)\n30.39% Spend | 4.10% Claims"),
        (100, (17, 63),  "Top 100 Drugs (3.18%)\n69.61% Spend | 29.09% Claims"),
        (250, (27, 81),  "Top 250 Drugs (7.95%)\n85.46% Spend | 62.12% Claims"),
        (500, (43, 92),  "Top 500 Drugs (15.90%)\n94.18% Spend | 88.34% Claims"),
    ]
    for rank_k, (tx, ty), lbl in milestones:
        row_k = fd.iloc[rank_k - 1]
        px, py = row_k["drug_pct"], row_k["cum_spend_pct"]
        ax_l.scatter([px], [py], color=CORAL, s=55, zorder=6, edgecolor="white", linewidth=1.0)
        ax_l.annotate(
            lbl,
            xy=(px, py),
            xytext=(tx, ty),
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFF7ED", edgecolor=CORAL, linewidth=0.8),
            arrowprops=dict(arrowstyle="->", color=CORAL, lw=1.1, connectionstyle="arc3,rad=-0.12"),
            zorder=7,
        )

    ax_l.set_xlim(-1.5, 102)
    ax_l.set_ylim(-2, 105)
    ax_l.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax_l.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax_l.set_xlabel("Cumulative % of 2023 Brand/Generic Drug Pairs (3,144 Pairs Sorted by Spend)", fontweight="bold")
    ax_l.set_ylabel("Cumulative Market Share (%)", fontweight="bold")
    ax_l.set_title("A. Pareto Spend Concentration Across 3,144 Drug Pairs", loc="left", pad=10, color=NAVY)
    style_clean_axes(ax_l, "both")
    ax_l.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.6)

    # Right: Quadrant Share of Spend vs Claims
    labels_q = [
        f"Blockbuster\n(69 drugs)\nMed: $777/fill",
        f"Ultra-Specialty\n(403 drugs)\nMed: $8,031/fill",
        f"Workhorse\n(403 drugs)\nMed: $30/fill",
        f"Niche\n(69 drugs)\nMed: $260/fill",
    ]
    x_q = np.arange(len(qs))
    w = 0.34
    ax_r.bar(x_q - 0.19, qs["pct_of_major_spend"], width=w, color=NAVY, label="Share of Major Drug Spend ($209.78B)")
    ax_r.bar(x_q + 0.19, qs["claims_pct"], width=w, color=TEAL, label="Share of Major Drug Claims (1.36B)")

    for i, row in enumerate(qs.itertuples()):
        ax_r.text(i - 0.21, row.pct_of_major_spend + 1.6, f"{row.pct_of_major_spend:.2f}%\n(${row.total_drug_cost_usd / 1e9:.1f}B)", ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=NAVY)
        ax_r.text(i + 0.21, row.claims_pct + 1.6, f"{row.claims_pct:.2f}%", ha="center", va="bottom", fontsize=8.1, fontweight="bold", color=TEAL)

    ax_r.set_xticks(x_q)
    ax_r.set_xticklabels(labels_q, fontsize=8.8, fontweight="bold")
    ax_r.set_xlim(-0.58, 4.42)
    ax_r.set_ylim(0, 114)
    ax_r.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax_r.set_ylabel("Share of >=$10M Drug Cohort (%)", fontweight="bold")
    ax_r.set_title("B. 2023 Drug Spend Quadrants (944 Drugs >= $10M = 98.6% Spend)", loc="left", pad=10, color=NAVY)
    style_clean_axes(ax_r, "y")
    ax_r.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.5)

    # Callout annotating CMS <11-claim provider censoring placed strictly in open space above Niche (x >= 2.52)
    cens_text = (
        "CMS <11-CLAIM CENSORING IMPACT\n"
        "───────────────────────────────────\n"
        f"• Provider Spend: {rec['spend_coverage_pct']:.2f}% ($212.69B/$275.81B)\n"
        f"• Provider Claims: {rec['claims_coverage_pct']:.2f}% (1.39B/1.62B)\n"
        "• Why 22.9% spend missing vs 13.8% claims:\n"
        "  Low-volume Ultra-Specialty prescriber\n"
        "  pairs (<11 claims) are omitted for privacy."
    )
    ax_r.text(
        2.50,
        52.0,
        cens_text,
        ha="left",
        va="center",
        fontsize=8.0,
        color="#0F172A",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="#FEF2F2", edgecolor=CRIMSON, linewidth=0.95),
    )

    fig.suptitle(
        "Extreme Market Concentration (2023): Top 250 Drugs (8.0%) Drive 85.5% of Spend; Ultra-Specialty Drives 24.9% on 0.6% of Claims",
        fontsize=13.5,
        fontweight="bold",
        color=NAVY,
        y=0.985,
        x=0.015,
        ha="left",
    )
    fig.text(
        0.015,
        0.942,
        "Pareto concentration across all 3,144 brand/generic pairs and 2x2 median-split quadrant segmentation for >=$10M drugs",
        fontsize=10.2,
        color=SLATE,
        ha="left",
    )
    add_footer(
        fig,
        "Source: 2023 CMS Part D Prescribers & Official Drug Summary reconciliation. Quadrant thresholds across 944 >=$10M drugs: median = 133,435.8 30-day fills & $529.37/fill. Pre-rebate gross spend.",
    )
    return save_chart(fig, "06_pareto_and_specialty_quadrant_2023.png")


# ---------------------------------------------------------------------------
# EXCEL WORKBOOK HELPERS & TAB BUILDERS
# ---------------------------------------------------------------------------
FILL_NAVY = PatternFill("solid", fgColor="0F2C59")
FILL_SLATE = PatternFill("solid", fgColor="334155")
FILL_SUBHDR = PatternFill("solid", fgColor="1E3A8A")
FILL_ZEBRA = PatternFill("solid", fgColor="F8FAFC")
FILL_TOTAL = PatternFill("solid", fgColor="E2E8F0")
FILL_CALLOUT = PatternFill("solid", fgColor="FFFBEB")
FILL_WARN = PatternFill("solid", fgColor="FEF2F2")
FILL_TEAL_SOFT = PatternFill("solid", fgColor="F0FDFA")

FONT_TITLE = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
FONT_SUBTITLE = Font(name="Calibri", size=10, italic=True, color="1E293B")
FONT_SEC = Font(name="Calibri", size=11, bold=True, color="0F2C59")
FONT_HDR = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
FONT_BODY = Font(name="Calibri", size=10, bold=False, color="0F172A")
FONT_BOLD = Font(name="Calibri", size=10, bold=True, color="0F172A")
FONT_WARN = Font(name="Calibri", size=9.5, bold=False, color="7F1D1D")
FONT_WARN_BOLD = Font(name="Calibri", size=10, bold=True, color="991B1B")

THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)
TOTAL_BORDER = Border(
    top=Side(style="medium", color="0F2C59"),
    bottom=Side(style="double", color="0F2C59"),
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
)

FMT_USD = "$#,##0.00"
FMT_USD_INT = "$#,##0"
FMT_USD_DEC4 = "$#,##0.0000"
FMT_INT = "#,##0"
FMT_FLOAT1 = "#,##0.0"
FMT_FLOAT2 = "#,##0.00"
FMT_PCT = "0.00%"


def write_banner(ws, title: str, subtitle: str, ncols: int) -> int:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    c1 = ws.cell(row=1, column=1, value=title)
    c1.font = FONT_TITLE
    c1.fill = FILL_NAVY
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
    c2 = ws.cell(row=2, column=1, value=subtitle)
    c2.font = FONT_SUBTITLE
    c2.fill = PatternFill("solid", fgColor="E2E8F0")
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 20
    return 4


def write_section_header(ws, row: int, text: str, ncols: int) -> int:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    c = ws.cell(row=row, column=1, value=text)
    c.font = FONT_SEC
    c.fill = PatternFill("solid", fgColor="DBEAFE")
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[row].height = 22
    return row + 1


def style_table_header(ws, row: int, headers: list[str], fill=FILL_SLATE) -> int:
    ws.row_dimensions[row].height = 26
    for col_idx, text in enumerate(headers, start=1):
        c = ws.cell(row=row, column=col_idx, value=text)
        c.font = FONT_HDR
        c.fill = fill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = THIN_BORDER
    return row + 1


def apply_row_style(ws, row: int, ncols: int, zebra: bool = False, is_total: bool = False, formats: dict[int, str] | None = None, alignments: dict[int, str] | None = None) -> None:
    ws.row_dimensions[row].height = 20 if not is_total else 22
    for col_idx in range(1, ncols + 1):
        c = ws.cell(row=row, column=col_idx)
        c.font = FONT_BOLD if is_total else FONT_BODY
        c.border = TOTAL_BORDER if is_total else THIN_BORDER
        if is_total:
            c.fill = FILL_TOTAL
        elif zebra:
            c.fill = FILL_ZEBRA
        if formats and col_idx in formats:
            c.number_format = formats[col_idx]
        horiz = alignments.get(col_idx, "right" if isinstance(c.value, (int, float)) or (isinstance(c.value, str) and c.value.startswith("=")) else "left") if alignments else (
            "right" if isinstance(c.value, (int, float)) or (isinstance(c.value, str) and c.value.startswith("=")) else "left"
        )
        c.alignment = Alignment(horizontal=horiz, vertical="center")


def auto_fit_columns(ws, min_width: int = 10, max_width: int = 44, skip_merged_rows: tuple[int, ...] = (1, 2)) -> None:
    merged_cells_coords = set()
    for rng in ws.merged_cells.ranges:
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                merged_cells_coords.add((r, c))

    for col in ws.columns:
        col_idx = col[0].column
        max_len = min_width
        for cell in col:
            if cell.row in skip_merged_rows or (cell.row, col_idx) in merged_cells_coords:
                continue
            val = cell.value
            if val is None:
                continue
            s = str(val)
            if s.startswith("="):
                # Estimate formatted width for formulas
                est = 15
                max_len = max(max_len, est)
            else:
                lines = s.split("\n")
                longest = max(len(line) for line in lines)
                # Account for currency/comma formatting
                if isinstance(val, (int, float)) and abs(val) >= 1e9:
                    longest += 6
                elif isinstance(val, (int, float)) and abs(val) >= 1e6:
                    longest += 4
                max_len = max(max_len, longest + 3)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len, min_width), max_width)


def build_excel_workbook(data: dict[str, pd.DataFrame]) -> Path:
    wb = openpyxl.Workbook()
    # Remove default sheet after creating named tabs
    ws_exec = wb.active
    ws_exec.title = "Executive_Summary"

    q01 = data["q01"]
    q02 = data["q02"].sort_values("year").reset_index(drop=True)
    q03 = data["q03"]
    q04 = data["q04"]
    q05 = data["q05"]
    q06 = data["q06"]
    q07 = data["q07"]
    q08 = data["q08"]
    q10 = data["q10"]
    q11 = data["q11"]
    q12 = data["q12"]
    q13 = data["q13"]
    q15 = data["q15"]
    q16 = data["q16"]
    q17 = data["q17"]
    q18 = data["q18"]

    # =========================================================================
    # TAB 1: Executive_Summary
    # =========================================================================
    ncols_1 = 11
    r = write_banner(
        ws_exec,
        "MEDICARE PART D ANALYTICS (2020–2024): EXECUTIVE SUMMARY & RECONCILIATION SCORECARD",
        "Official CMS Public Use Data | 2023 Provider-and-Drug (26.79M rows, 1.10M NPIs) + 2020–2024 Drug Spending (is_overall = TRUE)",
        ncols_1,
    )

    # Block A: 2023 KPI Scorecard
    r = write_section_header(ws_exec, r, "1. 2023 EXECUTIVE KPI SCORECARD", ncols_1)
    r = style_table_header(ws_exec, r, ["KPI Metric", "2023 Verified Value", "Share / Benchmark", "Dataset Scope & Analytical Notes", "", "", "", "", "", "", ""])
    ws_exec.merge_cells(start_row=r - 1, start_column=4, end_row=r - 1, end_column=ncols_1)

    k1 = q01.iloc[0]
    rec0 = q03.iloc[0]
    atc_cov = q05[q05["row_type"] == "SUMMARY"].set_index("cohort_or_item")
    pareto_m = q16[q16["row_type"] == "MILESTONE_THRESHOLD"].set_index("milestone_rank")
    kpis = [
        ("2023 Official CMS Overall Gross Spend", float(rec0["official_cms_2023_spend_usd"]), FMT_USD, "100.00% of Official 2023 Part D", "CMS 2020–2024 Spending by Drug (is_overall=TRUE, 3,405 drugs; pre-rebate)"),
        ("2023 Provider-and-Drug Reported Spend", float(k1["total_drug_cost_usd"]), FMT_USD, f"{rec0['spend_coverage_pct']:.2f}% of Official CMS Spend", "26,794,878 NPI-drug rows; gap reflects CMS <11-claim privacy omission"),
        ("2023 Official CMS Overall Total Claims", float(rec0["official_cms_2023_claims"]), FMT_INT, "100.00% of Official 2023 Claims", "CMS Drug Summary (1,616.69M claims across 3,405 drugs)"),
        ("2023 Provider-and-Drug Reported Claims", float(k1["total_claims"]), FMT_INT, f"{rec0['claims_coverage_pct']:.2f}% of Official CMS Claims", "1,393.57M claims (2,571.01M 30-day fills; 51.92 avg days/claim)"),
        ("2023 Distinct Prescribers (NPIs)", int(k1["distinct_prescribers"]), FMT_INT, "174 Specialties | 62 Partitions", "1,094,581 NPIs in 50 States + DC; 9,581 in Territories/Military/Foreign"),
        ("2023 Distinct Drug Pairs & Generics", int(k1["distinct_brand_names"]), FMT_INT, f"{int(k1['distinct_generic_molecules']):,} Distinct Generics", "3,144 Brand-Generic pairs (1,887 Brand, 1,072 Generic, 185 Device/Supply)"),
        ("2023 Provider Avg Cost / 30-Day Fill", float(k1["avg_cost_per_30day_fill_usd"]), FMT_USD, f"${float(k1['avg_cost_per_claim_usd']):,.2f} / Claim", "Brand $793.62/fill vs. Generic $14.13/fill weighted avg (56x gap)"),
        ("2023 WHO ATC Enrichment Coverage", float(atc_cov.loc["1. Matched to WHO ATC (RxNav + Clinical Overrides)", "share_of_2023_spend_pct"]) / 100.0, FMT_PCT, "99.94% Non-Device Drug Spend", "2,753/3,144 pairs matched via RxNav + 81 generic + 26 brand-route overrides"),
        ("2023 Top 100 / Top 250 Pareto Concentration", float(pareto_m.loc[250, "cumulative_spend_pct"]) / 100.0, FMT_PCT, f"Top 10: {pareto_m.loc[10, 'cumulative_spend_pct']:.2f}% | Top 100: {pareto_m.loc[100, 'cumulative_spend_pct']:.2f}%", "Top 250 of 3,144 drugs (7.95%) capture 85.46% of spend & 62.12% of claims"),
        ("2023 Suppressed Beneficiary Rows (<11)", int(k1["suppressed_beneficiary_rows"]), FMT_INT, f"{float(k1['suppressed_beneficiary_row_pct']):.2f}% of 26.79M Rows", "Preserved strictly as NULL (never imputed as 0; never summed as patients)"),
    ]
    for idx, (m_name, m_val, m_fmt, m_bench, m_note) in enumerate(kpis):
        ws_exec.cell(row=r, column=1, value=m_name)
        ws_exec.cell(row=r, column=2, value=m_val)
        ws_exec.cell(row=r, column=3, value=m_bench)
        ws_exec.merge_cells(start_row=r, start_column=4, end_row=r, end_column=ncols_1)
        ws_exec.cell(row=r, column=4, value=m_note)
        apply_row_style(ws_exec, r, ncols_1, zebra=(idx % 2 == 1), formats={2: m_fmt}, alignments={1: "left", 2: "right", 3: "center", 4: "left"})
        r += 1

    r += 1
    # Block B: 2020-2024 Macro Spending Trend with LIVE Excel Formulas
    r = write_section_header(ws_exec, r, "2. OFFICIAL CMS 5-YEAR MACRO SPENDING TREND (2020–2024, STRICTLY is_overall = TRUE)", ncols_1)
    macro_headers = [
        "Year",
        "Reported Drugs",
        "Distinct Generics",
        "Total Claims",
        "Total Dosage Units",
        "Total Gross Spending (USD)",
        "Weighted Cost / Claim",
        "YoY Spend Growth ($)",
        "YoY Spend Growth (%)",
        "YoY Claims Growth (%)",
        "Outlier / Suppressed Drugs",
    ]
    r = style_table_header(ws_exec, r, macro_headers, FILL_SUBHDR)
    macro_start_row = r
    for idx, row in q02.iterrows():
        yr_int = int(row["year"])
        ws_exec.cell(row=r, column=1, value=yr_int)
        ws_exec.cell(row=r, column=2, value=int(row["reported_drugs"]))
        ws_exec.cell(row=r, column=3, value=int(row["distinct_generic_molecules"]))
        ws_exec.cell(row=r, column=4, value=float(row["total_claims"]))
        ws_exec.cell(row=r, column=5, value=float(row["total_dosage_units"]))
        ws_exec.cell(row=r, column=6, value=float(row["total_spending_usd"]))
        ws_exec.cell(row=r, column=7, value=f"=F{r}/D{r}")
        if idx == 0:
            ws_exec.cell(row=r, column=8, value=" - ")
            ws_exec.cell(row=r, column=9, value=" - ")
            ws_exec.cell(row=r, column=10, value=" - ")
        else:
            ws_exec.cell(row=r, column=8, value=f"=F{r}-F{r-1}")
            ws_exec.cell(row=r, column=9, value=f"=(F{r}-F{r-1})/F{r-1}")
            ws_exec.cell(row=r, column=10, value=f"=(D{r}-D{r-1})/D{r-1}")
        ws_exec.cell(row=r, column=11, value=f"{int(row['outlier_flagged_drugs'])} outlier / {int(row['suppressed_beneficiary_drugs'])} supp.")
        apply_row_style(
            ws_exec,
            r,
            ncols_1,
            zebra=(idx % 2 == 1),
            formats={1: "0", 2: FMT_INT, 3: FMT_INT, 4: FMT_INT, 5: FMT_INT, 6: FMT_USD, 7: FMT_USD, 8: FMT_USD, 9: FMT_PCT, 10: FMT_PCT},
            alignments={1: "center", 11: "center"},
        )
        r += 1
    macro_end_row = r - 1
    # 5-Year Change / CAGR summary row
    ws_exec.cell(row=r, column=1, value="2020→2024")
    ws_exec.cell(row=r, column=2, value=f"=B{macro_end_row}-B{macro_start_row}")
    ws_exec.cell(row=r, column=3, value=f"=C{macro_end_row}-C{macro_start_row}")
    ws_exec.cell(row=r, column=4, value=f"=D{macro_end_row}-D{macro_start_row}")
    ws_exec.cell(row=r, column=5, value=f"=E{macro_end_row}-E{macro_start_row}")
    ws_exec.cell(row=r, column=6, value=f"=F{macro_end_row}-F{macro_start_row}")
    ws_exec.cell(row=r, column=7, value=f"=(F{macro_end_row}/F{macro_start_row})^(1/4)-1")
    ws_exec.cell(row=r, column=8, value=f"=F{macro_end_row}-F{macro_start_row}")
    ws_exec.cell(row=r, column=9, value=f"=(F{macro_end_row}-F{macro_start_row})/F{macro_start_row}")
    ws_exec.cell(row=r, column=10, value=f"=(D{macro_end_row}-D{macro_start_row})/D{macro_start_row}")
    ws_exec.cell(row=r, column=11, value="Col G = 4-Yr Spend CAGR")
    apply_row_style(
        ws_exec,
        r,
        ncols_1,
        is_total=True,
        formats={2: "+#,##0;-#,##0;0", 3: "+#,##0;-#,##0;0", 4: "+#,##0;-#,##0;0", 5: "+#,##0;-#,##0;0", 6: "+$#,##0.00;-$#,##0.00;$0.00", 7: FMT_PCT, 8: "+$#,##0.00;-$#,##0.00;$0.00", 9: FMT_PCT, 10: FMT_PCT},
        alignments={1: "center", 11: "center"},
    )
    r += 2

    # Block C: 2023 Reconciliation & <11 Privacy Suppression Audit
    r = write_section_header(ws_exec, r, "3. 2023 CROSS-DATASET RECONCILIATION & CMS <11-CLAIM SUPPRESSION AUDIT", ncols_1)
    rec_headers = [
        "Reconciliation / Claim Volume Tier",
        "Provider-Drug Rows",
        "Suppressed Bene Rows",
        "Suppressed Bene %",
        "Provider Claims",
        "Provider Gross Spend (USD)",
        "Official CMS 2023 Claims",
        "Official CMS 2023 Spend (USD)",
        "Claims Coverage / Share",
        "Spend Coverage / Share",
        "Spend Omitted (<11 Rule)",
    ]
    r = style_table_header(ws_exec, r, rec_headers, FILL_SLATE)
    # Row 0: Overall reconciliation
    r0 = q03.iloc[0]
    ws_exec.cell(row=r, column=1, value=str(r0["claim_volume_tier"]))
    ws_exec.cell(row=r, column=2, value=float(r0["provider_drug_rows"]))
    ws_exec.cell(row=r, column=3, value=float(r0["suppressed_bene_rows"]))
    ws_exec.cell(row=r, column=4, value=f"=C{r}/B{r}")
    ws_exec.cell(row=r, column=5, value=float(r0["total_claims"]))
    ws_exec.cell(row=r, column=6, value=float(r0["total_drug_cost_usd"]))
    ws_exec.cell(row=r, column=7, value=float(r0["official_cms_2023_claims"]))
    ws_exec.cell(row=r, column=8, value=float(r0["official_cms_2023_spend_usd"]))
    ws_exec.cell(row=r, column=9, value=f"=E{r}/G{r}")
    ws_exec.cell(row=r, column=10, value=f"=F{r}/H{r}")
    ws_exec.cell(row=r, column=11, value=f"=H{r}-F{r}")
    apply_row_style(
        ws_exec,
        r,
        ncols_1,
        is_total=True,
        formats={2: FMT_INT, 3: FMT_INT, 4: FMT_PCT, 5: FMT_INT, 6: FMT_USD, 7: FMT_INT, 8: FMT_USD, 9: FMT_PCT, 10: FMT_PCT, 11: FMT_USD},
    )
    reconcile_row = r
    r += 1
    tier_start = r
    for idx in range(1, len(q03)):
        tr = q03.iloc[idx]
        ws_exec.cell(row=r, column=1, value=str(tr["claim_volume_tier"]))
        ws_exec.cell(row=r, column=2, value=float(tr["provider_drug_rows"]))
        ws_exec.cell(row=r, column=3, value=float(tr["suppressed_bene_rows"]))
        ws_exec.cell(row=r, column=4, value=f"=C{r}/B{r}")
        ws_exec.cell(row=r, column=5, value=float(tr["total_claims"]))
        ws_exec.cell(row=r, column=6, value=float(tr["total_drug_cost_usd"]))
        ws_exec.cell(row=r, column=7, value=" - ")
        ws_exec.cell(row=r, column=8, value=" - ")
        ws_exec.cell(row=r, column=9, value=f"=E{r}/$E${reconcile_row}")
        ws_exec.cell(row=r, column=10, value=f"=F{r}/$F${reconcile_row}")
        ws_exec.cell(row=r, column=11, value=" - ")
        apply_row_style(
            ws_exec,
            r,
            ncols_1,
            zebra=(idx % 2 == 0),
            formats={2: FMT_INT, 3: FMT_INT, 4: FMT_PCT, 5: FMT_INT, 6: FMT_USD, 9: FMT_PCT, 10: FMT_PCT},
            alignments={7: "center", 8: "center", 11: "center"},
        )
        r += 1
    tier_end = r - 1
    ws_exec.cell(row=r, column=1, value="Sum of Volume Tiers (Cross-Check)")
    ws_exec.cell(row=r, column=2, value=f"=SUM(B{tier_start}:B{tier_end})")
    ws_exec.cell(row=r, column=3, value=f"=SUM(C{tier_start}:C{tier_end})")
    ws_exec.cell(row=r, column=4, value=f"=C{r}/B{r}")
    ws_exec.cell(row=r, column=5, value=f"=SUM(E{tier_start}:E{tier_end})")
    ws_exec.cell(row=r, column=6, value=f"=SUM(F{tier_start}:F{tier_end})")
    ws_exec.cell(row=r, column=7, value=" - ")
    ws_exec.cell(row=r, column=8, value=" - ")
    ws_exec.cell(row=r, column=9, value=f"=SUM(I{tier_start}:I{tier_end})")
    ws_exec.cell(row=r, column=10, value=f"=SUM(J{tier_start}:J{tier_end})")
    ws_exec.cell(row=r, column=11, value="$0.00 Drift")
    apply_row_style(
        ws_exec,
        r,
        ncols_1,
        is_total=True,
        formats={2: FMT_INT, 3: FMT_INT, 4: FMT_PCT, 5: FMT_INT, 6: FMT_USD, 9: FMT_PCT, 10: FMT_PCT},
        alignments={7: "center", 8: "center", 11: "center"},
    )
    r += 2

    # Block D: 3-Way Brand vs Generic vs Device Summary
    r = write_section_header(ws_exec, r, "4. 2023 3-WAY PRODUCT BREAKDOWN (SALT-NORMALIZED BRAND VS. GENERIC VS. MEDICAL DEVICE)", ncols_1)
    q04_headers = [
        "Product Tier",
        "Matching Rule Detail",
        "Drug Pairs",
        "Provider Rows",
        "Total Claims",
        "Claims Share %",
        "Total 30-Day Fills",
        "30d Fills Share %",
        "Total Gross Spend (USD)",
        "Spend Share %",
        "Cost / 30d Fill",
    ]
    r = style_table_header(ws_exec, r, q04_headers, FILL_SLATE)
    q04_start = r
    q04_tot_row = r + len(q04)
    for idx, row in q04.iterrows():
        ws_exec.cell(row=r, column=1, value=str(row["brand_generic_proxy"]))
        ws_exec.cell(row=r, column=2, value=str(row["brand_generic_rule_detail"]))
        ws_exec.cell(row=r, column=3, value=int(row["distinct_brand_generic_pairs"]))
        ws_exec.cell(row=r, column=4, value=float(row["provider_drug_rows"]))
        ws_exec.cell(row=r, column=5, value=float(row["total_claims"]))
        ws_exec.cell(row=r, column=6, value=f"=E{r}/$E${q04_tot_row}")
        ws_exec.cell(row=r, column=7, value=float(row["total_30day_fills"]))
        ws_exec.cell(row=r, column=8, value=f"=G{r}/$G${q04_tot_row}")
        ws_exec.cell(row=r, column=9, value=float(row["total_drug_cost_usd"]))
        ws_exec.cell(row=r, column=10, value=f"=I{r}/$I${q04_tot_row}")
        ws_exec.cell(row=r, column=11, value=f"=I{r}/G{r}")
        apply_row_style(
            ws_exec,
            r,
            ncols_1,
            zebra=(idx % 2 == 1),
            formats={3: FMT_INT, 4: FMT_INT, 5: FMT_INT, 6: FMT_PCT, 7: FMT_FLOAT1, 8: FMT_PCT, 9: FMT_USD, 10: FMT_PCT, 11: FMT_USD},
        )
        r += 1
    q04_end = r - 1
    ws_exec.cell(row=r, column=1, value="2023 Total (All Product Tiers)")
    ws_exec.cell(row=r, column=2, value="All Rules Combined")
    ws_exec.cell(row=r, column=3, value=f"=SUM(C{q04_start}:C{q04_end})")
    ws_exec.cell(row=r, column=4, value=f"=SUM(D{q04_start}:D{q04_end})")
    ws_exec.cell(row=r, column=5, value=f"=SUM(E{q04_start}:E{q04_end})")
    ws_exec.cell(row=r, column=6, value=f"=SUM(F{q04_start}:F{q04_end})")
    ws_exec.cell(row=r, column=7, value=f"=SUM(G{q04_start}:G{q04_end})")
    ws_exec.cell(row=r, column=8, value=f"=SUM(H{q04_start}:H{q04_end})")
    ws_exec.cell(row=r, column=9, value=f"=SUM(I{q04_start}:I{q04_end})")
    ws_exec.cell(row=r, column=10, value=f"=SUM(J{q04_start}:J{q04_end})")
    ws_exec.cell(row=r, column=11, value=f"=I{r}/G{r}")
    apply_row_style(
        ws_exec,
        r,
        ncols_1,
        is_total=True,
        formats={3: FMT_INT, 4: FMT_INT, 5: FMT_INT, 6: FMT_PCT, 7: FMT_FLOAT1, 8: FMT_PCT, 9: FMT_USD, 10: FMT_PCT, 11: FMT_USD},
    )
    r += 2

    # Block E: Mandatory Methodology & Caveats Box
    r = write_section_header(ws_exec, r, "5. MANDATORY METHODOLOGY & ANALYTICAL CAVEATS (READ BEFORE CITING)", ncols_1)
    caveats = [
        ("1. NO DOUBLE-COUNTING (is_overall = TRUE):", "CMS 2020–2024 Spending by Drug includes BOTH an 'Overall' row AND individual Manufacturer rows per drug. NEVER sum all rows together. Macro totals MUST filter is_overall = TRUE; manufacturer comparisons MUST filter is_overall = FALSE."),
        ("2. GROSS PRE-REBATE SPENDING:", "All CMS Part D dollar figures represent gross drug cost at point of sale (ingredient cost + dispensing fee + sales tax + vaccine admin fee), BEFORE confidential manufacturer rebates or DIR price concessions."),
        ("3. CENSUS DENOMINATOR FOR STATE PER-CAPITA:", "State per-capita figures divide Part D spend/claims by 2023 US Census total resident population (NOT state Medicare Part D enrollee counts, absent from CMS file). Older states appear higher per resident."),
        ("4. CMS <11 PRIVACY SUPPRESSION & NULL INTEGRITY:", "Rows with <11 claims are omitted from 2023 Provider-and-Drug (explaining 77.11% spend / 86.20% claims coverage vs. Drug Summary). Rows with <11 beneficiaries have NULL beneficiary counts (55.08% of rows) - preserved strictly as NULL, never 0, and never summed across prescribers as unique patient counts."),
        ("5. NDC LABELER CAVEAT (MANUFACTURER BENCHMARKS):", "CMS Mftr_Name records the NDC package labeler rather than ultimate M&A parent entity; divested, co-marketed, or unlisted labelers are excluded unless explicitly mapped."),
    ]
    for title_c, body_c in caveats:
        ws_exec.cell(row=r, column=1, value=title_c).font = FONT_WARN_BOLD
        ws_exec.cell(row=r, column=1).fill = FILL_WARN
        ws_exec.cell(row=r, column=1).border = THIN_BORDER
        ws_exec.cell(row=r, column=1).alignment = Alignment(horizontal="left", vertical="center")
        ws_exec.merge_cells(start_row=r, start_column=2, end_row=r, end_column=ncols_1)
        c_body = ws_exec.cell(row=r, column=2, value=body_c)
        c_body.font = FONT_WARN
        c_body.fill = FILL_WARN
        c_body.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        for ci in range(2, ncols_1 + 1):
            ws_exec.cell(row=r, column=ci).fill = FILL_WARN
            ws_exec.cell(row=r, column=ci).border = THIN_BORDER
        ws_exec.row_dimensions[r].height = 30
        r += 1

    ws_exec.freeze_panes = "A4"
    auto_fit_columns(ws_exec, min_width=13, max_width=40)
    ws_exec.column_dimensions["A"].width = 42
    ws_exec.column_dimensions["B"].width = 24
    ws_exec.column_dimensions["C"].width = 24

    # =========================================================================
    # TAB 2: Top_Drugs_2023
    # =========================================================================
    ws_top = wb.create_sheet("Top_Drugs_2023")
    ncols_2 = 16
    r = write_banner(
        ws_top,
        "2023 MEDICARE PART D: TOP 25 SPEND LEADERS & TOP 25 VOLUME WORKHORSES (49 UNIQUE DRUGS)",
        "Source: q06_top_25_drugs_spend_vs_volume_2023 | Note: Partial beneficiary counts intentionally excluded to prevent cross-prescriber patient double-counting.",
        ncols_2,
    )
    # Reference cell block for 2023 provider totals so shares use live formulas
    ws_top.cell(row=r, column=1, value="2023 Provider-Reported Benchmarks →").font = FONT_BOLD
    ws_top.cell(row=r, column=2, value="Total 2023 Claims:").font = FONT_BOLD
    c_bench_clm = ws_top.cell(row=r, column=3, value=float(k1["total_claims"]))
    c_bench_clm.number_format = FMT_INT
    c_bench_clm.font = FONT_BOLD
    ws_top.cell(row=r, column=4, value="Total 2023 Gross Spend:").font = FONT_BOLD
    c_bench_spd = ws_top.cell(row=r, column=5, value=float(k1["total_drug_cost_usd"]))
    c_bench_spd.number_format = FMT_USD
    c_bench_spd.font = FONT_BOLD
    ws_top.merge_cells(start_row=r, start_column=6, end_row=r, end_column=ncols_2)
    ws_top.cell(row=r, column=6, value="Eliquis ranks #1 in Spend ($17.39B) and #13 in Claims (20.16M): appearing in both Top 25 cohorts.").font = FONT_SUBTITLE
    ws_top.row_dimensions[r].height = 20
    bench_row = r
    r += 2

    # Split cleanly into Top 25 Spend Leaders first, then Remaining 24 Volume Workhorses
    top25_sp = q06[q06["spend_rank"] <= 25].sort_values("spend_rank").reset_index(drop=True)
    top25_vol_only = q06[q06["spend_rank"] > 25].sort_values("claims_rank").reset_index(drop=True)

    hdrs_2 = [
        "Spend Rank",
        "Claims Rank",
        "Drug Profile Tier",
        "Brand Name",
        "Generic Name",
        "Product Type",
        "WHO ATC Level 1",
        "WHO ATC Level 2",
        "Distinct Prescribers",
        "Total Claims",
        "% of 2023 Claims",
        "Total 30-Day Fills",
        "Total Gross Spend (USD)",
        "% of 2023 Spend",
        "Avg Cost / Claim",
        "Avg Cost / 30d Fill",
    ]

    for sec_title, df_sub in [
        ("SECTION A: TOP 25 SPEND LEADERS IN 2023 (SORTED BY GROSS SPEND RANK)", top25_sp),
        ("SECTION B: REMAINING TOP 25 VOLUME WORKHORSES IN 2023 (CLAIMS RANK #1–#25 EXCL. ELIQUIS)", top25_vol_only),
    ]:
        r = write_section_header(ws_top, r, sec_title, ncols_2)
        r = style_table_header(ws_top, r, hdrs_2, FILL_SUBHDR)
        sec_start = r
        for idx, row in df_sub.iterrows():
            ws_top.cell(row=r, column=1, value=int(row["spend_rank"]))
            ws_top.cell(row=r, column=2, value=int(row["claims_rank"]))
            ws_top.cell(row=r, column=3, value=str(row["drug_profile_tier"]))
            ws_top.cell(row=r, column=4, value=str(row["brand_name"]))
            ws_top.cell(row=r, column=5, value=str(row["generic_name"]))
            ws_top.cell(row=r, column=6, value=str(row["brand_generic_proxy"]))
            ws_top.cell(row=r, column=7, value=str(row["atc_level_1_label"]))
            ws_top.cell(row=r, column=8, value=str(row["atc_level_2_label"]))
            ws_top.cell(row=r, column=9, value=int(row["distinct_prescribers"]))
            ws_top.cell(row=r, column=10, value=float(row["total_claims"]))
            ws_top.cell(row=r, column=11, value=f"=J{r}/$C${bench_row}")
            ws_top.cell(row=r, column=12, value=float(row["total_30day_fills"]))
            ws_top.cell(row=r, column=13, value=float(row["total_drug_cost"]))
            ws_top.cell(row=r, column=14, value=f"=M{r}/$E${bench_row}")
            ws_top.cell(row=r, column=15, value=f"=M{r}/J{r}")
            ws_top.cell(row=r, column=16, value=f"=M{r}/L{r}")
            apply_row_style(
                ws_top,
                r,
                ncols_2,
                zebra=(idx % 2 == 1),
                formats={1: "0", 2: "0", 9: FMT_INT, 10: FMT_INT, 11: FMT_PCT, 12: FMT_FLOAT1, 13: FMT_USD, 14: FMT_PCT, 15: FMT_USD, 16: FMT_USD},
                alignments={1: "center", 2: "center", 6: "center"},
            )
            r += 1
        sec_end = r - 1
        ws_top.cell(row=r, column=1, value=" - ")
        ws_top.cell(row=r, column=2, value=" - ")
        ws_top.cell(row=r, column=3, value="Section Subtotal")
        ws_top.cell(row=r, column=4, value=f"=COUNTA(D{sec_start}:D{sec_end}) & \" Drugs\"")
        ws_top.cell(row=r, column=10, value=f"=SUM(J{sec_start}:J{sec_end})")
        ws_top.cell(row=r, column=11, value=f"=SUM(K{sec_start}:K{sec_end})")
        ws_top.cell(row=r, column=12, value=f"=SUM(L{sec_start}:L{sec_end})")
        ws_top.cell(row=r, column=13, value=f"=SUM(M{sec_start}:M{sec_end})")
        ws_top.cell(row=r, column=14, value=f"=SUM(N{sec_start}:N{sec_end})")
        ws_top.cell(row=r, column=15, value=f"=M{r}/J{r}")
        ws_top.cell(row=r, column=16, value=f"=M{r}/L{r}")
        apply_row_style(
            ws_top,
            r,
            ncols_2,
            is_total=True,
            formats={10: FMT_INT, 11: FMT_PCT, 12: FMT_FLOAT1, 13: FMT_USD, 14: FMT_PCT, 15: FMT_USD, 16: FMT_USD},
            alignments={1: "center", 2: "center", 4: "center"},
        )
        r += 2

    ws_top.freeze_panes = "E8"
    auto_fit_columns(ws_top, min_width=11, max_width=36, skip_merged_rows=(1, 2, 4))

    # =========================================================================
    # TAB 3: Macro_Growth_2020_2024
    # =========================================================================
    ws_mac = wb.create_sheet("Macro_Growth_2020_2024")
    ncols_3 = 15
    r = write_banner(
        ws_mac,
        "2020–2024 PART D GROWTH LEADERS & UNIT-PRICE INFLATION AUDIT (ISOLATING CLEAN VS. FLAGGED ANOMALIES)",
        "Source: q17 (GLP-1 & Dollar Growth Leaders) & q18 (Clean Unit-Price CAGR vs. CMS Outlier Flag / Multiple-Route / EUA Anomalies) | is_overall = TRUE",
        ncols_3,
    )

    r = write_section_header(ws_mac, r, "SECTION A: TOP 30 FOUR-YEAR DOLLAR GROWTH LEADERS (2020–2024)", ncols_3)
    h3a = [
        "4-Yr Growth Rank",
        "2024 Spend Rank",
        "Brand Name",
        "Multi-Route (*)",
        "Generic Name",
        "Therapy Spotlight",
        "2020 Spend (USD)",
        "2023 Spend (USD)",
        "2024 Spend (USD)",
        "2024 Claims",
        "4-Yr Dollar Growth ($)",
        "YoY 23→24 Growth ($)",
        "YoY 23→24 Growth (%)",
        "4-Yr Spend CAGR (%)",
        "CMS Unit Price CAGR (%)",
    ]
    r = style_table_header(ws_mac, r, h3a, FILL_SUBHDR)
    g_start = r
    for idx, row in q17.iterrows():
        ws_mac.cell(row=r, column=1, value=int(row["rank_4yr_dollar_growth"]))
        ws_mac.cell(row=r, column=2, value=int(row["rank_2024_total_spend"]))
        ws_mac.cell(row=r, column=3, value=str(row["brand_name"]))
        ws_mac.cell(row=r, column=4, value="Yes (*)" if bool(row["multiple_routes"]) else "No")
        ws_mac.cell(row=r, column=5, value=str(row["generic_name"]))
        ws_mac.cell(row=r, column=6, value=str(row["therapy_spotlight"]))
        s20 = None if pd.isna(row["spend_2020_usd"]) else float(row["spend_2020_usd"])
        s23 = None if pd.isna(row["spend_2023_usd"]) else float(row["spend_2023_usd"])
        s24 = float(row["spend_2024_usd"])
        ws_mac.cell(row=r, column=7, value=s20 if s20 is not None else " - ")
        ws_mac.cell(row=r, column=8, value=s23 if s23 is not None else " - ")
        ws_mac.cell(row=r, column=9, value=s24)
        ws_mac.cell(row=r, column=10, value=int(row["claims_2024"]))
        ws_mac.cell(row=r, column=11, value=f"=I{r}-IF(ISNUMBER(G{r}),G{r},0)")
        ws_mac.cell(row=r, column=12, value=f"=I{r}-IF(ISNUMBER(H{r}),H{r},0)")
        ws_mac.cell(row=r, column=13, value=f"=IF(ISNUMBER(H{r}),(I{r}-H{r})/H{r},\" - \")")
        ws_mac.cell(row=r, column=14, value=f"=IF(AND(ISNUMBER(G{r}),G{r}>0),(I{r}/G{r})^(1/4)-1,\"New Post-'20\")")
        up_cagr = None if pd.isna(row["cms_unit_price_cagr_20_24_pct"]) else float(row["cms_unit_price_cagr_20_24_pct"]) / 100.0
        ws_mac.cell(row=r, column=15, value=up_cagr if up_cagr is not None else " - ")
        apply_row_style(
            ws_mac,
            r,
            ncols_3,
            zebra=(idx % 2 == 1),
            formats={1: "0", 2: "0", 7: FMT_USD, 8: FMT_USD, 9: FMT_USD, 10: FMT_INT, 11: FMT_USD, 12: "+$#,##0.00;-$#,##0.00;$0.00", 13: FMT_PCT, 14: FMT_PCT, 15: FMT_PCT},
            alignments={1: "center", 2: "center", 4: "center"},
        )
        r += 1
    g_end = r - 1
    ws_mac.cell(row=r, column=1, value=" - ")
    ws_mac.cell(row=r, column=2, value=" - ")
    ws_mac.cell(row=r, column=3, value="Top 30 Growth Leaders Total")
    ws_mac.cell(row=r, column=7, value=f"=SUM(G{g_start}:G{g_end})")
    ws_mac.cell(row=r, column=8, value=f"=SUM(H{g_start}:H{g_end})")
    ws_mac.cell(row=r, column=9, value=f"=SUM(I{g_start}:I{g_end})")
    ws_mac.cell(row=r, column=10, value=f"=SUM(J{g_start}:J{g_end})")
    ws_mac.cell(row=r, column=11, value=f"=SUM(K{g_start}:K{g_end})")
    ws_mac.cell(row=r, column=12, value=f"=SUM(L{g_start}:L{g_end})")
    ws_mac.cell(row=r, column=13, value=f"=(I{r}-H{r})/H{r}")
    apply_row_style(
        ws_mac,
        r,
        ncols_3,
        is_total=True,
        formats={7: FMT_USD, 8: FMT_USD, 9: FMT_USD, 10: FMT_INT, 11: FMT_USD, 12: "+$#,##0.00;-$#,##0.00;$0.00", 13: FMT_PCT},
        alignments={1: "center", 2: "center"},
    )
    r += 2

    # Section B & C from q18: Clean vs Flagged Unit-Price Leaders
    h3b = [
        "Section Rank",
        "YoY Spike Rank",
        "Brand Name",
        "Generic Name",
        "Product Type",
        "Multi-Route (*)",
        "Mftr Count",
        "2024 Spend (USD)",
        "2024 Claims",
        "2020 Unit Cost",
        "2023 Unit Cost",
        "2024 Unit Cost",
        "23→24 Unit Chg %",
        "20→24 Unit CAGR %",
        "Exclusion / Anomaly Flag",
    ]
    for sec_key, sec_title, hdr_fill in [
        ("1_CLEAN_UNIT_PRICE_LEADERS", "SECTION B: CLEAN UNIT-PRICE INFLATION LEADERS (TOP 25: NO CMS OUTLIER FLAG, SINGLE ROUTE, NON-EUA)", FILL_SUBHDR),
        ("2_FLAGGED_OR_EUA_ANOMALIES", "SECTION C: FLAGGED CMS OUTLIERS, MULTIPLE-ROUTE (*) & EUA TRANSITION ANOMALIES (TOP 15: ISOLATED)", PatternFill("solid", fgColor="991B1B")),
    ]:
        r = write_section_header(ws_mac, r, sec_title, ncols_3)
        r = style_table_header(ws_mac, r, h3b, hdr_fill)
        sub18 = q18[q18["section"] == sec_key].reset_index(drop=True)
        for idx, row in sub18.iterrows():
            ws_mac.cell(row=r, column=1, value=int(row["rank_in_section"]))
            ws_mac.cell(row=r, column=2, value=int(row["rank_yoy_23_24_spike"]))
            ws_mac.cell(row=r, column=3, value=str(row["brand_name"]))
            ws_mac.cell(row=r, column=4, value=str(row["generic_name"]))
            ws_mac.cell(row=r, column=5, value=str(row["brand_generic_proxy"]))
            ws_mac.cell(row=r, column=6, value="Yes (*)" if bool(row["multiple_routes"]) else "No")
            ws_mac.cell(row=r, column=7, value=int(row["manufacturer_count"]))
            ws_mac.cell(row=r, column=8, value=float(row["spend_2024_usd"]))
            ws_mac.cell(row=r, column=9, value=int(row["claims_2024"]))
            u20 = None if pd.isna(row["unit_cost_2020_usd"]) else float(row["unit_cost_2020_usd"])
            u23 = None if pd.isna(row["unit_cost_2023_usd"]) else float(row["unit_cost_2023_usd"])
            u24 = float(row["unit_cost_2024_usd"])
            ws_mac.cell(row=r, column=10, value=u20 if u20 is not None else " - ")
            ws_mac.cell(row=r, column=11, value=u23 if u23 is not None else " - ")
            ws_mac.cell(row=r, column=12, value=u24)
            ws_mac.cell(row=r, column=13, value=f"=(L{r}-K{r})/K{r}" if u23 is not None else float(row["unit_cost_yoy_chg_23_24_pct"]) / 100.0)
            ws_mac.cell(row=r, column=14, value=float(row["unit_cost_4yr_cagr_20_24_pct"]) / 100.0)
            reason = "" if pd.isna(row["anomaly_exclusion_reason"]) else str(row["anomaly_exclusion_reason"])
            ws_mac.cell(row=r, column=15, value=reason if reason else "Clean (Flag=0)")
            apply_row_style(
                ws_mac,
                r,
                ncols_3,
                zebra=(idx % 2 == 1),
                formats={1: "0", 2: "0", 7: "0", 8: FMT_USD, 9: FMT_INT, 10: FMT_USD_DEC4, 11: FMT_USD_DEC4, 12: FMT_USD_DEC4, 13: FMT_PCT, 14: FMT_PCT},
                alignments={1: "center", 2: "center", 5: "center", 6: "center", 7: "center"},
            )
            r += 1
        r += 1

    ws_mac.freeze_panes = "D6"
    auto_fit_columns(ws_mac, min_width=11, max_width=36)

    # =========================================================================
    # TAB 4: WHO_ATC_Classes
    # =========================================================================
    ws_atc = wb.create_sheet("WHO_ATC_Classes")
    ncols_4 = 14
    r = write_banner(
        ws_atc,
        "2023 WHO ATC THERAPEUTIC ARCHITECTURE: LEVEL 1 ANATOMICAL CLASSES & TOP 20 LEVEL 2 SUBGROUPS",
        "Source: q07 & q08 | Enriched via RxNav WHO ATC + 81 generic & 26 brand-route clinical overrides (e.g., Jakafi→L01, Opzelura→D11, Restasis→S01)",
        ncols_4,
    )

    r = write_section_header(ws_atc, r, "SECTION A: WHO ATC LEVEL 1 CONCENTRATION (ALL 16 CATEGORIES INCLUDING DEVICE & UNMAPPED)", ncols_4)
    h4a = [
        "ATC L1 Code",
        "ATC Level 1 Anatomical Class",
        "Drug Pairs",
        "Distinct Generics",
        "Provider Rows",
        "Total Claims",
        "Claims Share %",
        "Total 30-Day Fills",
        "Total Gross Spend (USD)",
        "Spend Share %",
        "Cost / 30d Fill",
        "Brand Spend Share %",
        "Device Spend Share %",
        "Generic Claims Share %",
    ]
    r = style_table_header(ws_atc, r, h4a, FILL_SUBHDR)
    a1_start = r
    a1_tot = r + len(q07)
    for idx, row in q07.iterrows():
        ws_atc.cell(row=r, column=1, value=str(row["atc_level_1_code"]))
        ws_atc.cell(row=r, column=2, value=str(row["atc_level_1_label"]))
        ws_atc.cell(row=r, column=3, value=int(row["distinct_drug_pairs"]))
        ws_atc.cell(row=r, column=4, value=int(row["distinct_generics"]))
        ws_atc.cell(row=r, column=5, value=float(row["provider_drug_rows"]))
        ws_atc.cell(row=r, column=6, value=float(row["total_claims"]))
        ws_atc.cell(row=r, column=7, value=f"=F{r}/$F${a1_tot}")
        ws_atc.cell(row=r, column=8, value=float(row["total_30day_fills"]))
        ws_atc.cell(row=r, column=9, value=float(row["total_drug_cost_usd"]))
        ws_atc.cell(row=r, column=10, value=f"=I{r}/$I${a1_tot}")
        ws_atc.cell(row=r, column=11, value=f"=I{r}/H{r}")
        ws_atc.cell(row=r, column=12, value=float(row["brand_spend_share_pct"]) / 100.0)
        ws_atc.cell(row=r, column=13, value=float(row["device_spend_share_pct"]) / 100.0)
        ws_atc.cell(row=r, column=14, value=float(row["generic_claims_share_pct"]) / 100.0)
        apply_row_style(
            ws_atc,
            r,
            ncols_4,
            zebra=(idx % 2 == 1),
            formats={3: FMT_INT, 4: FMT_INT, 5: FMT_INT, 6: FMT_INT, 7: FMT_PCT, 8: FMT_FLOAT1, 9: FMT_USD, 10: FMT_PCT, 11: FMT_USD, 12: FMT_PCT, 13: FMT_PCT, 14: FMT_PCT},
            alignments={1: "center"},
        )
        r += 1
    a1_end = r - 1
    ws_atc.cell(row=r, column=1, value="ALL")
    ws_atc.cell(row=r, column=2, value="2023 Total (All ATC Classes + Device + Unmapped)")
    ws_atc.cell(row=r, column=3, value=f"=SUM(C{a1_start}:C{a1_end})")
    ws_atc.cell(row=r, column=4, value=" - ")
    ws_atc.cell(row=r, column=5, value=f"=SUM(E{a1_start}:E{a1_end})")
    ws_atc.cell(row=r, column=6, value=f"=SUM(F{a1_start}:F{a1_end})")
    ws_atc.cell(row=r, column=7, value=f"=SUM(G{a1_start}:G{a1_end})")
    ws_atc.cell(row=r, column=8, value=f"=SUM(H{a1_start}:H{a1_end})")
    ws_atc.cell(row=r, column=9, value=f"=SUM(I{a1_start}:I{a1_end})")
    ws_atc.cell(row=r, column=10, value=f"=SUM(J{a1_start}:J{a1_end})")
    ws_atc.cell(row=r, column=11, value=f"=I{r}/H{r}")
    ws_atc.cell(row=r, column=12, value=float(q04[q04["brand_generic_proxy"] == "Brand"]["spend_share_pct"].sum()) / 100.0)
    ws_atc.cell(row=r, column=13, value=float(q04[q04["brand_generic_proxy"] == "Medical Device / Supply"]["spend_share_pct"].sum()) / 100.0)
    ws_atc.cell(row=r, column=14, value=float(q04[q04["brand_generic_proxy"] == "Generic"]["claims_share_pct"].sum()) / 100.0)
    apply_row_style(
        ws_atc,
        r,
        ncols_4,
        is_total=True,
        formats={3: FMT_INT, 5: FMT_INT, 6: FMT_INT, 7: FMT_PCT, 8: FMT_FLOAT1, 9: FMT_USD, 10: FMT_PCT, 11: FMT_USD, 12: FMT_PCT, 13: FMT_PCT, 14: FMT_PCT},
        alignments={1: "center", 4: "center"},
    )
    r += 2

    # Section B: Top 20 ATC Level 2 Therapeutic Leaders
    r = write_section_header(ws_atc, r, "SECTION B: TOP 20 WHO ATC LEVEL 2 THERAPEUTIC SUBGROUPS BY 2023 GROSS SPEND", ncols_4)
    h4b = [
        "Spend Rank",
        "ATC L2 Code",
        "ATC Level 2 Therapeutic Class",
        "ATC Level 1 Parent",
        "Drug Pairs",
        "Generics",
        "Total Claims",
        "Total 30-Day Fills",
        "Total Gross Spend (USD)",
        "% of 2023 Spend",
        "Cost / 30d Fill",
        "Brand Spend Share %",
        "Top Brand in Class",
        "Top Brand Spend (USD)",
    ]
    r = style_table_header(ws_atc, r, h4b, FILL_SLATE)
    a2_start = r
    for idx, row in q08.iterrows():
        ws_atc.cell(row=r, column=1, value=int(row["rank_by_spend"]))
        ws_atc.cell(row=r, column=2, value=str(row["atc_level_2_code"]))
        ws_atc.cell(row=r, column=3, value=str(row["atc_level_2_label"]))
        ws_atc.cell(row=r, column=4, value=str(row["atc_level_1_label"]))
        ws_atc.cell(row=r, column=5, value=int(row["distinct_drug_pairs"]))
        ws_atc.cell(row=r, column=6, value=int(row["distinct_generics"]))
        ws_atc.cell(row=r, column=7, value=float(row["total_claims"]))
        ws_atc.cell(row=r, column=8, value=float(row["total_30day_fills"]))
        ws_atc.cell(row=r, column=9, value=float(row["total_drug_cost_usd"]))
        ws_atc.cell(row=r, column=10, value=f"=I{r}/$I${a1_tot}")
        ws_atc.cell(row=r, column=11, value=f"=I{r}/H{r}")
        ws_atc.cell(row=r, column=12, value=float(row["brand_spend_share_pct"]) / 100.0)
        ws_atc.cell(row=r, column=13, value=str(row["top_brand_in_class"]))
        ws_atc.cell(row=r, column=14, value=float(row["top_brand_cost"]))
        apply_row_style(
            ws_atc,
            r,
            ncols_4,
            zebra=(idx % 2 == 1),
            formats={1: "0", 5: FMT_INT, 6: FMT_INT, 7: FMT_INT, 8: FMT_FLOAT1, 9: FMT_USD, 10: FMT_PCT, 11: FMT_USD, 12: FMT_PCT, 14: FMT_USD},
            alignments={1: "center", 2: "center"},
        )
        r += 1
    a2_end = r - 1
    ws_atc.cell(row=r, column=1, value=" - ")
    ws_atc.cell(row=r, column=2, value="TOP 20")
    ws_atc.cell(row=r, column=3, value="Top 20 Therapeutic Subgroups Subtotal")
    ws_atc.cell(row=r, column=5, value=f"=SUM(E{a2_start}:E{a2_end})")
    ws_atc.cell(row=r, column=7, value=f"=SUM(G{a2_start}:G{a2_end})")
    ws_atc.cell(row=r, column=8, value=f"=SUM(H{a2_start}:H{a2_end})")
    ws_atc.cell(row=r, column=9, value=f"=SUM(I{a2_start}:I{a2_end})")
    ws_atc.cell(row=r, column=10, value=f"=SUM(J{a2_start}:J{a2_end})")
    ws_atc.cell(row=r, column=11, value=f"=I{r}/H{r}")
    ws_atc.cell(row=r, column=14, value=f"=SUM(N{a2_start}:N{a2_end})")
    apply_row_style(
        ws_atc,
        r,
        ncols_4,
        is_total=True,
        formats={5: FMT_INT, 7: FMT_INT, 8: FMT_FLOAT1, 9: FMT_USD, 10: FMT_PCT, 11: FMT_USD, 14: FMT_USD},
        alignments={1: "center", 2: "center"},
    )

    ws_atc.freeze_panes = "C6"
    auto_fit_columns(ws_atc, min_width=11, max_width=40)

    # =========================================================================
    # TAB 5: State_Rankings_50DC
    # =========================================================================
    ws_st = wb.create_sheet("State_Rankings_50DC")
    ncols_5 = 19
    r = write_banner(
        ws_st,
        "2023 GEOGRAPHIC PART D ANALYTICS: 50 US STATES + DC PER-CAPITA RANKINGS & 62-PARTITION AUDIT",
        "Source: q11 & q12 | DENOMINATOR CAVEAT: Per-capita metrics use 2023 US Census total resident population (NOT state Medicare Part D enrollee counts).",
        ncols_5,
    )

    # Section A: 62-partition rollup
    r = write_section_header(ws_st, r, "SECTION A: ALL 62 CMS STATE / TERRITORY / MILITARY PARTITION ROLLUP (RECONCILES TO $212.69B)", ncols_5)
    h5a = [
        "Partition Group",
        "Partition Count",
        "Codes Included",
        "Provider Rows",
        "Sum Distinct NPIs",
        "Total Claims",
        "Claims Share %",
        "Total Gross Spend (USD)",
        "Spend Share %",
        "Avg Cost / Claim",
        "Brand Spend Share %",
    ]
    r = style_table_header(ws_st, r, h5a, FILL_SLATE)
    p_start = r
    p_tot = r + len(q12)
    for idx, row in q12.iterrows():
        ws_st.cell(row=r, column=1, value=str(row["state_group"]))
        ws_st.cell(row=r, column=2, value=int(row["partition_count"]))
        ws_st.cell(row=r, column=3, value=str(row["state_codes_included"]))
        ws_st.cell(row=r, column=4, value=float(row["provider_drug_rows"]))
        ws_st.cell(row=r, column=5, value=float(row["sum_distinct_prescribers"]))
        ws_st.cell(row=r, column=6, value=float(row["total_claims"]))
        ws_st.cell(row=r, column=7, value=f"=F{r}/$F${p_tot}")
        ws_st.cell(row=r, column=8, value=float(row["total_drug_cost_usd"]))
        ws_st.cell(row=r, column=9, value=f"=H{r}/$H${p_tot}")
        ws_st.cell(row=r, column=10, value=f"=H{r}/F{r}")
        ws_st.cell(row=r, column=11, value=float(row["brand_spend_share_pct"]) / 100.0)
        apply_row_style(
            ws_st,
            r,
            11,
            zebra=(idx % 2 == 1),
            formats={2: "0", 4: FMT_INT, 5: FMT_INT, 6: FMT_INT, 7: FMT_PCT, 8: FMT_USD, 9: FMT_PCT, 10: FMT_USD, 11: FMT_PCT},
            alignments={2: "center"},
        )
        r += 1
    p_end = r - 1
    ws_st.cell(row=r, column=1, value="All 62 Partitions Total")
    ws_st.cell(row=r, column=2, value=f"=SUM(B{p_start}:B{p_end})")
    ws_st.cell(row=r, column=3, value="All CMS Partitions")
    ws_st.cell(row=r, column=4, value=f"=SUM(D{p_start}:D{p_end})")
    ws_st.cell(row=r, column=5, value=f"=SUM(E{p_start}:E{p_end})")
    ws_st.cell(row=r, column=6, value=f"=SUM(F{p_start}:F{p_end})")
    ws_st.cell(row=r, column=7, value=f"=SUM(G{p_start}:G{p_end})")
    ws_st.cell(row=r, column=8, value=f"=SUM(H{p_start}:H{p_end})")
    ws_st.cell(row=r, column=9, value=f"=SUM(I{p_start}:I{p_end})")
    ws_st.cell(row=r, column=10, value=f"=H{r}/F{r}")
    ws_st.cell(row=r, column=11, value=" - ")
    apply_row_style(
        ws_st,
        r,
        11,
        is_total=True,
        formats={2: "0", 4: FMT_INT, 5: FMT_INT, 6: FMT_INT, 7: FMT_PCT, 8: FMT_USD, 9: FMT_PCT, 10: FMT_USD},
        alignments={2: "center", 11: "center"},
    )
    r += 2

    # Section B: All 50 States + DC rankings
    r = write_section_header(ws_st, r, "SECTION B: 50 US STATES + DC PER-CAPITA & TOTAL SPEND RANKINGS (DENOMINATOR = 2023 CENSUS RESIDENT POP)", ncols_5)
    h5b = [
        "Per-Capita Rank",
        "Total Spend Rank",
        "State Code",
        "State Name",
        "Census Region",
        "2023 Census Pop",
        "Distinct Prescribers",
        "NPIs / 100k Pop",
        "Total Claims",
        "Total 30-Day Fills",
        "Total Gross Spend (USD)",
        "% of 50+DC Spend",
        "Spend / Capita (USD)",
        "Claims / Capita",
        "30d Fills / Capita",
        "Avg Cost / Claim",
        "Avg Cost / 30d Fill",
        "Brand Spend Share %",
        "Generic Claims Share %",
    ]
    r = style_table_header(ws_st, r, h5b, FILL_SUBHDR)
    st_start = r
    st_tot = r + len(q11)
    for idx, row in q11.iterrows():
        ws_st.cell(row=r, column=1, value=int(row["rank_per_capita_spend"]))
        ws_st.cell(row=r, column=2, value=int(row["rank_total_spend"]))
        ws_st.cell(row=r, column=3, value=str(row["state_code"]))
        ws_st.cell(row=r, column=4, value=str(row["state_name"]))
        ws_st.cell(row=r, column=5, value=str(row["census_region"]))
        ws_st.cell(row=r, column=6, value=int(row["population_2023"]))
        ws_st.cell(row=r, column=7, value=int(row["distinct_prescribers"]))
        ws_st.cell(row=r, column=8, value=f"=G{r}/F{r}*100000")
        ws_st.cell(row=r, column=9, value=float(row["total_claims"]))
        ws_st.cell(row=r, column=10, value=float(row["total_30day_fills"]))
        ws_st.cell(row=r, column=11, value=float(row["total_drug_cost_usd"]))
        ws_st.cell(row=r, column=12, value=f"=K{r}/$K${st_tot}")
        ws_st.cell(row=r, column=13, value=f"=K{r}/F{r}")
        ws_st.cell(row=r, column=14, value=f"=I{r}/F{r}")
        ws_st.cell(row=r, column=15, value=f"=J{r}/F{r}")
        ws_st.cell(row=r, column=16, value=f"=K{r}/I{r}")
        ws_st.cell(row=r, column=17, value=f"=K{r}/J{r}")
        ws_st.cell(row=r, column=18, value=float(row["brand_spend_share_pct"]) / 100.0)
        ws_st.cell(row=r, column=19, value=float(row["generic_claims_share_pct"]) / 100.0)
        apply_row_style(
            ws_st,
            r,
            ncols_5,
            zebra=(idx % 2 == 1),
            formats={1: "0", 2: "0", 6: FMT_INT, 7: FMT_INT, 8: FMT_FLOAT2, 9: FMT_INT, 10: FMT_FLOAT1, 11: FMT_USD, 12: FMT_PCT, 13: FMT_USD, 14: FMT_FLOAT2, 15: FMT_FLOAT2, 16: FMT_USD, 17: FMT_USD, 18: FMT_PCT, 19: FMT_PCT},
            alignments={1: "center", 2: "center", 3: "center", 5: "center"},
        )
        r += 1
    st_end = r - 1
    ws_st.cell(row=r, column=1, value=" - ")
    ws_st.cell(row=r, column=2, value=" - ")
    ws_st.cell(row=r, column=3, value="US")
    ws_st.cell(row=r, column=4, value="50 States + DC Total / Weighted Avg")
    ws_st.cell(row=r, column=5, value="All Regions")
    ws_st.cell(row=r, column=6, value=f"=SUM(F{st_start}:F{st_end})")
    ws_st.cell(row=r, column=7, value=f"=SUM(G{st_start}:G{st_end})")
    ws_st.cell(row=r, column=8, value=f"=G{r}/F{r}*100000")
    ws_st.cell(row=r, column=9, value=f"=SUM(I{st_start}:I{st_end})")
    ws_st.cell(row=r, column=10, value=f"=SUM(J{st_start}:J{st_end})")
    ws_st.cell(row=r, column=11, value=f"=SUM(K{st_start}:K{st_end})")
    ws_st.cell(row=r, column=12, value=f"=SUM(L{st_start}:L{st_end})")
    ws_st.cell(row=r, column=13, value=f"=K{r}/F{r}")
    ws_st.cell(row=r, column=14, value=f"=I{r}/F{r}")
    ws_st.cell(row=r, column=15, value=f"=J{r}/F{r}")
    ws_st.cell(row=r, column=16, value=f"=K{r}/I{r}")
    ws_st.cell(row=r, column=17, value=f"=K{r}/J{r}")
    ws_st.cell(row=r, column=18, value=float(q12.loc[q12["state_group"] == "50 US States + DC", "brand_spend_share_pct"].iloc[0]) / 100.0)
    ws_st.cell(row=r, column=19, value=" - ")
    apply_row_style(
        ws_st,
        r,
        ncols_5,
        is_total=True,
        formats={6: FMT_INT, 7: FMT_INT, 8: FMT_FLOAT2, 9: FMT_INT, 10: FMT_FLOAT1, 11: FMT_USD, 12: FMT_PCT, 13: FMT_USD, 14: FMT_FLOAT2, 15: FMT_FLOAT2, 16: FMT_USD, 17: FMT_USD, 18: FMT_PCT},
        alignments={1: "center", 2: "center", 3: "center", 5: "center", 19: "center"},
    )

    ws_st.freeze_panes = "E12"
    auto_fit_columns(ws_st, min_width=10, max_width=34)

    # =========================================================================
    # TAB 6: Specialty_Economics
    # =========================================================================
    ws_sp = wb.create_sheet("Specialty_Economics")
    ncols_6 = 17
    r = write_banner(
        ws_sp,
        "2023 PRESCRIBING SPECIALTY ECONOMICS & CROSS-SPECIALTY BLOCKBUSTER COMPARISON",
        "Source: q13 (Top 25 Specialties) & q15 (Cross-Specialty Drug Fill-Cost Comparison) | 2023 Provider-and-Drug Benchmark = $212.69B",
        ncols_6,
    )
    ws_sp.cell(row=r, column=1, value="2023 Provider-Reported Grand Totals →").font = FONT_BOLD
    ws_sp.cell(row=r, column=2, value="Prescribers:").font = FONT_BOLD
    c_sp_npi = ws_sp.cell(row=r, column=3, value=int(k1["distinct_prescribers"]))
    c_sp_npi.number_format = FMT_INT
    c_sp_npi.font = FONT_BOLD
    ws_sp.cell(row=r, column=4, value="Claims:").font = FONT_BOLD
    c_sp_clm = ws_sp.cell(row=r, column=5, value=float(k1["total_claims"]))
    c_sp_clm.number_format = FMT_INT
    c_sp_clm.font = FONT_BOLD
    ws_sp.cell(row=r, column=6, value="Gross Spend:").font = FONT_BOLD
    c_sp_usd = ws_sp.cell(row=r, column=7, value=float(k1["total_drug_cost_usd"]))
    c_sp_usd.number_format = FMT_USD
    c_sp_usd.font = FONT_BOLD
    ws_sp.row_dimensions[r].height = 20
    sp_bench_row = r
    r += 2

    r = write_section_header(ws_sp, r, "SECTION A: TOP 25 PRESCRIBING SPECIALTIES BY 2023 GROSS SPEND (CAPTURE 96.34% OF ALL SPEND)", ncols_6)
    h6a = [
        "Spend Rank",
        "Claims Rank",
        "Prescribing Specialty",
        "Distinct Prescribers",
        "% of All NPIs",
        "Distinct Drugs",
        "Total Claims",
        "% of 2023 Claims",
        "Total 30-Day Fills",
        "Total Gross Spend (USD)",
        "% of 2023 Spend",
        "Spend / Prescriber",
        "Claims / Prescriber",
        "Avg Cost / Claim",
        "Avg Cost / 30d Fill",
        "Brand Spend Share %",
        "Generic Claims Share %",
    ]
    r = style_table_header(ws_sp, r, h6a, FILL_SUBHDR)
    s1_start = r
    for idx, row in q13.iterrows():
        ws_sp.cell(row=r, column=1, value=int(row["spend_rank"]))
        ws_sp.cell(row=r, column=2, value=int(row["claims_rank"]))
        ws_sp.cell(row=r, column=3, value=str(row["specialty"]))
        ws_sp.cell(row=r, column=4, value=int(row["distinct_prescribers"]))
        ws_sp.cell(row=r, column=5, value=f"=D{r}/$C${sp_bench_row}")
        ws_sp.cell(row=r, column=6, value=int(row["distinct_drugs"]))
        ws_sp.cell(row=r, column=7, value=float(row["total_claims"]))
        ws_sp.cell(row=r, column=8, value=f"=G{r}/$E${sp_bench_row}")
        ws_sp.cell(row=r, column=9, value=float(row["total_30day_fills"]))
        ws_sp.cell(row=r, column=10, value=float(row["total_drug_cost_usd"]))
        ws_sp.cell(row=r, column=11, value=f"=J{r}/$G${sp_bench_row}")
        ws_sp.cell(row=r, column=12, value=f"=J{r}/D{r}")
        ws_sp.cell(row=r, column=13, value=f"=G{r}/D{r}")
        ws_sp.cell(row=r, column=14, value=f"=J{r}/G{r}")
        ws_sp.cell(row=r, column=15, value=f"=J{r}/I{r}")
        ws_sp.cell(row=r, column=16, value=float(row["brand_share_pct"]) / 100.0)
        ws_sp.cell(row=r, column=17, value=float(row["generic_claims_share_pct"]) / 100.0)
        apply_row_style(
            ws_sp,
            r,
            ncols_6,
            zebra=(idx % 2 == 1),
            formats={1: "0", 2: "0", 4: FMT_INT, 5: FMT_PCT, 6: FMT_INT, 7: FMT_INT, 8: FMT_PCT, 9: FMT_FLOAT1, 10: FMT_USD, 11: FMT_PCT, 12: FMT_USD, 13: FMT_FLOAT1, 14: FMT_USD, 15: FMT_USD, 16: FMT_PCT, 17: FMT_PCT},
            alignments={1: "center", 2: "center"},
        )
        r += 1
    s1_end = r - 1
    ws_sp.cell(row=r, column=1, value=" - ")
    ws_sp.cell(row=r, column=2, value=" - ")
    ws_sp.cell(row=r, column=3, value="Top 25 Specialties Subtotal")
    ws_sp.cell(row=r, column=4, value=f"=SUM(D{s1_start}:D{s1_end})")
    ws_sp.cell(row=r, column=5, value=f"=SUM(E{s1_start}:E{s1_end})")
    ws_sp.cell(row=r, column=6, value=" - ")
    ws_sp.cell(row=r, column=7, value=f"=SUM(G{s1_start}:G{s1_end})")
    ws_sp.cell(row=r, column=8, value=f"=SUM(H{s1_start}:H{s1_end})")
    ws_sp.cell(row=r, column=9, value=f"=SUM(I{s1_start}:I{s1_end})")
    ws_sp.cell(row=r, column=10, value=f"=SUM(J{s1_start}:J{s1_end})")
    ws_sp.cell(row=r, column=11, value=f"=SUM(K{s1_start}:K{s1_end})")
    ws_sp.cell(row=r, column=12, value=f"=J{r}/D{r}")
    ws_sp.cell(row=r, column=13, value=f"=G{r}/D{r}")
    ws_sp.cell(row=r, column=14, value=f"=J{r}/G{r}")
    ws_sp.cell(row=r, column=15, value=f"=J{r}/I{r}")
    apply_row_style(
        ws_sp,
        r,
        ncols_6,
        is_total=True,
        formats={4: FMT_INT, 5: FMT_PCT, 7: FMT_INT, 8: FMT_PCT, 9: FMT_FLOAT1, 10: FMT_USD, 11: FMT_PCT, 12: FMT_USD, 13: FMT_FLOAT1, 14: FMT_USD, 15: FMT_USD},
        alignments={1: "center", 2: "center", 6: "center"},
    )
    r += 2

    # Section B: Cross-specialty blockbuster comparison
    r = write_section_header(ws_sp, r, "SECTION B: CROSS-SPECIALTY PRESCRIBING & COST-PER-30-DAY-FILL COMPARISON (7 FLAGSHIP BRANDS)", ncols_6)
    h6b = [
        "Brand Name",
        "Generic Name",
        "Specialty Rank (for Drug)",
        "Specialty",
        "Distinct Prescribers",
        "Total Claims",
        "Total 30-Day Fills",
        "Total Gross Spend (USD)",
        "% of Drug 2023 Spend",
        "Avg Cost / Claim",
        "Avg Cost / 30d Fill",
    ]
    r = style_table_header(ws_sp, r, h6b, FILL_SLATE)
    for idx, row in q15.iterrows():
        ws_sp.cell(row=r, column=1, value=str(row["brand_name"]))
        ws_sp.cell(row=r, column=2, value=str(row["generic_name"]))
        ws_sp.cell(row=r, column=3, value=int(row["spec_rank_for_drug"]))
        ws_sp.cell(row=r, column=4, value=str(row["specialty"]))
        ws_sp.cell(row=r, column=5, value=int(row["distinct_prescribers"]))
        ws_sp.cell(row=r, column=6, value=float(row["total_claims"]))
        ws_sp.cell(row=r, column=7, value=float(row["total_30day_fills"]))
        ws_sp.cell(row=r, column=8, value=float(row["total_drug_cost_usd"]))
        ws_sp.cell(row=r, column=9, value=float(row["pct_of_drug_2023_spend"]) / 100.0)
        ws_sp.cell(row=r, column=10, value=f"=H{r}/F{r}")
        ws_sp.cell(row=r, column=11, value=f"=H{r}/G{r}")
        apply_row_style(
            ws_sp,
            r,
            11,
            zebra=(idx % 2 == 1),
            formats={3: "0", 5: FMT_INT, 6: FMT_INT, 7: FMT_FLOAT1, 8: FMT_USD, 9: FMT_PCT, 10: FMT_USD, 11: FMT_USD},
            alignments={3: "center"},
        )
        r += 1

    ws_sp.freeze_panes = "D8"
    auto_fit_columns(ws_sp, min_width=11, max_width=36, skip_merged_rows=(1, 2, 4))

    # =========================================================================
    # TAB 7: Pharma_Company_Benchmarks
    # =========================================================================
    ws_ph = wb.create_sheet("Pharma_Company_Benchmarks")
    ncols_7 = 13
    r = write_banner(
        ws_ph,
        "2020–2024 MANUFACTURER BENCHMARKS: GLOBAL INNOVATORS VS. INDIAN GENERIC LEADERS",
        "Source: q10 (strictly is_overall = FALSE) | Highlights 58x Cost-per-Claim Gap ($1,202 Innovators vs. $20.70 Indian Generics) & Massive Indian Volume Footprint",
        ncols_7,
    )

    r = write_section_header(ws_ph, r, "SECTION A: COHORT-LEVEL BENCHMARK SUMMARY (LIVE SUMIF FORMULAS FROM COMPANY TABLE BELOW)", ncols_7)
    h7a = [
        "Cohort Type",
        "Company Groups",
        "Sum Active Drugs ('24)",
        "Cumulative Spend ('20–'24)",
        "Cumulative Claims ('20–'24)",
        "2020 Spend (USD)",
        "2023 Spend (USD)",
        "2024 Spend (USD)",
        "2024 Claims",
        "Spend Growth '20→'24",
        "2024 Avg Cost / Claim",
        "Share of 2024 CMS Spend ($288.67B)",
        "Share of 2024 CMS Claims (1.71B)",
    ]
    r = style_table_header(ws_ph, r, h7a, FILL_SLATE)
    # Placeholders for Cohort Summary rows (we'll wire formulas once table range is known!)
    cohort_summary_start = r
    r += 3  # 2 cohort rows + 1 combined row
    r += 1

    r = write_section_header(ws_ph, r, "SECTION B: COMPANY-BY-COMPANY NDC LABELER BENCHMARKS (2020–2024)", ncols_7)
    h7b = [
        "Cohort Type",
        "Company Benchmark Group",
        "Active Drugs ('24)",
        "Cumulative Spend ('20–'24)",
        "Cumulative Claims ('20–'24)",
        "2020 Spend (USD)",
        "2023 Spend (USD)",
        "2024 Spend (USD)",
        "2024 Claims",
        "Spend Growth '20→'24",
        "2024 Avg Cost / Claim",
        "Matched CMS NDC Labelers",
        "NDC Labeler Caveat",
    ]
    r = style_table_header(ws_ph, r, h7b, FILL_SUBHDR)
    comp_start = r
    for idx, row in q10.iterrows():
        ws_ph.cell(row=r, column=1, value=str(row["cohort_type"]))
        ws_ph.cell(row=r, column=2, value=str(row["company_benchmark_group"]))
        ws_ph.cell(row=r, column=3, value=int(row["active_drugs_2024"]))
        ws_ph.cell(row=r, column=4, value=float(row["cumulative_spend_2020_2024_usd"]))
        ws_ph.cell(row=r, column=5, value=float(row["cumulative_claims_2020_2024"]))
        ws_ph.cell(row=r, column=6, value=float(row["spend_2020_usd"]))
        ws_ph.cell(row=r, column=7, value=float(row["spend_2023_usd"]))
        ws_ph.cell(row=r, column=8, value=float(row["spend_2024_usd"]))
        ws_ph.cell(row=r, column=9, value=float(row["claims_2024"]))
        ws_ph.cell(row=r, column=10, value=f"=(H{r}-F{r})/F{r}")
        ws_ph.cell(row=r, column=11, value=f"=H{r}/I{r}")
        ws_ph.cell(row=r, column=12, value=str(row["matched_ndc_labelers"]))
        ws_ph.cell(row=r, column=13, value=str(row["ndc_labeler_caveat"]))
        apply_row_style(
            ws_ph,
            r,
            ncols_7,
            zebra=(idx % 2 == 1),
            formats={3: FMT_INT, 4: FMT_USD, 5: FMT_INT, 6: FMT_USD, 7: FMT_USD, 8: FMT_USD, 9: FMT_INT, 10: FMT_PCT, 11: FMT_USD},
            alignments={1: "center"},
        )
        r += 1
    comp_end = r - 1

    # Now populate Section A Cohort Summary formulas using exact comp_start:comp_end!
    cms24_spend = float(q02.loc[q02["year"] == 2024, "total_spending_usd"].iloc[0])
    cms24_claims = float(q02.loc[q02["year"] == 2024, "total_claims"].iloc[0])
    for offset, cohort_name in enumerate(["Global Innovator", "Indian Generic"]):
        sr = cohort_summary_start + offset
        ws_ph.cell(row=sr, column=1, value=cohort_name)
        ws_ph.cell(row=sr, column=2, value=f'=COUNTIF(A{comp_start}:A{comp_end},"{cohort_name}")')
        ws_ph.cell(row=sr, column=3, value=f'=SUMIF(A{comp_start}:A{comp_end},"{cohort_name}",C{comp_start}:C{comp_end})')
        ws_ph.cell(row=sr, column=4, value=f'=SUMIF(A{comp_start}:A{comp_end},"{cohort_name}",D{comp_start}:D{comp_end})')
        ws_ph.cell(row=sr, column=5, value=f'=SUMIF(A{comp_start}:A{comp_end},"{cohort_name}",E{comp_start}:E{comp_end})')
        ws_ph.cell(row=sr, column=6, value=f'=SUMIF(A{comp_start}:A{comp_end},"{cohort_name}",F{comp_start}:F{comp_end})')
        ws_ph.cell(row=sr, column=7, value=f'=SUMIF(A{comp_start}:A{comp_end},"{cohort_name}",G{comp_start}:G{comp_end})')
        ws_ph.cell(row=sr, column=8, value=f'=SUMIF(A{comp_start}:A{comp_end},"{cohort_name}",H{comp_start}:H{comp_end})')
        ws_ph.cell(row=sr, column=9, value=f'=SUMIF(A{comp_start}:A{comp_end},"{cohort_name}",I{comp_start}:I{comp_end})')
        ws_ph.cell(row=sr, column=10, value=f"=(H{sr}-F{sr})/F{sr}")
        ws_ph.cell(row=sr, column=11, value=f"=H{sr}/I{sr}")
        ws_ph.cell(row=sr, column=12, value=f"=H{sr}/{cms24_spend}")
        ws_ph.cell(row=sr, column=13, value=f"=I{sr}/{cms24_claims}")
        apply_row_style(
            ws_ph,
            sr,
            ncols_7,
            zebra=(offset == 1),
            formats={2: "0", 3: FMT_INT, 4: FMT_USD, 5: FMT_INT, 6: FMT_USD, 7: FMT_USD, 8: FMT_USD, 9: FMT_INT, 10: FMT_PCT, 11: FMT_USD, 12: FMT_PCT, 13: FMT_PCT},
            alignments={1: "center", 2: "center"},
        )

    tot_sr = cohort_summary_start + 2
    ws_ph.cell(row=tot_sr, column=1, value="Combined Tracked Cohort")
    ws_ph.cell(row=tot_sr, column=2, value=f"=SUM(B{cohort_summary_start}:B{cohort_summary_start+1})")
    ws_ph.cell(row=tot_sr, column=3, value=f"=SUM(C{cohort_summary_start}:C{cohort_summary_start+1})")
    ws_ph.cell(row=tot_sr, column=4, value=f"=SUM(D{cohort_summary_start}:D{cohort_summary_start+1})")
    ws_ph.cell(row=tot_sr, column=5, value=f"=SUM(E{cohort_summary_start}:E{cohort_summary_start+1})")
    ws_ph.cell(row=tot_sr, column=6, value=f"=SUM(F{cohort_summary_start}:F{cohort_summary_start+1})")
    ws_ph.cell(row=tot_sr, column=7, value=f"=SUM(G{cohort_summary_start}:G{cohort_summary_start+1})")
    ws_ph.cell(row=tot_sr, column=8, value=f"=SUM(H{cohort_summary_start}:H{cohort_summary_start+1})")
    ws_ph.cell(row=tot_sr, column=9, value=f"=SUM(I{cohort_summary_start}:I{cohort_summary_start+1})")
    ws_ph.cell(row=tot_sr, column=10, value=f"=(H{tot_sr}-F{tot_sr})/F{tot_sr}")
    ws_ph.cell(row=tot_sr, column=11, value=f"=H{tot_sr}/I{tot_sr}")
    ws_ph.cell(row=tot_sr, column=12, value=f"=SUM(L{cohort_summary_start}:L{cohort_summary_start+1})")
    ws_ph.cell(row=tot_sr, column=13, value=f"=SUM(M{cohort_summary_start}:M{cohort_summary_start+1})")
    apply_row_style(
        ws_ph,
        tot_sr,
        ncols_7,
        is_total=True,
        formats={2: "0", 3: FMT_INT, 4: FMT_USD, 5: FMT_INT, 6: FMT_USD, 7: FMT_USD, 8: FMT_USD, 9: FMT_INT, 10: FMT_PCT, 11: FMT_USD, 12: FMT_PCT, 13: FMT_PCT},
        alignments={1: "center", 2: "center"},
    )

    r += 1
    ws_ph.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ncols_7)
    c_cav = ws_ph.cell(
        row=r,
        column=1,
        value="IMPORTANT NDC LABELER CAVEAT: CMS Mftr_Name records the NDC package labeler rather than ultimate M&A parent corporation. Divested, co-marketed, or unlisted labeler strings are excluded unless explicitly listed in 'Matched CMS NDC Labelers'. Also note: 'Sum Active Drugs' sums distinct drugs per company group (molecules sold by multiple generic companies appear in each company's count).",
    )
    c_cav.font = FONT_WARN_BOLD
    c_cav.fill = FILL_WARN
    c_cav.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    for ci in range(1, ncols_7 + 1):
        ws_ph.cell(row=r, column=ci).fill = FILL_WARN
        ws_ph.cell(row=r, column=ci).border = THIN_BORDER
    ws_ph.row_dimensions[r].height = 34

    ws_ph.freeze_panes = "C6"
    auto_fit_columns(ws_ph, min_width=12, max_width=40)
    ws_ph.column_dimensions["L"].width = 36
    ws_ph.column_dimensions["M"].width = 38

    WORKBOOK_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(WORKBOOK_PATH)
    print(f"  [WORKBOOK OK] {WORKBOOK_PATH} (tabs={wb.sheetnames})")
    return WORKBOOK_PATH


def main() -> int:
    configure_mpl()
    print("Loading verified SQL outputs and star-schema tables...")
    data = {
        "q01": pd.read_csv(SQL_DIR / "q01_executive_kpis_2023.csv"),
        "q02": pd.read_csv(SQL_DIR / "q02_spending_trend_2020_2024.csv"),
        "q03": pd.read_csv(SQL_DIR / "q03_cms_suppression_and_reconciliation.csv"),
        "q04": pd.read_csv(SQL_DIR / "q04_brand_vs_generic_proxy_breakdown.csv"),
        "q05": pd.read_csv(SQL_DIR / "q05_atc_enrichment_coverage_audit.csv"),
        "q06": pd.read_csv(SQL_DIR / "q06_top_25_drugs_spend_vs_volume_2023.csv"),
        "q07": pd.read_csv(SQL_DIR / "q07_who_atc_level1_concentration.csv"),
        "q08": pd.read_csv(SQL_DIR / "q08_who_atc_level2_therapeutic_leaders.csv"),
        "q10": pd.read_csv(SQL_DIR / "q10_cipla_indian_pharma_vs_innovators_2020_2024.csv"),
        "q11": pd.read_csv(SQL_DIR / "q11_state_50_plus_dc_per_capita_rankings.csv"),
        "q12": pd.read_csv(SQL_DIR / "q12_state_vs_territory_military_summary.csv"),
        "q13": pd.read_csv(SQL_DIR / "q13_top_25_specialties_spend_and_brand_mix.csv"),
        "q15": pd.read_csv(SQL_DIR / "q15_cross_specialty_shared_drug_cost_comparison.csv"),
        "q16": pd.read_csv(SQL_DIR / "q16_pareto_cumulative_spend_concentration_2023.csv"),
        "q17": pd.read_csv(SQL_DIR / "q17_glp1_and_2020_2024_spend_growth_leaders.csv"),
        "q18": pd.read_csv(SQL_DIR / "q18_unit_price_cagr_outliers_2020_2024.csv"),
        "q19": pd.read_csv(SQL_DIR / "q19_high_cost_low_volume_specialty_quadrant.csv"),
    }
    fact_drugs = pd.read_csv(PBI_DIR / "fact_2023_drug_summary.csv")
    sp_all = pd.read_csv(PBI_DIR / "fact_drug_spending_2020_2024.csv")

    print("Generating 6 publication-grade 300 DPI visualizations...")
    build_chart_01(data["q04"], data["q06"])
    build_chart_02(data["q02"], sp_all)
    build_chart_03(data["q07"])
    build_chart_04(data["q11"])
    build_chart_05(data["q13"])
    build_chart_06(fact_drugs, data["q19"], data["q03"])

    print("Building formatted 7-tab Executive Excel Workbook...")
    build_excel_workbook(data)
    print("\nCompleted Days 7-10 visualizations and Excel workbook build successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
