"""
Look and feel of Retention Radar: one stylesheet, small text labels, aligned HTML tables and an Altair theme.

Design rules (from the team's design direction): editorial and restrained; hierarchy from typography and
layout rather than cards; thin dividers; one accent (#546BFA); every number carries a small source label:
    Reported   = what employees answered (survey count)
    Estimated  = what the model infers from workplace answers only
    Pattern    = an association found by the analysis (not a cause)
"""
import html

import altair as alt
import streamlit as st

ACCENT = "#546BFA"
INK = "#1B2440"
MUTED = "#5B6478"
FAINT = "#8A92A6"
RULE = "#E3E6EC"
WASH = "#F5F6F8"

# One colour per destination, the same everywhere (matches the mid-point deck).
DEST_COLORS = {"outside": "#D9622B", "fedjob": "#1A9E70", "other": "#A3AABB"}

FONT = "Public Sans"
CHART_FONT = "Public Sans, Helvetica Neue, Arial, sans-serif"


# =====================================================================================================
# STYLESHEET
# =====================================================================================================
CSS = f"""
<style>
.block-container {{ padding-top: 4.6rem; padding-bottom: 4rem; max-width: 1240px; }}
h1, h2, h3 {{ color: {INK}; letter-spacing: -0.01em; }}
h1 {{ font-size: 2.15rem !important; font-weight: 600 !important; line-height: 1.15 !important;
      padding-top: 0.2rem !important; }}
h3 {{ font-size: 1.2rem !important; font-weight: 600 !important; }}
[data-testid="stCaptionContainer"] p {{ color: {MUTED}; }}
hr {{ margin: 1.4rem 0 1.2rem 0 !important; border-color: {RULE} !important; }}

.rr-eyebrow {{ font-size: 0.74rem; font-weight: 600; letter-spacing: 0.09em; text-transform: uppercase;
              color: {ACCENT}; margin-bottom: 0.15rem; }}
.rr-lede {{ font-size: 1.02rem; color: {MUTED}; max-width: 62ch; margin: 0.1rem 0 0.4rem 0; line-height: 1.5; }}
.rr-meta {{ font-size: 0.86rem; color: {MUTED}; margin: 0.2rem 0 1rem 0; }}
.rr-meta b {{ color: {INK}; font-weight: 600; }}

.rr-section {{ display: flex; align-items: baseline; gap: 0.6rem; margin: 0.4rem 0 0.15rem 0;
              border-top: 1px solid {RULE}; padding-top: 1.1rem; }}
.rr-section h4 {{ font-family: "{FONT}", sans-serif; font-size: 1.18rem; font-weight: 650; color: {INK};
                 margin: 0; padding: 0; }}
.rr-cap {{ font-size: 1rem; font-weight: 650; color: {INK}; margin: 0.6rem 0 0.15rem 0; }}
.rr-cap span {{ font-weight: 400; color: {MUTED}; font-size: 0.88rem; }}

/* ---- Hover explanations (instant, styled) ------------------------------------------------------------ */
[data-tip] {{ position: relative; cursor: help; }}
[data-tip]:hover::after {{ content: attr(data-tip); position: absolute; left: 0; top: calc(100% + 6px); z-index: 50;
    width: max-content; max-width: 340px; white-space: normal; text-transform: none; letter-spacing: 0;
    font-family: "{FONT}", sans-serif; font-size: 0.82rem; font-weight: 400; line-height: 1.45; color: #FFFFFF;
    background: {INK}; padding: 0.55rem 0.7rem; border-radius: 4px; box-shadow: 0 4px 14px rgba(27,36,64,0.18); }}
.rr-tag {{ cursor: help; }}
.rr-key {{ display: flex; gap: 1.3rem; flex-wrap: wrap; align-items: center; font-size: 0.82rem; color: {MUTED};
          margin: -0.6rem 0 1.2rem 0; }}
.rr-key b {{ color: {INK}; font-weight: 600; }}
.rr-note {{ font-size: 0.84rem; color: {MUTED}; margin: 0.15rem 0 0.7rem 0; max-width: 78ch; line-height: 1.5; }}

.rr-tag {{ display: inline-block; font-size: 0.78rem; font-weight: 500; letter-spacing: 0; text-transform: none;
          color: {FAINT}; white-space: nowrap; }}

.rr-start {{ border-left: 3px solid {ACCENT}; padding: 0.2rem 0 0.2rem 1rem; margin: 0.6rem 0 0.4rem 0; }}
.rr-start .k {{ font-size: 0.72rem; font-weight: 650; letter-spacing: 0.09em; text-transform: uppercase;
               color: {ACCENT}; }}
.rr-start .v {{ font-size: 1.08rem; color: {INK}; line-height: 1.5; max-width: 78ch; }}

table.rr {{ border-collapse: collapse; width: 100%; font-size: 0.9rem; color: {INK};
           font-variant-numeric: tabular-nums; }}
table.rr th {{ font-size: 0.74rem; font-weight: 650; letter-spacing: 0.06em; text-transform: uppercase;
              color: {MUTED}; text-align: right; padding: 0 0.7rem 0.45rem 0.7rem;
              border-bottom: 1px solid {INK}; vertical-align: bottom; }}
table.rr th:first-child, table.rr td:first-child {{ text-align: left; padding-left: 0; }}
table.rr td {{ padding: 0.55rem 0.7rem; border-bottom: 1px solid {RULE}; text-align: right; vertical-align: middle; }}
table.rr td.l {{ text-align: left; }}
table.rr tr.em td {{ font-weight: 650; }}
table.rr .sub {{ color: {FAINT}; font-size: 0.8rem; }}
table.rr .bar {{ display: inline-block; height: 8px; background: {ACCENT}; border-radius: 1px; vertical-align: middle; }}
table.rr .barwrap {{ display: inline-block; width: 120px; background: {WASH}; height: 8px; margin-right: 0.5rem;
                    vertical-align: middle; text-align: left; }}
.up {{ color: #B4441A; }} .down {{ color: #17805B; }} .flat {{ color: {MUTED}; }}

.rr-follow {{ border-top: 1px solid {RULE}; padding: 0.8rem 0; display: grid;
             grid-template-columns: 15rem 1fr; gap: 1.2rem; }}
.rr-follow .t {{ font-weight: 650; color: {INK}; font-size: 0.95rem; }}
.rr-follow .d {{ color: {MUTED}; font-size: 0.85rem; margin-top: 0.2rem; line-height: 1.45; }}
.rr-follow .a {{ color: {INK}; font-size: 0.92rem; line-height: 1.55; }}
.rr-follow .a ul {{ margin: 0; padding-left: 1.1rem; }}

/* ---- Scenario step bar --------------------------------------------------------------------------- */
.rr-steps {{ display: flex; gap: 0; margin: 0.2rem 0 1.4rem 0; border-top: 2px solid {INK};
            border-bottom: 1px solid {RULE}; }}
.rr-steps .s {{ flex: 1; padding: 0.55rem 0.7rem 0.6rem 0; font-size: 0.8rem; color: {FAINT}; line-height: 1.3; }}
.rr-steps .s b {{ display: block; font-size: 0.68rem; letter-spacing: 0.09em; text-transform: uppercase;
                 font-weight: 700; color: {FAINT}; margin-bottom: 0.1rem; }}
.rr-steps .s.on {{ color: {INK}; box-shadow: inset 0 3px 0 {ACCENT}; }}
.rr-steps .s.on b {{ color: {ACCENT}; }}
.rr-steps .s.done {{ color: {MUTED}; }}
.rr-steps .s.done b {{ color: {MUTED}; }}

/* ---- Step heading: the question the analyst is answering ------------------------------------------- */
.rr-step {{ border-top: 2px solid {INK}; margin: 2.2rem 0 0.2rem 0; padding-top: 0.9rem;
           display: flex; align-items: baseline; gap: 0.75rem; flex-wrap: wrap; }}
.rr-step .n {{ font-size: 0.78rem; font-weight: 700; color: #FFFFFF; background: {ACCENT};
              padding: 0.12rem 0.45rem; border-radius: 3px; letter-spacing: 0.04em; position: relative; top: -2px; }}
.rr-step h3 {{ font-size: 1.45rem !important; font-weight: 650 !important; margin: 0 !important;
              padding: 0 !important; color: {INK}; letter-spacing: -0.01em; }}
.rr-lead {{ font-size: 0.98rem; color: {INK}; margin: 0.35rem 0 0.9rem 0; max-width: 80ch; line-height: 1.5; }}
.rr-i {{ display: inline-block; width: 1.05rem; height: 1.05rem; border-radius: 50%; border: 1px solid #B9BFCC;
        color: {MUTED}; font-size: 0.68rem; font-weight: 700; text-align: center; line-height: 0.98rem;
        cursor: help; font-family: Georgia, serif; font-style: italic; position: relative; top: -1px; }}

/* ---- Answer line (Start here, persistence) --------------------------------------------------------- */
.rr-answer {{ background: #F1F3FF; border-left: 4px solid {ACCENT}; padding: 1rem 1.3rem; margin: 0.6rem 0 1rem 0; }}
.rr-answer .k {{ font-size: 0.72rem; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase;
                color: {ACCENT}; margin-bottom: 0.25rem; }}
.rr-answer .v {{ font-size: 1.25rem; color: {INK}; line-height: 1.45; max-width: 70ch; }}
.rr-answer .v b {{ font-weight: 700; }}

/* ---- Key figures in a typographic row (no cards) ---------------------------------------------------- */
.rr-figs {{ display: flex; gap: 0; border-top: 1px solid {RULE}; border-bottom: 1px solid {RULE};
           margin: 0.6rem 0 0.4rem 0; }}
.rr-figs .f {{ flex: 1; padding: 0.8rem 1.2rem 0.9rem 0; border-right: 1px solid {RULE}; margin-right: 1.2rem; }}
.rr-figs .f:last-child {{ border-right: none; margin-right: 0; }}
.rr-figs .l {{ font-size: 0.7rem; font-weight: 650; letter-spacing: 0.07em; text-transform: uppercase; color: {MUTED};
              display: flex; gap: 0.4rem; align-items: center; flex-wrap: wrap; }}
.rr-figs .x {{ font-size: 2.1rem; font-weight: 650; color: {INK}; line-height: 1.15; margin-top: 0.3rem;
              font-variant-numeric: tabular-nums; letter-spacing: -0.02em; }}
.rr-figs .x.hot {{ color: #B4441A; }}
.rr-figs .c {{ font-size: 0.82rem; color: {MUTED}; margin-top: 0.15rem; }}

/* ---- What-if panel ------------------------------------------------------------------------------------ */
.rr-wi-result {{ display: flex; gap: 2.2rem; align-items: flex-end; padding: 0.4rem 0 0.2rem 0; flex-wrap: wrap; }}
.rr-wi-result .g {{ min-width: 12rem; }}
.rr-wi-result .l {{ font-size: 0.72rem; font-weight: 650; letter-spacing: 0.07em; text-transform: uppercase;
                   color: {MUTED}; }}
.rr-wi-result .row {{ display: flex; align-items: baseline; gap: 0.6rem; margin-top: 0.25rem;
                     font-variant-numeric: tabular-nums; }}
.rr-wi-result .a {{ font-size: 1.6rem; color: {FAINT}; font-weight: 500; }}
.rr-wi-result .arr {{ font-size: 1.3rem; color: {FAINT}; }}
.rr-wi-result .b {{ font-size: 2.6rem; color: {INK}; font-weight: 700; letter-spacing: -0.02em; }}
.rr-wi-result .d {{ font-size: 1.05rem; font-weight: 700; }}
div[data-testid="stSlider"] [role="slider"] {{ width: 24px !important; height: 24px !important; }}
div[data-testid="stSlider"] label p {{ font-size: 0.92rem !important; font-weight: 600 !important; color: {INK}; }}
div[data-testid="stSlider"] {{ padding: 0.3rem 0 0.6rem 0; }}
.rr-wi-result {{ flex-direction: column; align-items: flex-start; gap: 1.1rem; }}
.rr-wi-result .ppl {{ font-size: 0.86rem; color: {MUTED}; margin-top: 0.1rem; }}
.rr-q {{ font-weight: 650; color: {INK}; border-bottom: 1px dotted {FAINT}; }}
.rr-waffle {{ display: grid; grid-template-columns: repeat(20, 13px); gap: 3px; margin: 0.35rem 0 0.3rem 0; }}
.rr-waffle i {{ width: 13px; height: 13px; border-radius: 2px; background: #E4E7EE; display: block; }}
.rr-wkey {{ font-size: 0.82rem; color: {MUTED}; }}
.rr-wkey b {{ color: {INK}; font-size: 1.05rem; }}

/* ---- Units page --------------------------------------------------------------------------------------- */
.rr-stack {{ display: flex; align-items: center; gap: 0.6rem; }}
.rr-stack .bar {{ position: relative; flex: 1; height: 14px; background: #EEF0F4; border-radius: 3px; display: flex; }}
.rr-stack .bar span {{ display: block; height: 100%; }}
.rr-stack .bar span:first-child {{ border-radius: 3px 0 0 3px; }}
.rr-stack .bar i {{ position: absolute; top: -4px; width: 2px; height: 22px; background: {INK}; }}
.rr-stack b {{ width: 2.6rem; text-align: right; font-variant-numeric: tabular-nums; font-size: 0.98rem; }}
.rr-legend {{ display: flex; flex-wrap: wrap; gap: 0.9rem; font-size: 0.8rem; color: {MUTED}; margin-top: 0.7rem; }}
.rr-legend i {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 0.3rem;
               vertical-align: -1px; }}
.rr-legend i.tick {{ width: 2px; height: 12px; background: {INK}; border-radius: 0; }}
.rr-unit-h {{ display: flex; align-items: baseline; gap: 0.8rem; flex-wrap: wrap; margin-top: 0.2rem; }}
.rr-unit-h h2 {{ font-size: 1.55rem; margin: 0; padding: 0; color: {INK}; }}
.rr-unit-h .meta {{ font-size: 0.85rem; color: {FAINT}; }}
.rr-pill {{ font-size: 0.72rem; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: #FFFFFF;
           padding: 0.12rem 0.5rem; border-radius: 3px; }}
.rr-pill.high {{ background: #C2373C; }} .rr-pill.moderate {{ background: #C98A16; }} .rr-pill.low {{ background: #2F9E66; }}
.rr-flow-unit {{ display: flex; align-items: baseline; gap: 0.7rem; margin: 1.2rem 0 0 0; }}
.rr-flow-unit b {{ font-size: 0.8rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
                  color: {ACCENT}; }}
.rr-flow-unit .meta {{ font-size: 0.8rem; color: {FAINT}; }}
h3.rr-flow-q {{ font-size: 1.7rem !important; margin: 0.9rem 0 0.3rem 0 !important; padding: 0 !important; }}
.rr-flow-unit + .rr-flow-title {{ margin-top: 0.2rem; }}
.rr-flow-hint {{ font-size: 0.92rem; color: {MUTED}; margin: 0 0 1rem 0; }}
.rr-waffle.big {{ grid-template-columns: repeat(10, 26px); gap: 5px; }}
.rr-waffle.big i {{ width: 26px; height: 26px; border-radius: 4px; }}
.rr-mix .tot {{ font-size: 1.05rem; color: {MUTED}; margin-bottom: 1.4rem; }}
.rr-mix .tot b {{ font-size: 2.6rem; color: {INK}; margin-right: 0.35rem; }}
.rr-mix .tot span {{ display: block; font-size: 0.88rem; color: {FAINT}; margin-top: 0.1rem; }}
.rr-mix .r {{ display: flex; align-items: center; gap: 0.7rem; font-size: 1rem; color: {INK}; margin: 0.55rem 0; }}
.rr-mix .r i {{ width: 16px; height: 16px; border-radius: 3px; }}
.rr-mix .r b {{ font-size: 1.35rem; width: 2rem; text-align: right; font-variant-numeric: tabular-nums; }}
.rr-wi2 {{ display: grid; grid-template-columns: auto 1fr; gap: 3rem; margin-top: 0.8rem; align-items: start; }}
.rr-wi2 .wi-main .rr-wkey b {{ font-size: 1.9rem; }}
.rr-wi2 .wi-main .rr-panel-k {{ font-size: 0.82rem; color: {INK}; }}
.rr-wi2 .wi-minor {{ opacity: 0.92; padding-top: 0.2rem; }}
.rr-waffle.small {{ grid-template-columns: repeat(20, 9px); gap: 2px; }}
.rr-waffle.small i {{ width: 9px; height: 9px; }}
.rr-wi-hover {{ min-height: 2.6rem; font-size: 0.9rem; color: {MUTED}; line-height: 1.35; margin-top: -0.2rem; }}
.rr-wi-hover span {{ display: none; }}
.rr-wi-hover span.d {{ display: inline; color: {FAINT}; font-size: 0.82rem; }}
.rr-wi-hover b {{ color: {INK}; margin-right: 0.3rem; }}
.st-key-wi_pick:has(span[data-baseweb="tag"]:hover) .rr-wi-hover .d {{ display: none; }}
.st-key-wi_pick:has(span[data-baseweb="tag"]:nth-child(1 of span[data-baseweb="tag"]):hover) .rr-wi-hover .q1 {{ display: inline; }}
.st-key-wi_pick:has(span[data-baseweb="tag"]:nth-child(2 of span[data-baseweb="tag"]):hover) .rr-wi-hover .q2 {{ display: inline; }}
.st-key-wi_pick:has(span[data-baseweb="tag"]:nth-child(3 of span[data-baseweb="tag"]):hover) .rr-wi-hover .q3 {{ display: inline; }}
.st-key-wi_pick span[data-baseweb="tag"] {{ cursor: help; }}
.rr-flow-title {{ display: flex; align-items: center; gap: 0.55rem; margin: 0.15rem 0 0.6rem 0; }}
.rr-flow-title h3.rr-flow-q {{ margin: 0 !important; }}
.rr-stack em {{ font-style: normal; width: 5.6rem; }}

/* ---- Priority cards: evidence chain ------------------------------------------------------------------- */
.rr-prio {{ display: flex; align-items: baseline; gap: 0.7rem; margin-top: 1.1rem; }}
.rr-prio .p {{ font-size: 0.72rem; font-weight: 700; letter-spacing: 0.09em; color: #FFFFFF; background: {INK};
              padding: 0.15rem 0.5rem; border-radius: 3px; }}
.rr-prio .t {{ font-size: 1.25rem; font-weight: 650; color: {INK}; }}
.rr-chain {{ display: grid; grid-template-columns: 1fr 1fr 1fr 1.35fr; border-top: 2px solid {INK};
            border-bottom: 1px solid {RULE}; margin: 0.4rem 0 0.4rem 0; }}
.rr-chain .e {{ padding: 0.7rem 1rem 0.8rem 0; border-right: 1px solid {RULE}; margin-right: 1rem; }}
.rr-chain .e:last-child {{ border-right: none; margin-right: 0; }}
.rr-chain .e.look {{ background: #F7F8FB; padding-left: 1rem; }}
.rr-chain .k {{ font-size: 0.7rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
               color: {MUTED}; margin-bottom: 0.35rem; display: flex; gap: 0.4rem; align-items: center; }}
.rr-chain .v {{ font-size: 0.9rem; color: {INK}; line-height: 1.5; }}
.rr-chain .v ul {{ margin: 0; padding-left: 1.05rem; }}
.rr-warn {{ margin: 1.2rem 0 0.4rem 0; padding: 0.7rem 1rem; border-left: 3px solid #C9A227; background: #FBF7EA;
           font-size: 0.9rem; color: {INK}; line-height: 1.5; }}
.rr-panel-k {{ font-size: 0.72rem; font-weight: 700; letter-spacing: 0.09em; text-transform: uppercase;
              color: {MUTED}; margin-bottom: 0.4rem; }}

/* ---- Buttons and toggles a bit larger ------------------------------------------------------------- */
.stButton button[kind="primary"], .stDownloadButton button {{ padding: 0.65rem 1.2rem; font-weight: 650; }}
div[data-testid="stExpander"] details summary p {{ font-weight: 650; color: {INK}; }}

[data-testid="stSidebar"] .rr-side {{ font-size: 0.8rem; color: {MUTED}; line-height: 1.5; }}
[data-testid="stSidebar"] .rr-side b {{ color: {INK}; }}
/* ---- Click-to-open explanations ----------------------------------------------------------------------- */
details.rr-help {{ display: inline-block; position: relative; vertical-align: middle; margin-left: 0.15rem; }}
details.rr-help > summary {{ list-style: none; cursor: pointer; width: 19px; height: 19px; border-radius: 50%;
    border: 1.5px solid #B9BFCC; color: {MUTED}; font: italic 700 12px/16px Georgia, serif; text-align: center;
    user-select: none; }}
details.rr-help > summary::-webkit-details-marker {{ display: none; }}
details.rr-help > summary:hover {{ border-color: {ACCENT}; color: {ACCENT}; }}
details.rr-help[open] > summary {{ background: {ACCENT}; border-color: {ACCENT}; color: #FFFFFF; }}
details.rr-help > div {{ position: absolute; left: -0.4rem; top: 27px; z-index: 60; width: 360px; background: #FFFFFF;
    border: 1px solid {RULE}; border-radius: 8px; box-shadow: 0 10px 28px rgba(27,36,64,0.16); padding: 0.8rem 0.95rem;
    font-family: "{FONT}", sans-serif; font-size: 0.88rem; font-weight: 400; font-style: normal; color: {MUTED};
    line-height: 1.5; letter-spacing: 0; text-transform: none; white-space: normal; }}
details.rr-help > div b {{ color: {INK}; }}
details.rr-help > div p {{ margin: 0 0 0.45rem 0; font-size: 0.88rem; }}
details.rr-help > div p:last-child {{ margin-bottom: 0; }}

/* ---- Risk tiers --------------------------------------------------------------------------------------- */
.rr-tier {{ display: inline-flex; align-items: center; gap: 0.35rem; font-size: 0.82rem; font-weight: 650;
           color: {INK}; white-space: nowrap; }}
.rr-tier i {{ display: inline-block; width: 11px; height: 11px; border-radius: 3px; }}
.rr-tier-key {{ display: inline-flex; gap: 0.9rem; }}
.rr-tier-key .rr-tier {{ font-weight: 500; color: {MUTED}; }}

/* ---- Top 3 questions ---------------------------------------------------------------------------------- */
.rr-rank {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.9rem; margin: 0.5rem 0 1rem 0; }}
.rr-rank .c {{ border-top: 3px solid {INK}; padding: 0.65rem 0.2rem 0.2rem 0; display: flex; gap: 0.75rem; }}
.rr-rank .c.r1 {{ border-top-color: {ACCENT}; }}
.rr-rank .n {{ font-size: 2.3rem; font-weight: 700; line-height: 1; color: {INK}; min-width: 1.6rem; }}
.rr-rank .c.r1 .n {{ color: {ACCENT}; }}
.rr-rank .q {{ font-size: 0.98rem; font-weight: 650; color: {INK}; line-height: 1.3; }}
.rr-rank .q .rr-q {{ margin-right: 0.3rem; }}
.rr-rank .e {{ font-size: 0.84rem; color: {MUTED}; margin-top: 0.3rem; }}
.rr-rank .e b {{ color: #2F9E66; }}

/* ---- Similar units ------------------------------------------------------------------------------------ */
.rr-sim {{ display: flex; align-items: center; gap: 0.9rem; flex-wrap: wrap; min-height: 2.4rem; }}
.rr-sim .org {{ font-size: 0.8rem; color: {FAINT}; }}
.rr-sim .qs {{ display: inline-flex; gap: 0.35rem; }}
.rr-sim .qs span {{ font-size: 0.8rem; font-weight: 650; padding: 0.1rem 0.45rem; border-radius: 4px;
                   background: #EEF1FF; color: {INK}; }}
.rr-sim .qs span.no {{ background: transparent; color: #B9BFCC; text-decoration: line-through; font-weight: 500; }}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


# =====================================================================================================
# TEXT HELPERS
# =====================================================================================================
# Where a number comes from, in plain words. "pattern" (a link in the data) is not labelled.
TAG_WORD = {"reported": "survey answer", "estimated": "predicted", "pattern": ""}
TAG_MEANING = {"reported": "What employees answered when asked if they are considering leaving.",
               "estimated": "Predicted from employees' other survey answers.", "pattern": ""}


def tag(kind):
    """Small plain-word label: 'survey answer' or 'predicted'. Hover shows one short sentence."""
    if not TAG_WORD[kind]:
        return ""
    return f'<span class="rr-tag {kind}" data-tip="{html.escape(TAG_MEANING[kind], quote=True)}">{TAG_WORD[kind]}</span>'


def qcode(item, text):
    """Question code (e.g. Q71); the full question shows on hover."""
    return f'<span class="rr-q" data-tip="{html.escape(str(text), quote=True)}">{html.escape(str(item))}</span>'


def waffle(before, after, color, cls="rr-waffle"):
    """100 squares: filled = people out of 100 after the change; green = fewer than before; red = more."""
    a, b = round(before), round(after)
    cells = []
    for i in range(100):
        if i < min(a, b):
            c = color
        elif i < a:
            c = "#7CC9A0"            # would no longer be considering leaving
        elif i < b:
            c = "#F0A3A3"            # would now be considering leaving
        else:
            c = "#E4E7EE"
        cells.append(f'<i style="background:{c}"></i>')
    return f'<div class="{cls}">{"".join(cells)}</div>'


def key_line():
    """(Removed: the labels are now plain words and need no key.)"""
    return


def esc(s):
    return html.escape(str(s))


def page_header(eyebrow, title, lede=None, meta=None):
    st.markdown(f'<div class="rr-eyebrow">{esc(eyebrow)}</div>', unsafe_allow_html=True)
    st.title(title, anchor=False)
    if lede:
        st.markdown(f'<p class="rr-lede">{lede}</p>', unsafe_allow_html=True)
    if meta:
        st.markdown(f'<div class="rr-meta">{meta}</div>', unsafe_allow_html=True)


def info(text):
    """A small (i) with the explanation in its hover text: explanations stay available but off the main view."""
    plain = html.escape(_strip_tags(text), quote=True)
    return f'<span class="rr-i" data-tip="{plain}">i</span>'


def _strip_tags(s):
    import re
    return re.sub(r"<[^>]+>", "", str(s))


def section(title, kinds=(), note=None, lead=None):
    """Sub-section: thin rule, title, source labels; the explanation sits behind (i)."""
    if isinstance(kinds, str):                   # a note passed in the labels slot
        kinds, note = (), kinds
    tags = " ".join(tag(k) for k in kinds)
    i = info(note) if note else ""
    st.markdown(f'<div class="rr-section"><h4>{esc(title)}</h4>{tags}{i}</div>', unsafe_allow_html=True)
    if lead:
        st.markdown(f'<p class="rr-note">{lead}</p>', unsafe_allow_html=True)


STEPS = [("1", "Find", "Which unit first?"), ("2", "Understand", "Why this unit?"),
         ("3", "History", "Is it new?"), ("4", "Test", "What if we act?"), ("5", "Trust", "Can I rely on it?")]


def step_bar(active):
    """(Removed: pages are reached from the buttons at the top.)"""
    return


def _old_step_bar(active):
    """Diana's five steps; `active` = step numbers shown as current (e.g. {'2','3','4'})."""
    first = min(int(a) for a in active)
    cells = []
    for n, k, q in STEPS:
        cls = "on" if n in active else ("done" if int(n) < first else "")
        cells.append(f'<div class="s {cls}"><b>{n} · {k}</b>{q}</div>')
    st.markdown(f'<div class="rr-steps">{"".join(cells)}</div>', unsafe_allow_html=True)
    key_line()


def step(n, question, kinds=(), note=None, lead=None):
    """Main step heading: thick rule, numbered badge, the analyst's question as the title."""
    if isinstance(kinds, str):
        kinds, note = (), kinds
    tags = " ".join(tag(k) for k in kinds)
    i = info(note) if note else ""
    st.markdown(f'<div class="rr-step"><h3>{esc(question)}</h3>{tags}{i}</div>',
                unsafe_allow_html=True)
    if lead:
        st.markdown(f'<p class="rr-lead">{lead}</p>', unsafe_allow_html=True)


def answer(key, text):
    st.markdown(f'<div class="rr-answer"><div class="k">{esc(key)}</div><div class="v">{text}</div></div>',
                unsafe_allow_html=True)


def figs(items):
    """items: list of (label_html, value_text, caption_html, hot: bool)."""
    cells = "".join(f'<div class="f"><div class="l">{l}</div><div class="x{" hot" if hot else ""}">{v}</div>'
                    f'<div class="c">{c}</div></div>' for l, v, c, hot in items)
    st.markdown(f'<div class="rr-figs">{cells}</div>', unsafe_allow_html=True)


def pct(v, digits=1):
    if v is None or v != v:
        return "–"
    return f"{v:.{digits}f}%"


def pts(v, digits=1):
    if v is None or v != v:
        return "–"
    cls = "up" if v > 0.05 else ("down" if v < -0.05 else "flat")
    return f'<span class="{cls}">{v:+.{digits}f}</span>'


def gap(v, digits=2):
    """Difference in average answer: below the reference (worse) in orange, above in green."""
    if v is None or v != v:
        return "–"
    cls = "up" if v < -0.05 else ("down" if v > 0.05 else "flat")
    return f'<span class="{cls}">{v:+.{digits}f}</span>'


def bar(v, vmax, color=ACCENT):
    if v is None or v != v:
        return ""
    w = max(0.0, min(1.0, v / vmax)) * 120
    return f'<span class="barwrap"><span class="bar" style="width:{w:.0f}px;background:{color}"></span></span>'


def table(headers, rows, emph_rows=()):
    """headers: list of html strings; rows: list of lists of html strings (first cell left-aligned)."""
    th = "".join(f"<th>{h}</th>" for h in headers)
    body = []
    for i, r in enumerate(rows):
        cls = ' class="em"' if i in emph_rows else ""
        tds = "".join(("<td class='l'>" if j == 0 else "<td>") + f"{c}</td>" for j, c in enumerate(r))
        body.append(f"<tr{cls}>{tds}</tr>")
    st.markdown(f'<table class="rr"><thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table>',
                unsafe_allow_html=True)


# =====================================================================================================
# CHART THEME
# =====================================================================================================
def _theme():
    return {"config": {
        "font": CHART_FONT,
        "background": "transparent",
        "view": {"stroke": None},
        "axis": {"labelOverlap": False, "labelColor": MUTED, "titleColor": MUTED, "labelFontSize": 12, "titleFontSize": 11,
                 "titleFontWeight": 600, "gridColor": "#EEF0F3", "domainColor": RULE, "tickColor": RULE},
        "legend": {"labelColor": MUTED, "titleColor": MUTED, "labelFontSize": 12, "titleFontSize": 11,
                   "orient": "top", "symbolType": "square"},
        "header": {"labelColor": INK},
    }}


alt.themes.register("rr", _theme)
alt.themes.enable("rr")


def help_pop(text):
    """A small (i) that opens the explanation on click and closes on a second click."""
    return f'<details class="rr-help"><summary>i</summary><div>{text}</div></details>'
