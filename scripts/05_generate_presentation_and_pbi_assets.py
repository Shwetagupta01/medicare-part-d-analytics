"""Day 10: Generate Executive Consulting PowerPoint Deck & Resume/LinkedIn Kit.

Reads verified metrics directly from data/processed/sql_outputs/*.csv and embeds
the 6 publication-grade 300 DPI PNGs into a 9-slide 16:9 consulting presentation
using python-pptx, plus writes ATS resume bullets and a LinkedIn showcase post.

Outputs:
- reports/Medicare_Part_D_Executive_Consulting_Deck.pptx
- reports/Resume_and_LinkedIn_Kit.md
"""

from pathlib import Path
import sys
import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_OUT_DIR = PROJECT_ROOT / "data" / "processed" / "sql_outputs"
VIZ_DIR = PROJECT_ROOT / "visualizations"
REPORTS_DIR = PROJECT_ROOT / "reports"

PPTX_PATH = REPORTS_DIR / "Medicare_Part_D_Executive_Consulting_Deck.pptx"
KIT_PATH = REPORTS_DIR / "Resume_and_LinkedIn_Kit.md"

# Consulting color palette matching visualizations & Power BI theme
NAVY = RGBColor(15, 41, 66)       # #0F2942
DARK_SLATE = RGBColor(30, 41, 59) # #1E293B
MUTED = RGBColor(100, 116, 139)   # #64748B
ORANGE = RGBColor(217, 95, 2)     # #D95F02
TEAL = RGBColor(13, 148, 136)     # #0D9488
LIGHT_BG = RGBColor(248, 250, 252)# #F8FAFC
CARD_BG = RGBColor(255, 255, 255) # #FFFFFF
BORDER = RGBColor(203, 213, 225)  # #CBD5E1
SOFT_BLUE = RGBColor(239, 246, 255)
SOFT_AMBER = RGBColor(255, 247, 237)
WHITE = RGBColor(255, 255, 255)

FONT_FAMILY = "Segoe UI"


def set_slide_bg(slide, color: RGBColor) -> None:
    """Set solid background color on a slide."""
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, subtitle: str, tag: str) -> None:
    """Add consistent consulting action-title header bar."""
    # Top navy accent stripe
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    # Category pill
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(0.22), Inches(2.55), Inches(0.28))
    pill.fill.solid()
    pill.fill.fore_color.rgb = SOFT_BLUE
    pill.line.color.rgb = BORDER
    tf_p = pill.text_frame
    tf_p.margin_left = Inches(0.08)
    tf_p.margin_right = Inches(0.08)
    tf_p.margin_top = Inches(0.02)
    tf_p.margin_bottom = Inches(0.02)
    p = tf_p.paragraphs[0]
    p.text = tag.upper()
    p.font.name = FONT_FAMILY
    p.font.size = Pt(9)
    p.font.bold = True
    p.font.color.rgb = NAVY

    # Action title
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.53), Inches(12.23), Inches(0.48))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p1 = tf.paragraphs[0]
    p1.text = title
    p1.font.name = FONT_FAMILY
    p1.font.size = Pt(18.5)
    p1.font.bold = True
    p1.font.color.rgb = NAVY

    # Subtitle
    tb2 = slide.shapes.add_textbox(Inches(0.55), Inches(1.01), Inches(12.23), Inches(0.28))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_right = tf2.margin_top = tf2.margin_bottom = 0
    p2 = tf2.paragraphs[0]
    p2.text = subtitle
    p2.font.name = FONT_FAMILY
    p2.font.size = Pt(11)
    p2.font.color.rgb = MUTED

    # Subtle divider line
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.33), Inches(12.23), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()


def add_footer(slide, source_text: str, page_num: int, total_pages: int) -> None:
    """Add bottom source line and slide number."""
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(7.14), Inches(11.3), Inches(0.25))
    tf = tb.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = source_text
    p.font.name = FONT_FAMILY
    p.font.size = Pt(8.5)
    p.font.italic = True
    p.font.color.rgb = MUTED

    tb_n = slide.shapes.add_textbox(Inches(12.0), Inches(7.14), Inches(0.78), Inches(0.25))
    tf_n = tb_n.text_frame
    tf_n.margin_left = tf_n.margin_right = tf_n.margin_top = tf_n.margin_bottom = 0
    pn = tf_n.paragraphs[0]
    pn.text = f"{page_num} / {total_pages}"
    pn.alignment = PP_ALIGN.RIGHT
    pn.font.name = FONT_FAMILY
    pn.font.size = Pt(8.5)
    pn.font.bold = True
    pn.font.color.rgb = NAVY


def add_picture_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float) -> None:
    """Insert an image preserving exact aspect ratio centered inside the bounding box."""
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = w_px / h_px
    box_aspect = max_w / max_h
    if aspect >= box_aspect:
        w = max_w
        h = max_w / aspect
        x = left
        y = top + (max_h - h) / 2.0
    else:
        h = max_h
        w = max_h * aspect
        x = left + (max_w - w) / 2.0
        y = top
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def add_kpi_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    label: str,
    value: str,
    detail: str,
    accent: RGBColor = NAVY,
) -> None:
    """Add a styled KPI card with colored top stripe."""
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = CARD_BG
    card.line.color.rgb = BORDER

    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + 0.08), Inches(top + 0.05), Inches(width - 0.16), Inches(0.05))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = accent
    stripe.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.14), Inches(top + 0.14), Inches(width - 0.28), Inches(height - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p1 = tf.paragraphs[0]
    p1.text = label.upper()
    p1.font.name = FONT_FAMILY
    p1.font.size = Pt(8.5)
    p1.font.bold = True
    p1.font.color.rgb = MUTED

    p2 = tf.add_paragraph()
    p2.text = value
    p2.font.name = FONT_FAMILY
    p2.font.size = Pt(19)
    p2.font.bold = True
    p2.font.color.rgb = accent
    p2.space_before = Pt(3)

    p3 = tf.add_paragraph()
    p3.text = detail
    p3.font.name = FONT_FAMILY
    p3.font.size = Pt(8.8)
    p3.font.color.rgb = DARK_SLATE
    p3.space_before = Pt(3)


def add_callout_strip(slide, left: float, top: float, width: float, height: float, title: str, bullets: list[str], fill_rgb: RGBColor = SOFT_BLUE) -> None:
    """Add a bottom or side consulting takeaway box."""
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = fill_rgb
    box.line.color.rgb = BORDER

    tb = slide.shapes.add_textbox(Inches(left + 0.16), Inches(top + 0.10), Inches(width - 0.32), Inches(height - 0.18))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = FONT_FAMILY
    p0.font.size = Pt(10.5)
    p0.font.bold = True
    p0.font.color.rgb = NAVY

    for b in bullets:
        pb = tf.add_paragraph()
        pb.text = f"• {b}"
        pb.font.name = FONT_FAMILY
        pb.font.size = Pt(9.5)
        pb.font.color.rgb = DARK_SLATE
        pb.space_before = Pt(3)


def build_presentation() -> dict:
    """Load verified SQL CSVs and build the 9-slide consulting presentation."""
    q01 = pd.read_csv(SQL_OUT_DIR / "q01_executive_kpis_2023.csv").iloc[0]
    q02 = pd.read_csv(SQL_OUT_DIR / "q02_spending_trend_2020_2024.csv")
    q03 = pd.read_csv(SQL_OUT_DIR / "q03_cms_suppression_and_reconciliation.csv")
    q04 = pd.read_csv(SQL_OUT_DIR / "q04_brand_vs_generic_proxy_breakdown.csv")
    q07 = pd.read_csv(SQL_OUT_DIR / "q07_who_atc_level1_concentration.csv")
    q09 = pd.read_csv(SQL_OUT_DIR / "q09_generic_competition_vs_single_source_pricing.csv")
    q10 = pd.read_csv(SQL_OUT_DIR / "q10_cipla_indian_pharma_vs_innovators_2020_2024.csv")
    q11 = pd.read_csv(SQL_OUT_DIR / "q11_state_50_plus_dc_per_capita_rankings.csv")
    q13 = pd.read_csv(SQL_OUT_DIR / "q13_top_25_specialties_spend_and_brand_mix.csv")
    q15 = pd.read_csv(SQL_OUT_DIR / "q15_cross_specialty_shared_drug_cost_comparison.csv")
    q16 = pd.read_csv(SQL_OUT_DIR / "q16_pareto_cumulative_spend_concentration_2023.csv")
    q17 = pd.read_csv(SQL_OUT_DIR / "q17_glp1_and_2020_2024_spend_growth_leaders.csv")
    q19 = pd.read_csv(SQL_OUT_DIR / "q19_high_cost_low_volume_specialty_quadrant.csv")

    r20 = q02[q02["year"] == 2020].iloc[0]
    r23 = q02[q02["year"] == 2023].iloc[0]
    r24 = q02[q02["year"] == 2024].iloc[0]
    growth_20_24_pct = (r24["total_spending_usd"] / r20["total_spending_usd"] - 1) * 100
    cagr_20_24_pct = ((r24["total_spending_usd"] / r20["total_spending_usd"]) ** (1 / 4) - 1) * 100

    brand_row = q04[q04["brand_generic_proxy"] == "Brand"].iloc[0]
    gen_rows = q04[q04["brand_generic_proxy"] == "Generic"]
    gen_spend = float(gen_rows["total_drug_cost_usd"].sum())
    gen_claims = float(gen_rows["total_claims"].sum())
    gen_fills = float(gen_rows["total_30day_fills"].sum())
    gen_spend_pct = float(gen_rows["spend_share_pct"].sum())
    gen_claims_pct = float(gen_rows["claims_share_pct"].sum())
    gen_cost_fill = gen_spend / gen_fills
    dev_row = q04[q04["brand_generic_proxy"] == "Medical Device / Supply"].iloc[0]

    atc_a = q07[q07["atc_level_1_code"] == "A"].iloc[0]
    atc_l = q07[q07["atc_level_1_code"] == "L"].iloc[0]
    atc_c = q07[q07["atc_level_1_code"] == "C"].iloc[0]
    l_vs_c = atc_l["avg_cost_per_30day_fill_usd"] / atc_c["avg_cost_per_30day_fill_usd"]

    rec_row = q03[q03["claim_volume_tier"].str.startswith("0.")].iloc[0]
    top250 = q16[q16["milestone_rank"] == 250].iloc[0]
    top10 = q16[q16["milestone_rank"] == 10].iloc[0]
    top100 = q16[q16["milestone_rank"] == 100].iloc[0]

    ultra_q = q19[(q19["row_type"] == "QUADRANT_SUMMARY") & (q19["quadrant"].str.startswith("1."))].iloc[0]
    block_q = q19[(q19["row_type"] == "QUADRANT_SUMMARY") & (q19["quadrant"].str.startswith("2."))].iloc[0]

    ss_24 = q09[(q09["competition_tier"].str.startswith("1.")) & (q09["brand_generic_proxy"] == "Brand")].iloc[0]
    com_24 = q09[(q09["competition_tier"].str.startswith("4.")) & (q09["brand_generic_proxy"] == "Generic")].iloc[0]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]
    total_slides = 9

    # =========================================================================
    # SLIDE 1: COVER SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1, NAVY)

    # Accent vertical bar
    accent_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(1.1), Inches(0.10), Inches(4.9))
    accent_bar.fill.solid()
    accent_bar.fill.fore_color.rgb = ORANGE
    accent_bar.line.fill.background()

    # Tag pill
    tag_b = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.05), Inches(1.1), Inches(4.3), Inches(0.38))
    tag_b.fill.solid()
    tag_b.fill.fore_color.rgb = RGBColor(23, 58, 94)
    tag_b.line.color.rgb = TEAL
    p_tag = tag_b.text_frame.paragraphs[0]
    p_tag.text = "HEALTHCARE & LIFE SCIENCES CONSULTING CAPSTONE"
    p_tag.font.name = FONT_FAMILY
    p_tag.font.size = Pt(10)
    p_tag.font.bold = True
    p_tag.font.color.rgb = RGBColor(153, 246, 228)
    p_tag.alignment = PP_ALIGN.CENTER

    # Main Title
    t_box = s1.shapes.add_textbox(Inches(1.05), Inches(1.75), Inches(11.4), Inches(1.5))
    tf = t_box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "US Medicare Part D Prescribing &\nDrug Spend Economics (2020–2024)"
    p.font.name = FONT_FAMILY
    p.font.size = Pt(36)
    p.font.bold = True
    p.font.color.rgb = WHITE

    sub_box = s1.shapes.add_textbox(Inches(1.05), Inches(3.38), Inches(11.2), Inches(0.9))
    tf_s = sub_box.text_frame
    tf_s.word_wrap = True
    ps = tf_s.paragraphs[0]
    ps.text = (
        "Therapeutic Concentration, Specialty Cost Drivers, Prescriber Spillover & "
        "Indian Generic Supply Dynamics Using Official CMS Public Use Data"
    )
    ps.font.name = FONT_FAMILY
    ps.font.size = Pt(15)
    ps.font.color.rgb = RGBColor(203, 213, 225)

    # 4 metric badges across bottom-middle
    badges = [
        ("2024 Official Spend", f"${r24['total_spending_usd']/1e9:,.2f}B", f"+{growth_20_24_pct:.1f}% since 2020 (is_overall)"),
        ("2023 Prescriber Scope", f"{int(q01['total_provider_drug_rows'])/1e6:,.2f}M Rows", f"{int(q01['distinct_prescribers']):,} unique NPIs"),
        ("WHO ATC Coverage", "99.94%", "107 route-aware clinical overrides"),
        ("SQL & Audit Status", "20 / 20 PASS", "DuckDB + SQLite ($0.00 drift)"),
    ]
    for i, (lbl, val, sub) in enumerate(badges):
        bx = 1.05 + i * 2.95
        card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(bx), Inches(4.65), Inches(2.75), Inches(1.28))
        card.fill.solid()
        card.fill.fore_color.rgb = RGBColor(23, 58, 94)
        card.line.color.rgb = RGBColor(51, 90, 128)
        tb_c = s1.shapes.add_textbox(Inches(bx + 0.16), Inches(4.78), Inches(2.43), Inches(1.05))
        tfc = tb_c.text_frame
        tfc.word_wrap = True
        pc1 = tfc.paragraphs[0]
        pc1.text = lbl.upper()
        pc1.font.name = FONT_FAMILY
        pc1.font.size = Pt(8.5)
        pc1.font.bold = True
        pc1.font.color.rgb = RGBColor(148, 163, 184)
        pc2 = tfc.add_paragraph()
        pc2.text = val
        pc2.font.name = FONT_FAMILY
        pc2.font.size = Pt(20)
        pc2.font.bold = True
        pc2.font.color.rgb = WHITE
        pc2.space_before = Pt(3)
        pc3 = tfc.add_paragraph()
        pc3.text = sub
        pc3.font.name = FONT_FAMILY
        pc3.font.size = Pt(8.8)
        pc3.font.color.rgb = RGBColor(203, 213, 225)
        pc3.space_before = Pt(2)

    auth_b = s1.shapes.add_textbox(Inches(1.05), Inches(6.42), Inches(11.4), Inches(0.6))
    tfa = auth_b.text_frame
    pa = tfa.paragraphs[0]
    pa.text = "Prepared by: Shweta Gupta  |  Bachelor of Pharmacy (B.Pharm) Candidate  |  Healthcare Data Analyst"
    pa.font.name = FONT_FAMILY
    pa.font.size = Pt(12)
    pa.font.bold = True
    pa.font.color.rgb = WHITE
    pa2 = tfa.add_paragraph()
    pa2.text = "Sources: CMS Medicare Part D Prescribers by Provider & Drug (2023) & Drug Spending (2020–2024) | Pre-rebate gross point-of-sale figures"
    pa2.font.name = FONT_FAMILY
    pa2.font.size = Pt(9.5)
    pa2.font.color.rgb = RGBColor(148, 163, 184)

    # =========================================================================
    # SLIDE 2: EXECUTIVE SUMMARY & 5-YEAR MACRO TRAJECTORY
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s2, LIGHT_BG)
    add_header(
        s2,
        f"Part D Gross Spend Expanded +48.7% (+$94.6B) Over 2020–2024, Moderating to +4.7% YoY in 2024",
        "Official CMS macro drug spending (is_overall = TRUE) shows GLP-1/SGLT2 adoption driving growth alongside 2024 class rotation",
        "Executive Summary & Macro Trend",
    )

    # Left column: 4 stacked KPI cards
    kpis_s2 = [
        ("2024 Official Gross Spend", f"${r24['total_spending_usd']/1e9:,.2f}B", f"{r24['total_claims']/1e9:.2f}B claims | {cagr_20_24_pct:.2f}% 4-yr CAGR", NAVY),
        ("2023 Provider Coverage", f"${q01['total_drug_cost_usd']/1e9:,.2f}B", f"{rec_row['spend_coverage_pct']:.2f}% spend & {rec_row['claims_coverage_pct']:.2f}% claims (<11 rule)", TEAL),
        ("Brand vs. Generic Split", f"{brand_row['spend_share_pct']:.1f}% vs {gen_claims_pct:.1f}%", f"Brand ${brand_row['avg_cost_per_30day_fill_usd']:,.0f}/fill vs Generic ${gen_cost_fill:,.2f}/fill", ORANGE),
        ("Pareto Skew (3,144 Drugs)", f"Top 250 = {top250['cumulative_spend_pct']:.1f}%", f"Top 10 drive {top10['cumulative_spend_pct']:.1f}% | Top 100 = {top100['cumulative_spend_pct']:.1f}%", DARK_SLATE),
    ]
    for idx, (lbl, val, det, acc) in enumerate(kpis_s2):
        add_kpi_card(s2, 0.55, 1.50 + idx * 1.15, 3.65, 1.04, lbl, val, det, acc)

    # Right column: Chart 02
    add_picture_fit(s2, VIZ_DIR / "02_five_year_spend_and_glp1_surge_2020_2024.png", 4.35, 1.48, 8.43, 4.72)

    add_callout_strip(
        s2,
        0.55,
        6.25,
        12.23,
        0.80,
        "KEY CONSULTING TAKEAWAYS",
        [
            "Ozempic (+72.8% CAGR: $1.46B → $12.97B), Eliquis (+$10.84B → $20.77B), Jardiance (+$9.06B), and Mounjaro ($0 → $6.34B) powered 5-year growth.",
            "Within-class GLP-1 rotation emerged in 2024: Mounjaro surged +168.4% YoY while incumbent Trulicity contracted -25.9% YoY ($7.36B peak → $5.45B).",
        ],
    )
    add_footer(s2, "Source: Official CMS Medicare Part D Spending by Drug (2020–2024, is_overall=TRUE) & 2023 Prescribers. Pre-rebate gross cost.", 2, total_slides)

    # =========================================================================
    # SLIDE 3: PRODUCT ECONOMICS: BRAND VS GENERIC ASYMMETRY
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s3, LIGHT_BG)
    add_header(
        s3,
        "Branded Drugs Capture 84.3% of Spend on 11.0% of Claims While Generics Deliver 88.7% of Volume",
        "3-way salt/formulation-normalized classifier isolates 185 medical devices ($486M) and compares 30-day fill-standardized unit economics",
        "Product Economics (2023)",
    )
    add_picture_fit(s3, VIZ_DIR / "01_spend_vs_volume_brand_generic_2023.png", 0.55, 1.44, 12.23, 4.78)
    add_callout_strip(
        s3,
        0.55,
        6.27,
        12.23,
        0.78,
        "COMMERCIAL & PAYER IMPLICATIONS",
        [
            f"56x Fill-Cost Divide: Branded fills average ${brand_row['avg_cost_per_30day_fill_usd']:,.2f}/30d fill vs. ${gen_cost_fill:,.2f}/30d fill weighted avg for Generics; Devices (${dev_row['avg_cost_per_30day_fill_usd']:,.2f}/fill) are isolated.",
            "Every Top 10 Spend Leader is branded (led by Eliquis $17.39B, Ozempic $8.54B, Jardiance $8.03B); every Top 10 Volume Workhorse is generic (Atorvastatin 67.6M claims at $5.95/fill).",
        ],
    )
    add_footer(s3, "Source: 2023 CMS Medicare Part D Prescribers (26.79M rows; $212.69B gross spend). 30-day fills standardize 30-day vs 90-day supply duration.", 3, total_slides)

    # =========================================================================
    # SLIDE 4: WHO ATC THERAPEUTIC ARCHITECTURE
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s4, LIGHT_BG)
    add_header(
        s4,
        f"Oncology & Immunology (L) Costs {l_vs_c:.1f}x More per 30-Day Fill Than Cardiovascular (C)",
        "Route-aware WHO ATC enrichment (81 generic + 26 brand-route clinical overrides) maps 99.94% of non-device drug spend",
        "Therapeutic Architecture (WHO ATC)",
    )
    add_picture_fit(s4, VIZ_DIR / "03_who_atc_therapeutic_architecture_2023.png", 0.55, 1.44, 12.23, 4.78)
    add_callout_strip(
        s4,
        0.55,
        6.27,
        12.23,
        0.78,
        "CLINICAL PHARMACY & MARKET ACCESS EDGE",
        [
            f"Three ATC classes capture 60.0% of spend: Metabolism/GI A (${atc_a['total_drug_cost_usd']/1e9:.2f}B, {atc_a['spend_share_pct']:.1f}%), Onc/Immuno L (${atc_l['total_drug_cost_usd']/1e9:.2f}B on just {atc_l['claims_share_pct']:.2f}% claims), & Blood B ($26.41B).",
            "Route-aware disambiguation prevented major errors - e.g., separating oral oncology Jakafi (L01EJ) from topical Opzelura (D11AH) and ophthalmic Restasis (S01XA) from systemic Cyclosporine.",
        ],
        fill_rgb=SOFT_AMBER,
    )
    add_footer(s4, "Source: 2023 CMS Part D Prescribers enriched with RxNav WHO ATC + 107 clinical overrides. Medical devices ($0.49B) & unmapped ($0.12B) excluded from bars.", 4, total_slides)

    # =========================================================================
    # SLIDE 5: PARETO CONCENTRATION & SPECIALTY QUADRANTS
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s5, LIGHT_BG)
    add_header(
        s5,
        "Top 250 Drugs (8.0%) Drive 85.5% of Spend; Ultra-Specialty Drives 24.9% on Just 0.6% of Claims",
        "Pareto concentration across all 3,144 drug pairs, 2x2 spend quadrant segmentation ($10M+ cohort), and CMS <11-claim censoring impact",
        "Portfolio Concentration & Censoring",
    )
    add_picture_fit(s5, VIZ_DIR / "06_pareto_and_specialty_quadrant_2023.png", 0.55, 1.44, 12.23, 4.78)
    add_callout_strip(
        s5,
        0.55,
        6.27,
        12.23,
        0.78,
        "FORMULARY & DATA INTEGRITY INSIGHT",
        [
            f"Across 944 major drugs (>=$10M), {int(block_q['drug_count'])} Blockbusters generate {block_q['pct_of_spend_or_major'] if 'pct_of_spend_or_major' in block_q else block_q['pct_of_major_spend']:.1f}% of cohort spend, while {int(ultra_q['drug_count'])} Ultra-Specialty orphan/biologic drugs average ${ultra_q['avg_or_median_cost_per_30d_fill_usd']:,.0f}/fill median.",
            "Privacy Censoring Skew: Provider data captures 86.20% of official 2023 claims but only 77.11% of spend ($212.69B vs $275.81B) because rare drugs have <11 claims per physician.",
        ],
    )
    add_footer(s5, "Source: 2023 CMS Part D Prescribers & Official Drug Summary reconciliation. Quadrant thresholds across 944 drugs >=$10M: median 133,436 fills & $529.37/fill.", 5, total_slides)

    # =========================================================================
    # SLIDE 6: SPECIALTY ECONOMICS & CROSS-SPECIALTY SPILLOVER
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s6, LIGHT_BG)
    add_header(
        s6,
        "Primary Care & APPs Drive 45%+ of Spend & 57–72% of Key Blockbuster Sales While Hem-Onc Costs 35x More/Fill",
        "Specialty prescribing profile across 174 CMS specialty groups ($212.69B total; Top 15 specialties = 89.5% of spend)",
        "Prescribing Specialty Economics",
    )
    add_picture_fit(s6, VIZ_DIR / "05_specialty_prescribing_economics_2023.png", 0.55, 1.44, 12.23, 4.78)
    add_callout_strip(
        s6,
        0.55,
        6.27,
        12.23,
        0.78,
        "ZS / IQVIA FIELD-FORCE TARGETING IMPLICATION",
        [
            "Nurse Practitioners rank #2 overall ($32.98B across 211,300 NPIs) ahead of Family Practice ($29.50B), underscoring the rise of Advanced Practice Providers (APPs).",
            "Cross-Specialty Blockbuster Leakage (q15): 57.4% of Eliquis spend ($9.99B) and 72.3% of Ozempic spend ($6.17B) come from IM, FP, NP, & PA rather than Cardiology (31.4%) or Endocrinology (16.0%).",
        ],
    )
    add_footer(s6, "Source: 2023 CMS Medicare Part D Prescribers (1,104,162 NPIs). Top 3 Primary Care = Internal Medicine, Nurse Practitioner, Family Practice.", 6, total_slides)

    # =========================================================================
    # SLIDE 7: GEOGRAPHIC VARIATION (50 STATES + DC)
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s7, LIGHT_BG)
    add_header(
        s7,
        "NY, KY & CT Lead Per-Capita Spend ($844–$898/Resident) While Top 10 Populous States Drive 55.4% of Dollars",
        "Filtered strictly to 50 US States + DC ($210.17B, 98.81% of provider spend), isolating $2.52B in Territories, Military (AA/AE/AP), and Foreign rows",
        "Geographic Market Analysis",
    )
    add_picture_fit(s7, VIZ_DIR / "04_state_per_capita_vs_total_spend_2023.png", 0.55, 1.44, 12.23, 4.78)
    add_callout_strip(
        s7,
        0.55,
        6.27,
        12.23,
        0.78,
        "REGIONAL ACCESS & DENOMINATOR CAVEAT",
        [
            "Volume vs. Intensity Flip: California ranks #1 in total spend ($20.90B, 9.95%) yet #34 per capita ($536.48); Texas ranks #4 total ($14.87B) yet #39 per capita ($487.63).",
            "Denominator Caveat: Per-capita spend divides by 2023 US Census total resident population (not state Part D enrollees, absent from file), explaining elevated per-resident intensity in older Northeast/Appalachian states.",
        ],
        fill_rgb=SOFT_AMBER,
    )
    add_footer(s7, "Source: 2023 CMS Medicare Part D Prescribers joined to 2023 US Census State Population. Puerto Rico ($2.47B, $770.77/cap) tracked separately under Territories.", 7, total_slides)

    # =========================================================================
    # SLIDE 8: GLOBAL INNOVATORS VS INDIAN GENERIC MANUFACTURERS (2020-2024)
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s8, LIGHT_BG)
    add_header(
        s8,
        "12 Indian Generic Labelers Supply 34.4% of All US Part D Claims (588M) on Just 4.2% of Gross Dollars",
        "Manufacturer NDC labeler benchmark (is_overall = FALSE, 2020–2024) + generic competition tier pricing compression (q09 & q10)",
        "Company & Generic Supply Dynamics",
    )

    # Cohort summary cards across top
    ind = q10[q10["cohort_type"] == "Indian Generic"]
    inn = q10[q10["cohort_type"] == "Global Innovator"]
    ind_spend24 = ind["spend_2024_usd"].sum()
    ind_clm24 = ind["claims_2024"].sum()
    inn_spend24 = inn["spend_2024_usd"].sum()
    inn_clm24 = inn["claims_2024"].sum()

    add_kpi_card(
        s8, 0.55, 1.48, 3.9, 1.05,
        "12 Indian Generic Labeler Groups (2024)",
        f"{ind_clm24/1e6:,.1f}M Claims ({ind_clm24/r24['total_claims']*100:.1f}%)",
        f"${ind_spend24/1e9:.2f}B gross spend ({ind_spend24/r24['total_spending_usd']*100:.2f}%) | ${ind_spend24/ind_clm24:.2f} / claim",
        TEAL,
    )
    add_kpi_card(
        s8, 4.65, 1.48, 3.9, 1.05,
        "10 Global Biopharma Innovators (2024)",
        f"${inn_spend24/1e9:,.2f}B Spend ({inn_spend24/r24['total_spending_usd']*100:.1f}%)",
        f"{inn_clm24/1e6:,.1f}M claims ({inn_clm24/r24['total_claims']*100:.2f}%) | ${inn_spend24/inn_clm24:,.2f} / claim (58x)",
        NAVY,
    )
    add_kpi_card(
        s8, 8.75, 1.48, 4.03, 1.05,
        "50x Unit-Price Compression (q09, 2024)",
        f"${ss_24['weighted_avg_cost_per_claim_usd']:,.2f} vs ${com_24['weighted_avg_cost_per_claim_usd']:,.2f}",
        f"1 Mftr (${ss_24['median_cost_per_dosage_unit_usd']:.2f}/unit) vs 10+ Mftrs (${com_24['median_cost_per_dosage_unit_usd']:.2f}/unit, 77.2% claims)",
        ORANGE,
    )

    # Native formatted table: Top 6 Innovators + Top 8 Indian Generics
    top_inn = inn.sort_values("spend_2024_usd", ascending=False).head(5)
    top_ind = ind.sort_values("claims_2024", ascending=False).head(7)
    tbl_df = pd.concat([top_inn, top_ind], ignore_index=True)

    rows_n = len(tbl_df) + 1
    cols_n = 7
    table_shape = s8.shapes.add_table(rows_n, cols_n, Inches(0.55), Inches(2.68), Inches(12.23), Inches(3.52))
    table = table_shape.table
    col_widths = [1.55, 2.78, 1.10, 1.70, 1.65, 1.75, 1.70]
    for c_i, cw in enumerate(col_widths):
        table.columns[c_i].width = Inches(cw)

    headers = ["Cohort", "Company Benchmark Group", "2024 Drugs", "2024 Gross Spend", "2024 Claims", "Avg Cost / Claim", "2020–24 Spend %"]
    for c_i, h_txt in enumerate(headers):
        cell = table.cell(0, c_i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h_txt
        p.font.name = FONT_FAMILY
        p.font.size = Pt(9.2)
        p.font.bold = True
        p.font.color.rgb = WHITE
        p.alignment = PP_ALIGN.LEFT if c_i < 2 else PP_ALIGN.RIGHT

    for r_i, (_, row) in enumerate(tbl_df.iterrows(), start=1):
        is_ind = row["cohort_type"] == "Indian Generic"
        bg_row = RGBColor(240, 253, 250) if is_ind else (WHITE if r_i % 2 == 1 else SOFT_BLUE)
        vals = [
            row["cohort_type"],
            row["company_benchmark_group"].replace("Global Innovator - ", "").replace("Indian Generic - ", ""),
            f"{int(row['active_drugs_2024']):,}",
            f"${row['spend_2024_usd']/1e9:,.2f}B" if row["spend_2024_usd"] >= 1e9 else f"${row['spend_2024_usd']/1e6:,.1f}M",
            f"{row['claims_2024']/1e6:,.1f}M",
            f"${row['avg_cost_per_claim_2024_usd']:,.2f}",
            f"{row['spend_growth_2020_2024_pct']:+.1f}%",
        ]
        for c_i, v_txt in enumerate(vals):
            cell = table.cell(r_i, c_i)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_row
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = v_txt
            p.font.name = FONT_FAMILY
            p.font.size = Pt(8.8)
            p.font.bold = (c_i == 1)
            p.font.color.rgb = DARK_SLATE
            p.alignment = PP_ALIGN.LEFT if c_i < 2 else PP_ALIGN.RIGHT

    add_callout_strip(
        s8,
        0.55,
        6.30,
        12.23,
        0.74,
        "STRATEGIC INTERPRETATION & LABELER CAVEAT",
        [
            "Indian generics (Aurobindo 150.9M claims, Lupin 79.4M, Zydus 67.2M, Dr. Reddy's 45.6M, Cipla 31.2M) face commodity oral-solid price compression ($9–$37/claim), rewarding pivots to complex generics/biosimilars (Biocon +64.6%, Camber +73.6%).",
            "Caveat: CMS Mftr_Name records the NDC package labeler (matched to explicit subsidiary strings), not ultimate corporate M&A parent; figures are gross pre-rebate.",
        ],
    )
    add_footer(s8, "Source: Official CMS Medicare Part D Spending by Drug (2020–2024, is_overall=FALSE). Representative subset of 22 benchmarked groups in q10.", 8, total_slides)

    # =========================================================================
    # SLIDE 9: RECOMMENDATIONS & DATA INTEGRITY GUARDRAILS
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s9, LIGHT_BG)
    add_header(
        s9,
        "5 Actionable Commercial & Payer Recommendations Anchored by Strict CMS Methodology Guardrails",
        "Translating 26.8M-row analytics into formulary management, HCP field targeting, generic R&D strategy, and Project 3 execution",
        "Recommendations & Governance",
    )

    # Left panel: 5 Recommendations
    rec_card = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(1.48), Inches(7.25), Inches(5.52))
    rec_card.fill.solid()
    rec_card.fill.fore_color.rgb = CARD_BG
    rec_card.line.color.rgb = BORDER

    tb_r = s9.shapes.add_textbox(Inches(0.75), Inches(1.62), Inches(6.85), Inches(5.25))
    tfr = tb_r.text_frame
    tfr.word_wrap = True
    tfr.margin_left = tfr.margin_right = tfr.margin_top = tfr.margin_bottom = 0
    pr0 = tfr.paragraphs[0]
    pr0.text = "STRATEGIC RECOMMENDATIONS"
    pr0.font.name = FONT_FAMILY
    pr0.font.size = Pt(12)
    pr0.font.bold = True
    pr0.font.color.rgb = NAVY

    recs = [
        ("1. Payer / PBM Formulary Focus:", "Prioritize utilization management & contracting on the Top 100–250 drugs (69.6%–85.5% of spend) and actively manage GLP-1 class rotation (Mounjaro +168% vs Trulicity -25.9%)."),
        ("2. Primary Care & APP Omnichannel Targeting:", "Reallocate cardiometabolic field force toward Nurse Practitioners (211K NPIs, $33.0B), IM, & FP, which drive 57.4% of Eliquis and 72.3% of Ozempic spend."),
        ("3. Generic Portfolio Pivot (Indian Pharma):", "Shift R&D from 10+-manufacturer oral solids ($0.52/unit) toward limited-competition (2–3 mftr) inhalers, injectables, and biosimilars ($125–$946/claim)."),
        ("4. Ultra-Specialty Patient Access Hubs:", "Deploy copay/IRA out-of-pocket navigation for Class L04/L01 & orphan therapies ($8,031 median fill) prioritizing NY, KY, CT, WV, AL, and PA."),
        ("5. Next-Step Project 3 (HCP Segmentation):", "Operationalize fact_2023_top_prescribers.csv (18,459 Top-10K NPIs) inside our DuckDB warehouse to build a ZS/IQVIA-style decile targeting matrix."),
    ]
    for title_r, body_r in recs:
        p = tfr.add_paragraph()
        p.space_before = Pt(9)
        r1 = p.add_run()
        r1.text = title_r + " "
        r1.font.name = FONT_FAMILY
        r1.font.size = Pt(10)
        r1.font.bold = True
        r1.font.color.rgb = ORANGE
        r2 = p.add_run()
        r2.text = body_r
        r2.font.name = FONT_FAMILY
        r2.font.size = Pt(9.8)
        r2.font.color.rgb = DARK_SLATE

    # Right panel: 6 Methodology Guardrails
    gov_card = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.00), Inches(1.48), Inches(4.78), Inches(5.52))
    gov_card.fill.solid()
    gov_card.fill.fore_color.rgb = SOFT_BLUE
    gov_card.line.color.rgb = BORDER

    tb_g = s9.shapes.add_textbox(Inches(8.18), Inches(1.62), Inches(4.42), Inches(5.25))
    tfg = tb_g.text_frame
    tfg.word_wrap = True
    tfg.margin_left = tfg.margin_right = tfg.margin_top = tfg.margin_bottom = 0
    pg0 = tfg.paragraphs[0]
    pg0.text = "CMS METHODOLOGY GUARDRAILS"
    pg0.font.name = FONT_FAMILY
    pg0.font.size = Pt(12)
    pg0.font.bold = True
    pg0.font.color.rgb = NAVY

    guards = [
        ("Gross Pre-Rebate Spend:", "Excludes confidential manufacturer rebates & DIR fees; never cite as net plan cost."),
        ("is_overall = TRUE Lock:", "Enforced in SQL & DAX to prevent 2x double-counting of drug + labeler rows."),
        ("<11 Beneficiary Privacy:", "14.76M NULL rows (55.08%) preserved strictly as NULL; never summed as unique patients."),
        ("<11 Claim Omission:", "22.89% of 2023 spend ($63.12B) absent from provider rows due to rare-drug censoring."),
        ("Outlier & EUA Isolation:", "395 CMS outlier flags, 191 multi-route (*) drugs, & Lagevrio (Eua) isolated from clean inflation."),
        ("Census Pop Denominator:", "State per-capita spend divides by total residents (Part D enrollee counts absent)."),
    ]
    for title_g, body_g in guards:
        p = tfg.add_paragraph()
        p.space_before = Pt(8)
        r1 = p.add_run()
        r1.text = "• " + title_g + " "
        r1.font.name = FONT_FAMILY
        r1.font.size = Pt(9.5)
        r1.font.bold = True
        r1.font.color.rgb = NAVY
        r2 = p.add_run()
        r2.text = body_g
        r2.font.name = FONT_FAMILY
        r2.font.size = Pt(9.3)
        r2.font.color.rgb = DARK_SLATE

    add_footer(s9, "Project 1 Complete: DuckDB + SQLite + 20 SQL Queries + 6 Charts + 7-Tab Excel + Power BI Star Schema Guide + Consulting Deck.", 9, total_slides)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    prs.save(str(PPTX_PATH))
    return {
        "slides": len(prs.slides),
        "bytes": PPTX_PATH.stat().st_size,
        "r24_spend": r24["total_spending_usd"],
        "q01_spend": q01["total_drug_cost_usd"],
    }


def write_resume_linkedin_kit() -> None:
    """Write ATS resume bullets and a LinkedIn showcase post grounded strictly in verified outputs."""
    content = """# Resume Bullets & LinkedIn Project Showcase Kit
## Project 1: US Medicare Part D Prescribing & Drug Spend Analytics (2020–2024)

All numbers below come strictly from verified SQL and warehouse outputs (`$0.00` numerical drift). Frame this project honestly on your resume as an **Independent Healthcare Analytics Capstone Project (Official CMS Public Use Data)** - never as paid client work.

---

## 1. ATS-Optimized Resume Bullets (Copy-Paste Options)

### Option A: Consulting & Commercial Analytics Focus (ZS Associates, IQVIA, Axtria, EVERSANA, Trinity, SMSRC)
**US Medicare Part D Prescribing & Drug Spend Analytics | Python, DuckDB, SQL, Power BI, MS Excel** *(Independent Capstone)*
* Engineered an out-of-core **DuckDB & SQLite** pipeline over **26.79M CMS prescriber-drug records (1.10M NPIs; $212.69B)** and **5-year drug spending ($288.67B in 2024)**, cutting memory footprint under 3 GB while maintaining `$0.00` monetary reconciliation.
* Applied B.Pharm clinical domain knowledge to build a **3-way Brand/Generic/Device classifier** and **107 route-aware WHO ATC overrides** (e.g., *Jakafi* `L01EJ` vs. *Opzelura* `D11AH`), reaching **99.94% drug-spend coverage** and surfacing a **160.6x fill-cost gap** between Oncology (`$2,393/fill`) and Cardiovascular (`$14.90/fill`).
* Executed **20 analytical SQL queries** (CTEs, window functions, Pareto curves) revealing **85.46% spend concentration in Top 250 drugs**, **57%–72% primary-care/APP spillover** for *Eliquis* & *Ozempic*, and **34.4% US prescription volume share across 12 Indian generic labelers**.

### Option B: Compact 2-Bullet Version (For Strict 1-Page Freshers Resume)
**US Medicare Part D Drug Spend & Prescribing Analytics | Python, SQL (DuckDB/SQLite), Excel, Power BI**
* Built a reproducible SQL/Python analytics pipeline across **26.79M CMS Part D records (`1.10M` prescribers)** and **2020–2024 spending (`$288.67B`)**, enforcing `<11`-claim privacy suppression checks, `is_overall = TRUE` deduplication, and **99.94% route-aware WHO ATC mapping**.
* Delivered an executive consulting brief, **7-tab Excel model (`1,307` formulas)**, and Power BI star schema highlighting **56x Brand-vs-Generic fill-cost asymmetry**, GLP-1 growth rotation (*Ozempic* `$1.46B → $12.97B`), and **57%–72% primary-care prescribing spillover** for top cardiometabolic brands.

---

## 2. LinkedIn Project Showcase Post (Ready to Publish Once GitHub Link Is Live)

> **Can a 26.8-million-row public healthcare dataset explain why US drug spending hit $288.7B - and where Indian pharma & life-sciences commercial teams fit in?**
>
> I just wrapped up my end-to-end healthcare analytics capstone analyzing **CMS Medicare Part D Prescribers (2023: 26,794,878 rows across 1.10M+ NPIs)** alongside **5-year longitudinal Drug Spending (2020–2024)** using **Python, DuckDB, SQLite, SQL, Excel, and Power BI**.
>
> Here are 5 consulting insights that stood out from the numbers:
>
> 1️⃣ **Extreme Brand vs. Generic Asymmetry (56x gap):** Branded therapies represent just **10.96% of claims** yet consume **84.25% of gross spend ($179.20B)** at **$793.62 per 30-day fill**, while generics handle **88.69% of prescriptions** for **15.52% of spend** (after isolating 185 medical devices/supplies).
>
> 2️⃣ **Oncology/Immunology (`L`) vs. Cardiovascular (`C`) = 160.6x Fill-Cost Divide:** Once route-aware WHO ATC clinical overrides are applied (e.g., separating oral *Jakafi* `L01EJ` from topical *Opzelura* `D11AH`, and ophthalmic *Restasis* `S01XA` from systemic *Cyclosporine*), Class `L` averages **$2,392.73/30d fill** (21.2% of spend on 0.84% of claims) vs. **$14.90/30d fill** for Cardiovascular (31.4% of all claims).
>
> 3️⃣ **GLP-1 & Cardiometabolic Surge + Class Rotation:** From 2020–2024, gross Part D spend rose **+48.7% ($194.1B → $288.7B)** led by *Ozempic* (`$1.46B → $12.97B`), *Eliquis* (`$9.94B → $20.77B`), *Jardiance* (`$2.38B → $11.44B`), and *Mounjaro* (`$0 → $6.34B`) - while *Trulicity* peaked in 2023 (`$7.36B`) before pulling back `-25.9%` in 2024.
>
> 4️⃣ **Primary Care & APPs Drive Blockbuster Reach:** **57.4% of *Eliquis* spend** and **72.3% of *Ozempic* spend** come from Internal Medicine, Family Practice, Nurse Practitioners (`211K NPIs`, #2 overall at `$32.98B`), and PAs - showing why specialist-only targeting misses most commercial demand.
>
> 5️⃣ **Indian Generic Suppliers Power 1 in 3 US Part D Prescriptions:** Across 2024 CMS labeler records, **12 Indian generic groups** (*Aurobindo, Dr. Reddy's, Zydus, Lupin, Camber, Glenmark, Cipla, Sun Pharma*, etc.) fulfilled **34.36% of all US Medicare claims (588.2M)** for just **4.22% of gross dollars ($12.18B at $20.70/claim)**, underscoring commodity oral-solid compression vs. complex-generic opportunities.
>
> 🛠️ **Engineering & Data Integrity Highlights:** Out-of-core DuckDB queries under 3 GB RAM, `DECIMAL(18,2)` zero-drift reconciliation against SQLite, strict preservation of `14.76M` CMS `<11`-beneficiary NULLs, `is_overall = TRUE` double-count guards, and `1,307` live Excel formulas.
>
> 🔗 Full code, 20 SQL queries, consulting brief & visual gallery on GitHub: `<paste-your-github-repo-url>`
>
> Always happy to connect with folks in **Life Sciences Consulting, Commercial Analytics, Market Access, and Pharma Strategy**!
>
> `#HealthcareAnalytics #PharmaConsulting #MedicarePartD #SQL #Python #PowerBI #MarketAccess #BPharm #LifeSciencesConsulting #IQVIA #ZSAssociates`
"""
    KIT_PATH.write_text(content, encoding="utf-8")


def main() -> int:
    stats = build_presentation()
    write_resume_linkedin_kit()
    print(
        f"Generated {PPTX_PATH.name}: {stats['slides']} slides, "
        f"{stats['bytes']:,} bytes (2024 Spend=${stats['r24_spend']:,.2f}, 2023 Prescribers=${stats['q01_spend']:,.2f})"
    )
    print(f"Generated {KIT_PATH.name}: {KIT_PATH.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
