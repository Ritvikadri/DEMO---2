"""CineCluster: Streamlit front end for the Netflix movies and TV shows clustering project."""

import html
import io
import os
import re

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.figure_factory import create_dendrogram
from scipy.cluster.hierarchy import linkage
from scipy.stats import chi2_contingency, kruskal, mannwhitneyu
from sklearn.cluster import Birch, KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics import calinski_harabasz_score, davies_bouldin_score, silhouette_score
from sklearn.preprocessing import normalize

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
APP_DIR = os.path.dirname(os.path.abspath(__file__))
FILE_NAME = "NETFLIX MOVIES AND TV SHOWS CLUSTERING.csv"
RANDOM_STATE = 42
REQUIRED_COLUMNS = [
    "type", "title", "director", "cast", "country", "date_added",
    "release_year", "rating", "duration", "listed_in", "description",
]
TEXT_COLUMNS = ["title", "director", "cast", "country", "listed_in", "description"]
MATURE_RATINGS = {"TV-MA", "R", "NC-17"}
FAMILY_RATINGS = {"TV-Y", "TV-Y7", "TV-Y7-FV", "TV-G", "G", "TV-PG", "PG"}

# Palette: warm plum-black stage, crimson for movies, teal for TV, brass for highlights
BG, SURFACE = "#151317", "#1E1A1F"
TEXT, MUTED, GRID = "#ECE6E1", "#A39BA3", "rgba(255,255,255,0.07)"
CRIMSON, TEAL, BRASS = "#D63447", "#4FB3BF", "#E2B04A"
TYPE_COLORS = {"Movie": CRIMSON, "TV Show": TEAL}
CLUSTER_COLORS = [
    "#E4572E", "#F3A712", "#76B041", "#29A0B1", "#6C7CE8",
    "#B36AE2", "#E86AA6", "#9FB0C3", "#2FBF9B", "#C9A24B", "#8C5E58", "#5E8C61",
]

st.set_page_config(
    page_title="CineCluster",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------
st.markdown(
    f"<style>:root{{--bg:{BG};--surface:{SURFACE};--text:{TEXT};--muted:{MUTED};--grid:{GRID};"
    f"--crimson:{CRIMSON};--teal:{TEAL};--brass:{BRASS};}}</style>",
    unsafe_allow_html=True,
)

APP_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=DM+Sans:wght@400;500;700&display=swap');

/* ---------- page ---------- */
.stApp {
    background:
        radial-gradient(800px 500px at 10% -5%, rgba(214,52,71,0.22), transparent 60%),
        radial-gradient(700px 500px at 95% 0%, rgba(79,179,191,0.13), transparent 60%),
        radial-gradient(900px 600px at 50% 112%, rgba(226,176,74,0.07), transparent 60%),
        var(--bg);
    background-attachment: fixed;
}
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container { max-width: 1280px; padding-top: 1.2rem; padding-bottom: 4rem; }
::selection { background: rgba(214,52,71,0.45); }
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.14); border-radius: 8px; }

.stApp, .stApp p, .stApp label, .stApp button, .stApp input, .stApp textarea,
.stApp [data-baseweb="tab"], .stApp [data-testid="stMarkdownContainer"] {
    font-family: 'DM Sans', system-ui, sans-serif;
}
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .hero-title, .stat-value, .side-brand,
.page-title, .spot-value, .rec-title, .ccard-name, .nav-name, .poster-title {
    font-family: 'Bricolage Grotesque', 'DM Sans', system-ui, sans-serif;
    letter-spacing: -0.02em;
}
.stApp h3 {
    border-left: 3px solid var(--crimson);
    padding-left: 0.75rem;
    margin-top: 1.8rem;
    line-height: 1.2;
}
.stApp h4 { margin-top: 1.2rem; }
.muted { color: var(--muted); }

/* ---------- top navigation bar ---------- */
.st-key-topnav,
div[data-testid="stLayoutWrapper"]:has(> .st-key-topnav),
div[data-testid="stElementContainer"]:has(> .st-key-topnav) {
    position: sticky; top: 0.6rem; z-index: 990;
}
.st-key-topnav {
    padding: 0.5rem 0.8rem; margin-bottom: 1.3rem; border-radius: 20px;
    background: rgba(21,19,23,0.74);
    backdrop-filter: blur(16px) saturate(150%); -webkit-backdrop-filter: blur(16px) saturate(150%);
    border: 1px solid rgba(255,255,255,0.10);
    box-shadow: 0 14px 40px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.06);
}
.st-key-topnav [data-testid="stHorizontalBlock"] {
    align-items: center; flex-wrap: nowrap; overflow-x: auto; gap: 0.3rem; scrollbar-width: none;
}
.st-key-topnav [data-testid="stHorizontalBlock"]::-webkit-scrollbar { display: none; }
.st-key-topnav [data-testid="stColumn"] { flex: 0 0 auto !important; width: auto !important; min-width: max-content !important; }
.nav-brand { display: flex; align-items: center; padding-right: 1.1rem; margin-right: 0.4rem; border-right: 1px solid var(--grid); }
.nav-name { font-size: 1.35rem; font-weight: 800; color: var(--text); white-space: nowrap; }
.nav-name span {
    background: linear-gradient(90deg, #FF7A88, #D63447 55%, #E2B04A);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.st-key-topnav button {
    height: 2.5rem; padding: 0 1rem; border-radius: 13px; white-space: nowrap;
    border: 1px solid transparent; background: transparent; color: var(--muted);
    font-weight: 600; box-shadow: none; transform: none;
    transition: background 0.15s ease, color 0.15s ease;
}
.st-key-topnav button:hover { color: var(--text); background: rgba(255,255,255,0.08); border-color: transparent; transform: none; }
.st-key-topnav button[kind="primary"], .st-key-topnav [data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #E4572E, #D63447) !important; color: #fff !important;
    box-shadow: 0 6px 22px rgba(214,52,71,0.5);
}

/* ---------- hero ---------- */
.hero {
    position: relative; overflow: hidden;
    padding: 2.8rem 2.4rem 2.3rem; border-radius: 24px;
    border: 1px solid rgba(255,255,255,0.10);
    background: linear-gradient(125deg, rgba(30,26,31,0.92), rgba(21,19,23,0.94));
    box-shadow: 0 22px 60px rgba(0,0,0,0.45);
}
.hero-aurora {
    position: absolute; inset: -45%; pointer-events: none; opacity: 0.55; filter: blur(70px);
    background: conic-gradient(from 0deg at 50% 50%, rgba(214,52,71,0.40), rgba(226,176,74,0.18),
                rgba(79,179,191,0.30), rgba(214,52,71,0.40));
    animation: aurora-spin 30s linear infinite;
}
@keyframes aurora-spin { to { transform: rotate(360deg); } }
.hero-strip {
    position: absolute; left: 0; right: 0; height: 8px; opacity: 0.5; pointer-events: none;
    background: repeating-linear-gradient(90deg, rgba(255,255,255,0.18) 0 16px, transparent 16px 32px);
}
.hero-strip.top { top: 12px; }
.hero-strip.bottom { bottom: 12px; }
.hero-eyebrow, .hero-title, .hero-sub, .pill-row { position: relative; z-index: 1; }
.hero-eyebrow {
    font-size: 0.78rem; letter-spacing: 0.18em; text-transform: uppercase;
    color: var(--brass); font-weight: 700; margin-bottom: 0.55rem;
}
.hero-title { font-size: 4rem; font-weight: 800; line-height: 1.02; margin: 0; color: var(--text); }
.hero-title span {
    background: linear-gradient(90deg, #FF7A88, #D63447, #E2B04A, #FF7A88); background-size: 300% 100%;
    -webkit-background-clip: text; background-clip: text; color: transparent;
    animation: shine 7s linear infinite;
}
@keyframes shine { to { background-position: 300% 0; } }
.hero-sub { color: #C9C1C8; font-size: 1.15rem; margin: 0.7rem 0 0 0; max-width: 46rem; }
.pill-row { margin-top: 1.3rem; }
.pill {
    display: inline-block; padding: 4px 13px; margin: 0 8px 6px 0; border-radius: 999px;
    border: 1px solid rgba(255,255,255,0.16); background: rgba(255,255,255,0.06);
    color: var(--text); font-size: 0.8rem;
}
.pill.accent { border-color: rgba(226,176,74,0.5); background: rgba(226,176,74,0.14); color: #F3D898; }

/* ---------- ticker ---------- */
.ticker {
    overflow: hidden; margin: 1rem 0 0.4rem; padding: 0.55rem 0; border-radius: 14px;
    border: 1px solid var(--grid); background: rgba(255,255,255,0.025);
    -webkit-mask-image: linear-gradient(90deg, transparent, #000 6%, #000 94%, transparent);
    mask-image: linear-gradient(90deg, transparent, #000 6%, #000 94%, transparent);
}
.ticker-track { display: inline-flex; width: max-content; animation: ticker-scroll 55s linear infinite; }
.ticker:hover .ticker-track { animation-play-state: paused; }
.tick { white-space: nowrap; padding: 0 1.4rem; color: var(--muted); font-size: 0.92rem; }
.tick.fact { color: var(--text); font-weight: 700; }
@keyframes ticker-scroll { to { transform: translateX(-50%); } }

/* ---------- page header ---------- */
.page-head { display: flex; align-items: center; gap: 1rem; margin: 0.3rem 0 1.5rem; }
.page-icon {
    width: 54px; height: 54px; flex: none; display: flex; align-items: center; justify-content: center;
    font-size: 1.6rem; border-radius: 16px; border: 1px solid rgba(255,255,255,0.12);
    background: linear-gradient(135deg, rgba(214,52,71,0.38), rgba(226,176,74,0.18));
    box-shadow: 0 8px 24px rgba(214,52,71,0.25);
}
.page-title { font-size: 2.1rem; font-weight: 800; line-height: 1.1; color: var(--text); }
.page-sub { color: var(--muted); margin-top: 0.15rem; }

/* ---------- stat and spotlight cards ---------- */
.stat {
    padding: 1rem 1.1rem; border-radius: 16px; height: 100%;
    background: linear-gradient(160deg, rgba(255,255,255,0.055), rgba(255,255,255,0.015));
    border: 1px solid rgba(255,255,255,0.08);
    transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
}
.stat:hover { transform: translateY(-3px); border-color: rgba(214,52,71,0.6); box-shadow: 0 14px 34px rgba(214,52,71,0.16); }
.stat-icon { font-size: 1.15rem; margin-bottom: 0.2rem; }
.stat-value { font-size: 1.85rem; font-weight: 700; color: var(--text); line-height: 1.15; }
.stat-label { color: var(--muted); font-size: 0.88rem; margin-top: 0.1rem; }
.spot {
    padding: 1rem 1.1rem; border-radius: 16px; height: 100%;
    background: linear-gradient(160deg, rgba(226,176,74,0.11), rgba(255,255,255,0.02));
    border: 1px solid rgba(226,176,74,0.24); transition: transform 0.18s ease;
}
.spot:hover { transform: translateY(-3px); }
.spot-label { text-transform: uppercase; letter-spacing: 0.14em; font-size: 0.7rem; color: var(--brass); font-weight: 700; }
.spot-value { font-size: 1.35rem; font-weight: 700; margin: 0.3rem 0 0.1rem; line-height: 1.2; color: var(--text); }
.spot-sub { color: var(--muted); font-size: 0.85rem; }

/* ---------- chips and badges ---------- */
.chip { display: inline-block; padding: 2px 11px; margin: 3px 6px 3px 0; border-radius: 999px;
        background: rgba(214,52,71,0.16); color: #F4BDC4; font-size: 0.85rem; }
.chip.alt { background: rgba(79,179,191,0.16); color: #B5E4E9; }
.badge { display: inline-block; padding: 4px 12px; border-radius: 8px; font-weight: 700; font-size: 0.9rem; }
.badge.reject { background: rgba(214,52,71,0.2); color: #F4BDC4; }
.badge.keep { background: rgba(163,155,163,0.18); color: var(--text); }
.tag { display: inline-block; font-size: 0.7rem; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; padding: 2px 9px; border-radius: 6px; }
.tag.movie { background: rgba(214,52,71,0.2); color: #F4BDC4; }
.tag.tv { background: rgba(79,179,191,0.2); color: #B5E4E9; }

/* ---------- cluster gallery ---------- */
.cgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 0.9rem; margin: 0.6rem 0 1rem; }
.ccard {
    padding: 1rem 1.1rem 0.9rem; border-radius: 16px; border: 1px solid rgba(255,255,255,0.08);
    border-top: 3px solid var(--c); background: rgba(255,255,255,0.035);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.ccard:hover { transform: translateY(-3px); box-shadow: 0 14px 34px rgba(0,0,0,0.4); }
.ccard-top { display: flex; align-items: center; gap: 0.5rem; color: var(--muted); font-size: 0.76rem; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; }
.dot { width: 10px; height: 10px; border-radius: 50%; background: var(--c); box-shadow: 0 0 12px var(--c); }
.ccard-n { margin-left: auto; color: var(--text); }
.ccard-name { font-size: 1.1rem; font-weight: 700; margin: 0.45rem 0 0.65rem; line-height: 1.25; color: var(--text); }
.mix { height: 7px; border-radius: 99px; background: rgba(79,179,191,0.6); overflow: hidden; }
.mix-m { height: 100%; background: var(--crimson); }
.mix-l { display: flex; justify-content: space-between; color: var(--muted); font-size: 0.78rem; margin: 0.3rem 0 0.5rem; }

/* ---------- similar titles ---------- */
.poster {
    padding: 1.5rem 1.7rem; margin: 0.6rem 0 1rem; border-radius: 22px; border: 1px solid rgba(255,255,255,0.11);
    background: linear-gradient(135deg, rgba(214,52,71,0.24), rgba(30,26,31,0.92) 60%, rgba(79,179,191,0.15));
    box-shadow: 0 18px 44px rgba(0,0,0,0.4);
}
.poster-title { font-size: 2rem; font-weight: 800; line-height: 1.1; margin: 0.5rem 0 0.4rem; color: var(--text); }
.poster p { color: #C9C1C8; margin: 0.6rem 0 0.5rem; max-width: 52rem; }
.rgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 0.9rem; margin: 0.8rem 0; }
.rec {
    padding: 1rem 1.1rem 1.1rem; border-radius: 16px; border: 1px solid rgba(255,255,255,0.09);
    background: linear-gradient(165deg, rgba(255,255,255,0.06), rgba(255,255,255,0.02));
    transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
}
.rec:hover { transform: translateY(-3px); border-color: rgba(214,52,71,0.6); box-shadow: 0 14px 34px rgba(214,52,71,0.18); }
.rec-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.55rem; color: var(--muted); font-size: 0.85rem; }
.rec-title { font-size: 1.08rem; font-weight: 700; line-height: 1.25; margin-bottom: 0.4rem; color: var(--text); }
.sim-bar { height: 6px; border-radius: 99px; background: rgba(255,255,255,0.08); overflow: hidden; margin-top: 0.7rem; }
.sim-bar > div { height: 100%; border-radius: 99px; background: linear-gradient(90deg, #E2B04A, #D63447); }
.sim-val { color: var(--muted); font-size: 0.8rem; margin-top: 0.3rem; }

/* ---------- tabs (inside pages) ---------- */
.stTabs [data-baseweb="tab-list"] {
    gap: 0.3rem; padding: 0.3rem; border-radius: 14px; overflow-x: auto;
    background: rgba(255,255,255,0.03); border: 1px solid var(--grid);
}
.stTabs [data-baseweb="tab"] {
    height: 2.2rem; padding: 0 0.95rem; border-radius: 10px; font-weight: 500; font-size: 0.92rem;
    color: var(--muted); transition: background 0.15s ease, color 0.15s ease;
}
.stTabs [data-baseweb="tab"]:hover { color: var(--text); background: rgba(255,255,255,0.05); }
.stTabs [aria-selected="true"] { background: rgba(214,52,71,0.22); color: #fff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] { border-right: 1px solid var(--grid); }
[data-testid="stSidebar"] > div:first-child { background: linear-gradient(180deg, #1C181D 0%, #151317 100%); }
.side-brand { display: flex; align-items: center; font-size: 1.5rem; font-weight: 700; }
.logo {
    display: inline-flex; align-items: center; justify-content: center; width: 36px; height: 36px;
    margin-right: 0.65rem; border-radius: 11px; font-size: 1.1rem;
    background: linear-gradient(135deg, #E4572E, #D63447); box-shadow: 0 6px 18px rgba(214,52,71,0.4);
}
.side-section {
    margin: 1.4rem 0 0.4rem 0; padding-bottom: 0.35rem; border-bottom: 1px solid var(--grid);
    font-size: 0.74rem; letter-spacing: 0.16em; text-transform: uppercase; font-weight: 700; color: var(--brass);
}
[data-testid="stFileUploader"] section {
    border-radius: 14px; border: 1.5px dashed rgba(255,255,255,0.18); background: rgba(255,255,255,0.03);
}

/* ---------- widgets and cards ---------- */
[data-testid="stPlotlyChart"] {
    background: rgba(255,255,255,0.025); border: 1px solid var(--grid);
    border-radius: 16px; padding: 0.4rem 0.6rem; transition: border-color 0.2s ease, box-shadow 0.2s ease;
}
[data-testid="stPlotlyChart"]:hover { border-color: rgba(214,52,71,0.4); box-shadow: 0 10px 30px rgba(0,0,0,0.3); }
[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; border: 1px solid var(--grid); }
[data-testid="stMetric"] {
    background: rgba(255,255,255,0.03); border: 1px solid var(--grid); border-radius: 12px; padding: 0.55rem 0.9rem;
}
[data-testid="stExpander"] details {
    border: 1px solid var(--grid); border-radius: 14px; background: rgba(255,255,255,0.02);
}
[data-testid="stExpander"] summary { font-weight: 500; }
[data-testid="stAlert"] { border-radius: 14px; }
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
    border-radius: 12px; font-weight: 600; border: 1px solid rgba(255,255,255,0.14);
    transition: transform 0.15s ease, border-color 0.15s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover { border-color: var(--crimson); transform: translateY(-1px); }
[data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(135deg, #E4572E, #D63447); border: none; color: #fff;
}
[data-testid="stFormSubmitButton"] > button:hover { filter: brightness(1.1); transform: translateY(-1px); }

/* ---------- welcome steps and footer ---------- */
.step-card {
    padding: 1.1rem 1.2rem; border-radius: 16px; height: 100%;
    background: rgba(255,255,255,0.035); border: 1px solid rgba(255,255,255,0.08);
}
.step-num { color: var(--brass); font-weight: 700; font-size: 0.8rem; letter-spacing: 0.14em; }
.step-title { font-family: 'Bricolage Grotesque', sans-serif; font-size: 1.15rem; font-weight: 700; margin: 0.2rem 0; }
.footer {
    margin-top: 3rem; padding-top: 1rem; border-top: 1px solid var(--grid);
    color: var(--muted); font-size: 0.85rem; text-align: center;
}

@media (max-width: 768px) {
    .hero { padding: 2.2rem 1.2rem 1.8rem; }
    .hero-title { font-size: 2.6rem; }
    .page-title { font-size: 1.6rem; }
    .stat-value { font-size: 1.5rem; }
    .nav-brand { display: none; }
}
@media (prefers-reduced-motion: reduce) {
    .hero-aurora, .hero-title span, .ticker-track { animation: none; }
}
</style>
"""
st.markdown(APP_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Small UI helpers
# ---------------------------------------------------------------------------
def show_fig(fig):
    """Render a Plotly figure; falls back for older Streamlit versions."""
    try:
        st.plotly_chart(fig, width="stretch", theme=None)
    except Exception:
        st.plotly_chart(fig, use_container_width=True, theme=None)


def show_df(df, **kwargs):
    """Render a dataframe full-width; falls back for older Streamlit versions."""
    try:
        st.dataframe(df, width="stretch", hide_index=True, **kwargs)
    except Exception:
        st.dataframe(df, use_container_width=True, hide_index=True, **kwargs)


def stat(col, value, label, icon=""):
    icon_html = f'<div class="stat-icon">{icon}</div>' if icon else ""
    col.markdown(
        f'<div class="stat">{icon_html}<div class="stat-value">{value}</div>'
        f'<div class="stat-label">{label}</div></div>',
        unsafe_allow_html=True,
    )


def render_hero(subtitle, source=None):
    pills = ["TF-IDF", "Truncated SVD", "K-Means", "BIRCH", "Hypothesis tests"]
    pill_html = "".join('<span class="pill">' + name + "</span>" for name in pills)
    if source:
        pill_html = '<span class="pill accent">📄 ' + html.escape(source) + "</span>" + pill_html
    st.markdown(
        '<div class="hero"><div class="hero-aurora"></div><div class="hero-strip top"></div>'
        '<div class="hero-strip bottom"></div>'
        '<div class="hero-eyebrow">Unsupervised ML · Netflix catalogue</div>'
        '<div class="hero-title">Cine<span>Cluster</span></div>'
        f'<p class="hero-sub">{subtitle}</p>'
        f'<div class="pill-row">{pill_html}</div></div>',
        unsafe_allow_html=True,
    )


def side_section(name):
    st.markdown(f'<div class="side-section">{name}</div>', unsafe_allow_html=True)


def chips(items, alt=False):
    cls = "chip alt" if alt else "chip"
    return "".join(f'<span class="{cls}">{html.escape(str(i))}</span>' for i in items)


def page_header(icon, title, subtitle):
    st.markdown(
        f'<div class="page-head"><div class="page-icon">{icon}</div><div>'
        f'<div class="page-title">{html.escape(title)}</div>'
        f'<div class="page-sub">{html.escape(subtitle)}</div></div></div>',
        unsafe_allow_html=True,
    )


def spotlight_row(view):
    """Four highlight cards computed from the current selection."""
    items = []
    genre = count_items(view["listed_in"], 1)
    if len(genre):
        items.append(("🎭", "Top genre", genre.index[0], f"{genre.iloc[0]:,} titles"))
    country = count_items(view["country"], 1)
    if len(country):
        items.append(("🌍", "Top country", country.index[0], f"{country.iloc[0]:,} titles"))
    years = view["year_added"].dropna()
    if len(years):
        busiest = years.astype(int).value_counts()
        items.append(("📆", "Busiest year", str(busiest.index[0]), f"{busiest.iloc[0]:,} titles added"))
    ratings = view["rating"].dropna()
    if len(ratings):
        top_rating = ratings.value_counts()
        items.append(("🔞", "Top rating", top_rating.index[0], f"{top_rating.iloc[0]:,} titles"))
    for col, (icon, label, value, sub) in zip(st.columns(max(len(items), 1)), items):
        col.markdown(
            f'<div class="spot"><div class="spot-label">{icon} {label}</div>'
            f'<div class="spot-value">{html.escape(str(value))}</div>'
            f'<div class="spot-sub">{sub}</div></div>',
            unsafe_allow_html=True,
        )


def ticker(view):
    """Scrolling strip of catalogue facts and sample titles."""
    movie_share = (view["type"] == "Movie").mean()
    facts = [
        f"🎞️ {len(view):,} titles",
        f"🍿 {movie_share:.0%} movies",
        f"📺 {1 - movie_share:.0%} TV shows",
        f"🌍 {count_items(view['country'], 10_000).size:,} countries",
    ]
    sample = view.sample(min(14, len(view)), random_state=7)
    titles = [("🎬 " if t == "Movie" else "📺 ") + name for t, name in zip(sample["type"], sample["title"])]
    cells = []
    for i in range(max(len(facts), len(titles))):
        if i < len(facts):
            cells.append(f'<span class="tick fact">{facts[i]}</span>')
        if i < len(titles):
            cells.append(f'<span class="tick">{html.escape(titles[i])}</span>')
    row = "".join(cells)
    st.markdown(f'<div class="ticker"><div class="ticker-track">{row}{row}</div></div>', unsafe_allow_html=True)


def cluster_cards(data, result, labels):
    """A card per cluster: size, name, movie/TV mix and top terms."""
    cards = []
    for cluster in sorted(set(labels)):
        p = cluster_profile(data, result["X"], result["features"], labels, cluster)
        name, _ = cluster_strategy(p)
        color = CLUSTER_COLORS[int(cluster) % len(CLUSTER_COLORS)]
        movie = int(round(p["movie_share"] * 100))
        terms = "".join(f'<span class="chip">{html.escape(t)}</span>' for t in p["terms"][:3])
        cards.append(
            f'<div class="ccard" style="--c:{color}"><div class="ccard-top"><span class="dot"></span>'
            f'Cluster {cluster}<span class="ccard-n">{p["size"]:,}</span></div>'
            f'<div class="ccard-name">{html.escape(name)}</div>'
            f'<div class="mix"><div class="mix-m" style="width:{movie}%"></div></div>'
            f'<div class="mix-l"><span>{movie}% movies</span><span>{100 - movie}% TV</span></div>'
            f'<div>{terms}</div></div>'
        )
    st.markdown('<div class="cgrid">' + "".join(cards) + "</div>", unsafe_allow_html=True)


def similar_cards(out):
    """Recommendation cards for the titles closest to the chosen one."""
    cards = []
    for _, r in out.iterrows():
        sim = float(r["similarity"])
        if not np.isfinite(sim):
            continue
        kind = "tv" if r["type"] == "TV Show" else "movie"
        year = "" if pd.isna(r["release_year"]) else str(int(r["release_year"]))
        genres = chips([g for g in str(r["listed_in"]).split(", ") if g][:3], alt=True)
        pct = max(0, min(100, int(round(sim * 100))))
        cards.append(
            f'<div class="rec"><div class="rec-top"><span class="tag {kind}">{html.escape(str(r["type"]))}</span>'
            f'<span>{year}</span></div><div class="rec-title">{html.escape(str(r["title"]))}</div>'
            f'<div>{genres}</div><div class="sim-bar"><div style="width:{pct}%"></div></div>'
            f'<div class="sim-val">{pct}% match</div></div>'
        )
    if cards:
        st.markdown('<div class="rgrid">' + "".join(cards) + "</div>", unsafe_allow_html=True)


def style(fig, height=380, title=None):
    """Apply the shared chart look."""
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans, sans-serif", color=MUTED, size=13),
        margin=dict(l=8, r=8, t=48 if title else 14, b=8),
        legend=dict(title=None, orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hoverlabel=dict(font_family="DM Sans, sans-serif", bgcolor=SURFACE, bordercolor=CRIMSON, font_color=TEXT),
        colorway=[CRIMSON, TEAL, BRASS, "#6C7CE8", "#76B041", "#B36AE2"],
    )
    try:  # rounded bars need a newer Plotly; older versions simply skip this
        fig.update_layout(barcornerradius=6)
    except Exception:
        pass
    if title:
        fig.update_layout(title=dict(text=title, x=0, font=dict(size=16, color=TEXT)))
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    return fig


def hbar(counts, title, color=CRIMSON, height=380):
    s = counts.sort_values()
    fig = go.Figure(go.Bar(
        x=s.values, y=s.index, orientation="h", marker_color=color,
        hovertemplate="%{y}: %{x:,}<extra></extra>",
    ))
    fig.update_yaxes(automargin=True, showgrid=False)
    fig.update_xaxes(title="Number of titles")
    return style(fig, height, title)


def count_items(series, top):
    """Split comma-separated values and count each item."""
    items = series.fillna("").str.split(", ").explode().str.strip().replace("", np.nan).dropna()
    return items.value_counts().head(top)


def explode_column(view, col):
    """One row per comma-separated item of a text column."""
    out = view.assign(**{col: view[col].fillna("").astype(str).str.split(", ")}).explode(col)
    out[col] = out[col].str.strip()
    return out[out[col] != ""].reset_index(drop=True)


def share_table(view, col, n_items=10, n_ratings=8):
    """Counts and row percentages of rating for the most common items of a column."""
    ex = explode_column(view, col).dropna(subset=["rating"])
    ex = ex[ex["rating"].astype(str).str.strip() != ""]
    items = ex[col].value_counts().head(n_items).index
    ratings = ex["rating"].value_counts().head(n_ratings).index
    sub = ex[ex[col].isin(items) & ex["rating"].isin(ratings)]
    table = pd.crosstab(sub[col], sub["rating"]).reindex(index=items, columns=ratings, fill_value=0)
    pct = table.div(table.sum(axis=1).replace(0, np.nan), axis=0) * 100
    return table, pct


def chi_square(table):
    """Chi-square test of independence plus Cramer's V as an effect size."""
    chi2, p, _, _ = chi2_contingency(table)
    n = table.to_numpy().sum()
    k = min(table.shape) - 1
    v = float(np.sqrt(chi2 / (n * k))) if n and k > 0 else np.nan
    return chi2, p, v


def iqr_bounds(series):
    q1, q3 = series.quantile([0.25, 0.75])
    spread = q3 - q1
    return q1 - 1.5 * spread, q3 + 1.5 * spread


def format_p(p):
    return f"{p:.2e}" if p < 0.001 else f"{p:.4f}"


# ---------------------------------------------------------------------------
# Data loading and preparation
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Reading CSV...")
def read_csv_bytes(raw: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(raw))


@st.cache_data(show_spinner="Reading CSV...")
def read_csv_path(path: str, modified: float) -> pd.DataFrame:
    return pd.read_csv(path)


def find_default_csv():
    exact = os.path.join(APP_DIR, FILE_NAME)
    if os.path.exists(exact):
        return exact
    for name in sorted(os.listdir(APP_DIR)):
        if name.lower().endswith(".csv") and "netflix" in name.lower():
            return os.path.join(APP_DIR, name)
    return None


def clean_text(text):
    text = str(text).lower()
    text = re.sub(r"http\S+|www\.\S+", " ", text)   # URLs
    text = re.sub(r"[^a-z0-9\s]", " ", text)        # punctuation
    text = re.sub(r"\b\w*\d\w*\b", " ", text)       # tokens containing digits
    return re.sub(r"\s+", " ", text).strip()


STOP_WORDS = set(ENGLISH_STOP_WORDS)


def remove_stopwords(text):
    return " ".join(t for t in text.split() if t not in STOP_WORDS and len(t) > 1)


def parse_dates(series):
    series = series.astype(str).str.strip()
    try:
        return pd.to_datetime(series, errors="coerce", format="mixed")
    except (TypeError, ValueError):
        return pd.to_datetime(series, errors="coerce")


@st.cache_data(show_spinner="Cleaning data and preparing text...")
def prepare(raw: pd.DataFrame) -> pd.DataFrame:
    data = raw.drop_duplicates().reset_index(drop=True)

    # Missing text becomes an empty string so NLP does not create artificial tokens
    for col in TEXT_COLUMNS:
        data[col] = data[col].fillna("").astype(str).str.strip()
    data = data[data["title"].str.len() > 0].copy()

    data["date_added"] = parse_dates(data["date_added"])
    data["year_added"] = data["date_added"].dt.year
    data["month_added"] = data["date_added"].dt.month
    data["release_year"] = pd.to_numeric(data["release_year"], errors="coerce")

    # Movies are in minutes, TV shows in seasons
    parts = data["duration"].fillna("").astype(str).str.extract(r"(\d+)\s*(min|Season)")
    data["duration_value"] = pd.to_numeric(parts[0], errors="coerce")
    data["duration_unit"] = parts[1]

    combined = (
        data["title"] + " " + data["listed_in"] + " " + data["description"] + " "
        + data["director"] + " " + data["cast"] + " " + data["country"]
    )
    data["processed_text"] = combined.apply(clean_text).apply(remove_stopwords)
    data = data[data["processed_text"].str.len() > 0].reset_index(drop=True)
    data["label"] = data["title"] + " (" + data["type"].fillna("?") + ", " + \
        data["release_year"].fillna(0).astype(int).astype(str).replace("0", "year unknown") + ")"
    return data


# ---------------------------------------------------------------------------
# Clustering pipeline
# ---------------------------------------------------------------------------
def score_labels(Xr, labels):
    if len(set(labels)) < 2:
        return {"silhouette": np.nan, "davies_bouldin": np.nan, "calinski_harabasz": np.nan}
    return {
        "silhouette": silhouette_score(Xr, labels, sample_size=min(3000, len(labels)), random_state=RANDOM_STATE),
        "davies_bouldin": davies_bouldin_score(Xr, labels),
        "calinski_harabasz": calinski_harabasz_score(Xr, labels),
    }


@st.cache_resource(show_spinner=False)
def run_pipeline(texts: tuple, max_features: int, n_components: int, auto_k: bool, k_manual: int):
    """TF-IDF, Truncated SVD, then K-Means and BIRCH. Cached so reruns are instant."""
    tfidf = TfidfVectorizer(
        max_features=max_features, min_df=2, max_df=0.90, ngram_range=(1, 2), sublinear_tf=True
    )
    X = tfidf.fit_transform(texts)

    n_comp = min(n_components, X.shape[1] - 1, X.shape[0] - 1)
    if n_comp < 2:
        raise ValueError("Not enough text features or titles for dimensionality reduction.")
    svd = TruncatedSVD(n_components=n_comp, random_state=RANDOM_STATE)
    Xr = normalize(svd.fit_transform(X))

    # Search k on a reproducible sample for speed
    rng = np.random.RandomState(RANDOM_STATE)
    sample = Xr[rng.choice(len(Xr), size=min(3000, len(Xr)), replace=False)]
    ks = list(range(2, 11))
    inertias, silhouettes = [], []
    for k in ks:
        model = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10)
        sample_labels = model.fit_predict(sample)
        inertias.append(model.inertia_)
        silhouettes.append(silhouette_score(sample, sample_labels))
    best_k = ks[int(np.argmax(silhouettes))]
    k = best_k if auto_k else k_manual

    km_labels = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=20).fit_predict(Xr)
    birch_labels = Birch(n_clusters=k, threshold=0.5).fit_predict(Xr)

    return {
        "X": X,
        "Xr": Xr,
        "features": np.array(tfidf.get_feature_names_out()),
        "variance": float(svd.explained_variance_ratio_.sum()),
        "ks": ks,
        "inertias": inertias,
        "silhouettes": silhouettes,
        "best_k": best_k,
        "k": k,
        "labels": {"K-Means": km_labels, "BIRCH": birch_labels},
        "scores": {
            "K-Means": score_labels(Xr, km_labels),
            "BIRCH": score_labels(Xr, birch_labels),
        },
    }


def cluster_terms(X, features, idx, n=10):
    mean = np.asarray(X[idx].mean(axis=0)).ravel()
    return features[mean.argsort()[-n:][::-1]].tolist()


# ---------------------------------------------------------------------------
# Hypothesis tests
# ---------------------------------------------------------------------------
def hypothesis_tests(view):
    results = []

    # 1. Content type vs rating
    r = {
        "title": "Do Movies and TV Shows have different rating mixes?",
        "h0": "Content type and rating are independent.",
        "h1": "Content type and rating are associated.",
        "test": "Chi-square test of independence",
        "why": "both variables are categories, and the test checks whether their distributions are linked.",
        "stat_name": "Chi-square",
        "reject": "Movies and TV Shows differ in how their ratings are spread.",
        "keep": "No evidence that rating depends on content type.",
    }
    table = pd.crosstab(view["type"], view["rating"]) if len(view) else pd.DataFrame()
    if table.shape[0] >= 2 and table.shape[1] >= 2:
        chi2, p, v = chi_square(table)
        r.update(stat=chi2, p=p, note=f"Cramer's V = {v:.2f} (0 means no link, 1 a perfect link).")
    else:
        r.update(p=None, note="This test needs both Movies and TV Shows in the current filters.")
    results.append(r)

    # 2. Release year, Movies vs TV Shows
    r = {
        "title": "Were Movies and TV Shows released in different years?",
        "h0": "Release-year distributions are the same for Movies and TV Shows.",
        "h1": "Release-year distributions differ.",
        "test": "Mann-Whitney U test",
        "why": "it compares two independent groups without assuming a normal distribution.",
        "stat_name": "U statistic",
        "reject": "Movies and TV Shows come from different release-year distributions.",
        "keep": "No evidence that release years differ between the two types.",
    }
    movie_years = view.loc[view["type"] == "Movie", "release_year"].dropna()
    tv_years = view.loc[view["type"] == "TV Show", "release_year"].dropna()
    if len(movie_years) and len(tv_years):
        u, p = mannwhitneyu(movie_years, tv_years, alternative="two-sided")
        r.update(stat=u, p=p)
    else:
        r.update(p=None, note="This test needs both Movies and TV Shows in the current filters.")
    results.append(r)

    # 3. Movie runtime across ratings
    r = {
        "title": "Does movie runtime vary by rating?",
        "h0": "Runtime distributions are equal across the six most common ratings.",
        "h1": "At least one rating has a different runtime distribution.",
        "test": "Kruskal-Wallis test",
        "why": "it compares several independent groups without assuming a normal distribution.",
        "stat_name": "H statistic",
        "reject": "Movie runtime differs for at least one rating.",
        "keep": "No evidence that runtime differs across ratings.",
    }
    runtime = view[(view["type"] == "Movie") & (view["duration_unit"] == "min")].dropna(
        subset=["duration_value", "rating"]
    )
    common = runtime["rating"].value_counts().head(6).index
    groups = [runtime.loc[runtime["rating"] == c, "duration_value"].values for c in common]
    groups = [g for g in groups if len(g) > 0]
    if len(groups) >= 2:
        h, p = kruskal(*groups)
        r.update(stat=h, p=p, note=f"Ratings tested: {', '.join(common)}")
    else:
        r.update(p=None, note="Not enough movies with ratings in the current filters.")
    results.append(r)

    # 4. Country vs rating
    r = {
        "title": "Does the rating mix depend on the country?",
        "h0": "Rating and country are independent for the ten most common countries.",
        "h1": "Rating and country are associated.",
        "test": "Chi-square test of independence",
        "why": "both variables are categories, and the test checks whether the rating mix changes by country.",
        "stat_name": "Chi-square",
        "reject": "Different countries have different rating mixes.",
        "keep": "No evidence that rating depends on country.",
    }
    table, _ = share_table(view, "country", 10, 8)
    table = table.loc[table.sum(axis=1) > 0, table.sum(axis=0) > 0]
    if table.shape[0] >= 2 and table.shape[1] >= 2:
        chi2, p, v = chi_square(table)
        r.update(stat=chi2, p=p, note=(
            f"Cramer's V = {v:.2f}. Titles with several countries count once per country, "
            "so the rows overlap a little."))
    else:
        r.update(p=None, note="Not enough countries with ratings in the current filters.")
    results.append(r)

    # 5. Director vs rating
    r = {
        "title": "Is a director linked to the rating of their titles?",
        "h0": "Rating and director are independent.",
        "h1": "Rating and director are associated.",
        "test": "Chi-square test of independence",
        "why": "both variables are categories, and the test checks whether some directors stick to certain ratings.",
        "stat_name": "Chi-square",
        "reject": "Some directors tend to work in particular ratings.",
        "keep": "No evidence that rating depends on director.",
    }
    ex = explode_column(view, "director").dropna(subset=["rating"])
    counts = ex["director"].value_counts()
    directors = counts[counts >= 5].index
    top_ratings = ex["rating"].value_counts().head(8).index
    sub = ex[ex["director"].isin(directors) & ex["rating"].isin(top_ratings)]
    table = pd.crosstab(sub["director"], sub["rating"]) if len(sub) else pd.DataFrame()
    if table.shape[0] >= 2 and table.shape[1] >= 2:
        chi2, p, v = chi_square(table)
        r.update(stat=chi2, p=p, note=(
            f"{table.shape[0]} directors with at least 5 rated titles. Cramer's V = {v:.2f}. "
            "Many cells are small, so treat the p-value as a guide."))
    else:
        r.update(p=None, note="Needs at least two directors with 5 or more rated titles.")
    results.append(r)
    return results


# ---------------------------------------------------------------------------
# Tab renderers
# ---------------------------------------------------------------------------
def render_overview(view):
    left, right = st.columns([2, 3])
    with left:
        counts = view["type"].value_counts()
        fig = go.Figure(go.Pie(
            labels=counts.index, values=counts.values, hole=0.62, sort=False,
            marker=dict(colors=[TYPE_COLORS.get(t, MUTED) for t in counts.index], line=dict(color=BG, width=3)),
            textinfo="percent", hovertemplate="%{label}: %{value:,} titles<extra></extra>",
        ))
        show_fig(style(fig, 360, "Movies and TV Shows"))
    with right:
        by_year = (
            view.dropna(subset=["year_added"]).groupby(["year_added", "type"]).size().reset_index(name="titles")
        )
        fig = px.line(
            by_year, x="year_added", y="titles", color="type", markers=True,
            color_discrete_map=TYPE_COLORS,
        )
        fig.update_xaxes(title="Year added to Netflix", dtick=1)
        fig.update_yaxes(title="Titles added")
        show_fig(style(fig, 360, "Titles added each year"))

    left, right = st.columns(2)
    with left:
        show_fig(hbar(count_items(view["country"], 10), "Top 10 countries"))
    with right:
        ratings = view["rating"].fillna("Unknown").value_counts().head(12)
        show_fig(hbar(ratings, "Most common ratings", color=BRASS))
    st.caption("Titles with several countries are counted once for each country.")


def render_explore(view):
    genres_tab, runtime_tab, people_tab, links_tab, outlier_tab, quality_tab = st.tabs(
        ["Genres", "Runtime and release", "Cast and directors",
         "Country and director vs rating", "Outliers", "Data quality"]
    )

    with genres_tab:
        left, right = st.columns(2)
        with left:
            show_fig(hbar(count_items(view["listed_in"], 15), "Top 15 genres", height=480))
        with right:
            exploded = view.assign(genre=view["listed_in"].str.split(", ")).explode("genre")
            exploded = exploded[exploded["genre"] != ""]
            top = exploded["genre"].value_counts().head(10).index
            grouped = (
                exploded[exploded["genre"].isin(top)].groupby(["genre", "type"]).size().reset_index(name="titles")
            )
            fig = px.bar(
                grouped, x="titles", y="genre", color="type", orientation="h", barmode="group",
                color_discrete_map=TYPE_COLORS, category_orders={"genre": list(top[::-1])},
            )
            fig.update_xaxes(title="Number of titles")
            fig.update_yaxes(title=None, showgrid=False)
            show_fig(style(fig, 480, "Top genres by content type"))

    with runtime_tab:
        movies = view[(view["type"] == "Movie") & (view["duration_unit"] == "min")].dropna(subset=["duration_value"])
        left, right = st.columns(2)
        with left:
            fig = px.histogram(movies, x="duration_value", nbins=30, color_discrete_sequence=[CRIMSON])
            fig.update_xaxes(title="Runtime (minutes)")
            fig.update_yaxes(title="Movies")
            fig.update_traces(marker_line_color=BG, marker_line_width=1)
            show_fig(style(fig, 360, "Movie runtime"))
        with right:
            fig = px.histogram(view.dropna(subset=["release_year"]), x="release_year", nbins=30,
                               color_discrete_sequence=[TEAL])
            fig.update_xaxes(title="Release year")
            fig.update_yaxes(title="Titles")
            fig.update_traces(marker_line_color=BG, marker_line_width=1)
            show_fig(style(fig, 360, "Release years"))

        left, right = st.columns(2)
        with left:
            data_m = movies.dropna(subset=["rating"])
            order = list(data_m["rating"].value_counts().head(8).index)
            fig = px.box(data_m[data_m["rating"].isin(order)], x="rating", y="duration_value",
                         category_orders={"rating": order}, color_discrete_sequence=[CRIMSON])
            fig.update_xaxes(title="Rating")
            fig.update_yaxes(title="Runtime (minutes)")
            show_fig(style(fig, 380, "Movie runtime by rating"))
        with right:
            shows = view[(view["type"] == "TV Show") & (view["duration_unit"] == "Season")].dropna(
                subset=["duration_value", "rating"]
            )
            order = list(shows["rating"].value_counts().head(8).index)
            fig = px.box(shows[shows["rating"].isin(order)], x="rating", y="duration_value",
                         category_orders={"rating": order}, color_discrete_sequence=[TEAL])
            fig.update_xaxes(title="Rating")
            fig.update_yaxes(title="Seasons")
            show_fig(style(fig, 380, "TV show seasons by rating"))

    with people_tab:
        left, right = st.columns(2)
        with left:
            show_fig(hbar(count_items(view["cast"], 10), "Most credited actors"))
        with right:
            show_fig(hbar(count_items(view["director"], 10), "Most credited directors", color=TEAL))
        st.caption("Credit counts show catalogue appearances, not popularity or quality.")

    with quality_tab:
        left, right = st.columns(2)
        with left:
            checked = view[REQUIRED_COLUMNS].replace({"": np.nan})
            missing = (checked.isna().mean() * 100)
            missing = missing[missing > 0]
            if missing.empty:
                st.info("No missing values in the current selection.")
            else:
                fig = hbar(missing.round(1), "Missing values by column", color=BRASS)
                fig.update_xaxes(title="Missing (%)")
                show_fig(fig)
        with right:
            numeric = view[["release_year", "year_added", "month_added", "duration_value"]].apply(
                pd.to_numeric, errors="coerce"
            ).dropna(axis=1, how="all")
            corr = numeric.corr()
            fig = px.imshow(
                corr, text_auto=".2f", zmin=-1, zmax=1, aspect="auto",
                color_continuous_scale=[[0, TEAL], [0.5, SURFACE], [1, CRIMSON]],
            )
            fig.update_coloraxes(showscale=False)
            show_fig(style(fig, 380, "Correlation of numeric columns"))
        st.caption(
            "Duration mixes movie minutes with TV seasons, so read its correlations with care."
        )

    with links_tab:
        render_rating_links(view)

    with outlier_tab:
        render_outliers(view)


def rating_heatmap(pct, title):
    fig = px.imshow(
        pct.round(0), text_auto=".0f", aspect="auto", labels=dict(color="% of titles"),
        color_continuous_scale=[[0, SURFACE], [1, CRIMSON]],
    )
    fig.update_coloraxes(showscale=False)
    fig.update_xaxes(title="Rating", showgrid=False)
    fig.update_yaxes(title=None, showgrid=False)
    return style(fig, 420, title)


def render_rating_links(view):
    st.markdown("#### Country: content type and rating")
    left, right = st.columns(2)
    with left:
        ex = explode_column(view, "country")
        top = ex["country"].value_counts().head(10).index
        grouped = ex[ex["country"].isin(top)].groupby(["country", "type"]).size().reset_index(name="titles")
        fig = px.bar(
            grouped, x="titles", y="country", color="type", orientation="h", barmode="stack",
            color_discrete_map=TYPE_COLORS, category_orders={"country": list(top[::-1])},
        )
        fig.update_xaxes(title="Number of titles")
        fig.update_yaxes(title=None, showgrid=False)
        show_fig(style(fig, 420, "Movies and TV Shows in the top 10 countries"))
    with right:
        table, pct = share_table(view, "country")
        if table.to_numpy().sum() == 0:
            st.info("No rated titles in the current selection.")
        else:
            show_fig(rating_heatmap(pct, "Rating mix by country (% of rated titles)"))
    st.caption(
        "Each heatmap row adds up to 100%. Titles with several countries are counted once for each country."
    )

    st.markdown("#### Director and rating")
    left, right = st.columns(2)
    with left:
        table, pct = share_table(view, "director")
        if table.to_numpy().sum() == 0:
            st.info("No rated titles with a director in the current selection.")
        else:
            show_fig(rating_heatmap(pct, "Rating mix of the 10 most credited directors (%)"))
    with right:
        ex = explode_column(view, "director").dropna(subset=["rating"])
        counts = ex["director"].value_counts()
        eligible = counts[counts >= 5].index
        if len(eligible) == 0:
            st.info("No director has 5 or more rated titles in the current selection.")
        else:
            mature = (
                ex[ex["director"].isin(eligible)].groupby("director")["rating"]
                .apply(lambda s: s.isin(MATURE_RATINGS).mean() * 100)
                .sort_values(ascending=False).head(10).round(0)
            )
            fig = hbar(mature, "Directors with the most mature-rated titles", color=BRASS)
            fig.update_xaxes(title="Titles rated TV-MA, R or NC-17 (%)")
            show_fig(fig)
    st.caption("Directors need at least 5 rated titles to appear in the right-hand chart.")


def render_outliers(view):
    st.markdown(
        "Outliers are flagged with the **IQR rule**: a value is an outlier when it lies more than "
        "1.5 times the interquartile range beyond the first or third quartile."
    )
    specs = [
        ("Movie runtime (minutes)", view[(view["type"] == "Movie") & (view["duration_unit"] == "min")],
         "duration_value", CRIMSON),
        ("TV show length (seasons)", view[(view["type"] == "TV Show") & (view["duration_unit"] == "Season")],
         "duration_value", TEAL),
        ("Release year", view, "release_year", BRASS),
    ]
    usable = {}
    cols = st.columns(3)
    for col, (name, frame, field, color) in zip(cols, specs):
        values = frame[field].dropna()
        with col:
            if len(values) < 5:
                st.info(f"Not enough data for {name.lower()}.")
                continue
            lo, hi = iqr_bounds(values)
            flagged = frame[(frame[field] < lo) | (frame[field] > hi)]
            usable[name] = (frame, field, lo, hi)
            fig = px.box(frame, y=field, points="outliers", color_discrete_sequence=[color])
            fig.update_yaxes(title=name)
            fig.update_xaxes(showticklabels=False)
            show_fig(style(fig, 320, name))
            st.markdown(f"**{len(flagged):,} outliers** ({len(flagged) / len(values):.1%})")
            st.caption(f"Normal range: {lo:,.0f} to {hi:,.0f}")

    if usable:
        st.markdown("##### Exceptional cases")
        choice = st.selectbox("Show the outlying titles for", list(usable), key="outlier_choice")
        frame, field, lo, hi = usable[choice]
        flagged = frame[(frame[field] < lo) | (frame[field] > hi)].copy()
        flagged["distance"] = (flagged[field] - frame[field].median()).abs()
        flagged = flagged.sort_values("distance", ascending=False).head(15)
        table = flagged[["title", "type", "release_year", "duration", "rating", "listed_in"]].copy()
        table["release_year"] = table["release_year"].astype("Int64")
        table.columns = ["Title", "Type", "Released", "Duration", "Rating", "Genres"]
        show_df(table, column_config={"Released": st.column_config.NumberColumn(format="%d")})
        st.caption(
            "Outliers are kept, not removed. Clustering uses text only, so an extreme runtime or an old "
            "release year cannot distort the clusters. They are reported here as exceptional cases."
        )


def render_hypotheses(view):
    alpha = st.select_slider("Significance level", options=[0.01, 0.05, 0.10], value=0.05)
    st.caption("Tests run on the titles that match your sidebar filters.")
    results = hypothesis_tests(view)
    ran = [r for r in results if r.get("p") is not None]
    significant = sum(1 for r in ran if r["p"] < alpha)
    c1, c2, c3 = st.columns(3)
    stat(c1, len(ran), "tests run", "🧪")
    stat(c2, significant, f"significant at {alpha:.0%}", "✅")
    stat(c3, len(ran) - significant, "not significant", "➖")
    st.write("")
    for r in results:
        with st.container(border=True):
            left, right = st.columns([3, 2])
            left.markdown(f"**{r['title']}**")
            left.markdown(f"H₀: {r['h0']}  \nH₁: {r['h1']}")
            left.caption(f"{r['test']}: {r['why']}")
            if r.get("p") is None:
                right.info(r["note"])
                continue
            a, b = right.columns(2)
            a.metric(r["stat_name"], f"{r['stat']:,.2f}")
            b.metric("p-value", format_p(r["p"]))
            if r["p"] < alpha:
                right.markdown(
                    f'<span class="badge reject">Reject H₀</span> {r["reject"]}', unsafe_allow_html=True
                )
            else:
                right.markdown(
                    f'<span class="badge keep">Fail to reject H₀</span> {r["keep"]}', unsafe_allow_html=True
                )
            if r.get("note"):
                right.caption(r["note"])


def render_dendrogram(data, Xr):
    n = st.slider("Titles in the dendrogram", 20, 80, 40, step=10, key="dendro_n")
    idx = np.random.RandomState(RANDOM_STATE).choice(len(Xr), size=min(n, len(Xr)), replace=False)
    labels = [t[:30] for t in data["title"].iloc[idx]]
    fig = create_dendrogram(
        Xr[idx], orientation="left", labels=labels,
        linkagefun=lambda x: linkage(x, "ward"), colorscale=CLUSTER_COLORS,
    )
    fig = style(fig, max(520, 20 * len(idx)))
    fig.update_layout(autosize=True, width=None, showlegend=False)
    show_fig(fig)
    st.caption(
        "Ward hierarchical clustering on a reproducible random sample of titles. Branches that join early "
        "are the most similar. A full dendrogram of every title would be unreadable, so a sample is shown."
    )


def render_clusters(data, result):
    X, Xr, features = result["X"], result["Xr"], result["features"]
    scores = result["scores"]
    winner = max(scores, key=lambda m: -np.inf if np.isnan(scores[m]["silhouette"]) else scores[m]["silhouette"])

    c1, c2, c3, c4 = st.columns(4)
    stat(c1, result["k"], "clusters", "🧩")
    stat(c2, f"{scores['K-Means']['silhouette']:.3f}", "K-Means silhouette", "📐")
    stat(c3, f"{result['variance']:.0%}", "text variance kept by SVD", "📉")
    stat(c4, winner, "scores higher on silhouette", "🏆")
    st.write("")

    algo = st.radio("Colour the map by", ["K-Means", "BIRCH"], horizontal=True)
    labels = result["labels"][algo]
    order = [str(c) for c in sorted(set(labels))]
    map_df = pd.DataFrame({
        "x": Xr[:, 0], "y": Xr[:, 1], "Title": data["title"], "Type": data["type"],
        "Genres": data["listed_in"], "Cluster": labels.astype(str),
    })
    fig = px.scatter(
        map_df, x="x", y="y", color="Cluster", hover_name="Title", render_mode="webgl",
        hover_data={"Type": True, "Genres": True, "x": False, "y": False, "Cluster": True},
        category_orders={"Cluster": order}, color_discrete_sequence=CLUSTER_COLORS, opacity=0.75,
    )
    fig.update_traces(marker=dict(size=5))
    fig.update_xaxes(title="SVD component 1", showticklabels=False)
    fig.update_yaxes(title="SVD component 2", showticklabels=False)
    show_fig(style(fig, 560, f"Every title on a 2D map ({algo})"))
    st.caption("Titles that sit close together have similar genres, descriptions, cast and countries.")

    st.markdown("### Cluster gallery")
    cluster_cards(data, result, labels)

    left, right = st.columns([2, 3])
    with left:
        metrics = pd.DataFrame({
            "Model": list(scores.keys()),
            "Silhouette (higher is better)": [s["silhouette"] for s in scores.values()],
            "Davies-Bouldin (lower is better)": [s["davies_bouldin"] for s in scores.values()],
            "Calinski-Harabasz (higher is better)": [s["calinski_harabasz"] for s in scores.values()],
        })
        st.markdown("**Model comparison**")
        show_df(metrics.style.format({
            "Silhouette (higher is better)": "{:.4f}",
            "Davies-Bouldin (lower is better)": "{:.4f}",
            "Calinski-Harabasz (higher is better)": "{:,.1f}",
        }))
        st.caption("These scores measure how compact and separate the clusters are. They are not accuracy.")
    with right:
        with st.expander("How the number of clusters was chosen"):
            a, b = st.columns(2)
            fig = go.Figure(go.Scatter(x=result["ks"], y=result["inertias"], mode="lines+markers",
                                       line=dict(color=CRIMSON)))
            fig.update_xaxes(title="Clusters (k)", dtick=1)
            fig.update_yaxes(title="Inertia")
            with a:
                show_fig(style(fig, 280, "Elbow method"))
            fig = go.Figure(go.Scatter(x=result["ks"], y=result["silhouettes"], mode="lines+markers",
                                       line=dict(color=TEAL)))
            fig.update_xaxes(title="Clusters (k)", dtick=1)
            fig.update_yaxes(title="Silhouette")
            with b:
                show_fig(style(fig, 280, "Silhouette score"))
            st.caption(f"Best k on a 3,000-title sample: {result['best_k']}. Using k = {result['k']}.")

    with st.expander("Hierarchical view (dendrogram)"):
        render_dendrogram(data, Xr)

    st.markdown("### What is in each cluster")
    st.caption("Clusters are algorithmic groups, not official genres. Check the sample titles before relying on them.")
    sizes = pd.Series(labels).value_counts()
    for rank, cluster in enumerate(sizes.index):
        idx = np.where(labels == cluster)[0]
        terms = cluster_terms(X, features, idx)
        header = f"Cluster {cluster}: {', '.join(terms[:3])} ({len(idx):,} titles)"
        with st.expander(header, expanded=(rank == 0)):
            left, right = st.columns([2, 3])
            movie_share = (data.loc[idx, "type"] == "Movie").mean()
            with left:
                st.markdown(f"**{movie_share:.0%} movies, {1 - movie_share:.0%} TV shows**")
                st.markdown("Representative terms")
                st.markdown(chips(terms), unsafe_allow_html=True)
                st.markdown("Top genres")
                top_genres = count_items(data.loc[idx, "listed_in"], 5).index.tolist()
                st.markdown(chips(top_genres, alt=True), unsafe_allow_html=True)
            with right:
                centroid = Xr[idx].mean(axis=0)
                closest = idx[((Xr[idx] - centroid) ** 2).sum(axis=1).argsort()[:8]]
                st.markdown("Titles closest to the cluster centre")
                show_df(data.loc[closest, ["title", "type", "listed_in"]].rename(
                    columns={"title": "Title", "type": "Type", "listed_in": "Genres"}
                ))


def cluster_profile(data, X, features, labels, cluster):
    idx = np.where(labels == cluster)[0]
    sub = data.iloc[idx]
    n = len(sub)
    genres = count_items(sub["listed_in"], 3).index.tolist()
    countries = count_items(sub["country"], 3)
    ratings = sub["rating"].dropna()
    return {
        "cluster": cluster,
        "size": n,
        "terms": cluster_terms(X, features, idx, 6),
        "genres": genres,
        "top_country": countries.index[0] if len(countries) else None,
        "top_country_share": float(countries.iloc[0] / n) if len(countries) else 0.0,
        "movie_share": float((sub["type"] == "Movie").mean()),
        "median_year": float(sub["release_year"].median()) if sub["release_year"].notna().any() else np.nan,
        "recent_share": float((sub["release_year"] >= 2018).mean()),
        "mature_share": float(ratings.isin(MATURE_RATINGS).mean()) if len(ratings) else 0.0,
        "family_share": float(ratings.isin(FAMILY_RATINGS).mean()) if len(ratings) else 0.0,
    }


def cluster_strategy(p):
    """Rule-based suggestions that follow from the numbers in one cluster profile."""
    name = " and ".join(p["genres"][:2]) if p["genres"] else ", ".join(p["terms"][:3])
    tips = []
    if p["movie_share"] >= 0.75:
        tips.append("Film-led cluster: keep a steady flow of stand-alone titles for 'watch tonight' rows and weekend promotion.")
    elif p["movie_share"] <= 0.35:
        tips.append("Series-led cluster: prioritise renewals and multi-season arcs, and promote with binge-friendly release windows.")
    else:
        tips.append("Mixed formats: cross-promote films and series together so a viewer can follow one theme across formats.")

    country, share = p["top_country"], p["top_country_share"]
    if country and country != "United States" and share >= 0.35:
        tips.append(f"Strong link to {country} ({share:.0%} of titles): localise with subtitles and dubbing, and test the cluster in neighbouring markets.")
    elif country == "United States" and share >= 0.5:
        tips.append(f"US-centred ({share:.0%} of titles): treat as core catalogue and defend it with fresh releases and library refreshes.")
    else:
        tips.append("Mixed origins: promote as a worldwide discovery row rather than by country.")

    if p["family_share"] >= 0.4:
        tips.append("Family and kids audience: surface in kids' profiles and family rows, with parental-control friendly metadata.")
    elif p["mature_share"] >= 0.5:
        tips.append("Mostly mature ratings: target adult profiles and keep it out of kids' and family rows.")
    else:
        tips.append("Teen and general audience: recommend broadly, using rating-aware rows.")

    if not np.isnan(p["median_year"]) and p["median_year"] < 2010:
        tips.append("Older titles (median release " + f"{p['median_year']:.0f}): a library or classics row with low acquisition priority.")
    elif p["recent_share"] >= 0.6:
        tips.append(f"Mostly recent releases ({p['recent_share']:.0%} from 2018 on): worth launch-time promotion.")
    else:
        tips.append("Mixed vintage: pair newer titles with older ones in the same row.")
    return name, tips


def render_insights(data, result):
    st.markdown("### Key findings")
    by_year = data.dropna(subset=["year_added"]).groupby(["year_added", "type"]).size().unstack(fill_value=0)
    findings = []
    movie_share = (data["type"] == "Movie").mean()
    findings.append(f"The catalogue has **{len(data):,} titles**: {movie_share:.0%} movies and {1 - movie_share:.0%} TV shows.")
    if {"Movie", "TV Show"} <= set(by_year.columns):
        totals = by_year.sum(axis=1)
        solid = totals[totals >= 50].index
        if len(solid) >= 2:
            first, last = int(solid.min()), int(solid.max())
            tv_first = by_year.loc[first, "TV Show"] / totals[first]
            tv_last = by_year.loc[last, "TV Show"] / totals[last]
            findings.append(
                f"TV shows were **{tv_first:.0%}** of titles added in {first} and **{tv_last:.0%}** of those added in {last}."
            )
        findings.append(
            f"Movie additions peaked in **{int(by_year['Movie'].idxmax())}** and TV show additions in "
            f"**{int(by_year['TV Show'].idxmax())}**."
        )
    countries = count_items(data["country"], 3)
    if len(countries):
        findings.append("Most common countries: " + ", ".join(f"**{c}** ({n:,})" for c, n in countries.items()) + ".")
    ratings = data["rating"].dropna()
    if len(ratings):
        findings.append(
            f"The most common rating is **{ratings.value_counts().index[0]}**, and "
            f"{ratings.isin(MATURE_RATINGS).mean():.0%} of rated titles are TV-MA, R or NC-17."
        )
    for line in findings:
        st.markdown(f"- {line}")

    st.markdown("##### Hypothesis tests at the 5% level")
    for r in hypothesis_tests(data):
        if r.get("p") is None:
            continue
        verdict = "significant" if r["p"] < 0.05 else "not significant"
        st.markdown(f"- {r['title']} **{verdict}** (p = {format_p(r['p'])}).")

    if result is None:
        st.warning("Clustering needs at least 50 titles, so the cluster strategy is unavailable.")
        return

    scores = result["scores"]
    winner = max(scores, key=lambda m: -np.inf if np.isnan(scores[m]["silhouette"]) else scores[m]["silhouette"])
    st.markdown("### Strategy for each cluster")
    st.caption(
        "These are rule-based suggestions built from each cluster's mix of format, country, rating and release "
        "year. Treat them as starting points to check against viewing data."
    )
    algo = st.radio("Clusters from", ["K-Means", "BIRCH"], horizontal=True, key="insight_algo")
    labels = result["labels"][algo]
    sizes = pd.Series(labels).value_counts()
    for cluster in sizes.index:
        p = cluster_profile(data, result["X"], result["features"], labels, cluster)
        name, tips = cluster_strategy(p)
        with st.expander(f"Cluster {cluster}: {name} ({p['size']:,} titles)"):
            st.markdown(f"**Defining terms:** {', '.join(p['terms'])}")
            st.markdown(
                f"{p['movie_share']:.0%} movies. Median release year "
                f"{'n/a' if np.isnan(p['median_year']) else int(p['median_year'])}. "
                f"{p['mature_share']:.0%} mature-rated, {p['family_share']:.0%} family-rated."
            )
            for tip in tips:
                st.markdown(f"- {tip}")

    st.markdown("### Conclusion")
    st.markdown(
        f"Text-based clustering of titles, using genres, descriptions, cast, directors and countries, "
        f"found **{result['k']} groups**. K-Means scored {scores['K-Means']['silhouette']:.3f} and BIRCH "
        f"{scores['BIRCH']['silhouette']:.3f} on silhouette, so **{winner}** separated the titles better. "
        "Scores this low are common for text data, where genres overlap, so the clusters work best as soft "
        "groupings for planning and recommendations, not as strict categories."
    )
    st.markdown("### How this helps stakeholders")
    st.markdown(
        "- **Content and acquisition teams** can see which themes are crowded and which are thin, and compare "
        "the movie and TV balance of each theme.\n"
        "- **Recommendation teams** can use the cluster and the similar-titles list to place a new title that "
        "has no viewing history yet.\n"
        "- **Marketing and regional teams** can use the country and rating patterns to choose which clusters to "
        "localise and which audiences to target.\n"
        "- **Curation teams** can build themed rows straight from the clusters."
    )
    st.caption(
        "Limits: the data is a catalogue snapshot with no viewing figures, so the groups show what titles are "
        "alike, not what viewers prefer."
    )


def render_similar(data, result):
    Xr = result["Xr"]
    st.markdown("Pick a title and see which others have the closest text profile.")
    left, right = st.columns([3, 1])
    labels = data["label"].tolist()
    choice = left.selectbox("Title", options=list(range(len(data))), format_func=lambda i: labels[i])
    top_n = right.slider("Results", 3, 20, 8)
    same_type = st.checkbox("Only show the same type (Movie or TV Show)")

    row = data.iloc[choice]
    kind = "tv" if row["type"] == "TV Show" else "movie"
    year = "" if pd.isna(row["release_year"]) else f" · {int(row['release_year'])}"
    genre_chips = chips([g for g in row["listed_in"].split(", ") if g], alt=True)
    st.markdown(
        f'<div class="poster"><span class="tag {kind}">{html.escape(str(row["type"]))}{year}</span>'
        f'<div class="poster-title">{html.escape(str(row["title"]))}</div><div>{genre_chips}</div>'
        f'<p>{html.escape(str(row["description"]))}</p>'
        f'<div class="muted">K-Means cluster {result["labels"]["K-Means"][choice]} · '
        f'BIRCH cluster {result["labels"]["BIRCH"][choice]}</div></div>',
        unsafe_allow_html=True,
    )

    similarity = Xr @ Xr[choice]
    similarity[choice] = -np.inf
    if same_type:
        similarity[(data["type"] != row["type"]).to_numpy()] = -np.inf
    nearest = np.argsort(similarity)[::-1][:top_n]
    out = data.loc[nearest, ["title", "type", "release_year", "listed_in"]].copy()
    out["similarity"] = similarity[nearest]
    out["release_year"] = out["release_year"].astype("Int64")
    st.markdown("### Closest matches")
    similar_cards(out)
    out.columns = ["Title", "Type", "Released", "Genres", "Similarity"]
    with st.expander("Show as a table"):
        show_df(
            out,
            column_config={
                "Released": st.column_config.NumberColumn(format="%d"),
                "Similarity": st.column_config.ProgressColumn(min_value=0.0, max_value=1.0, format="%.2f"),
            },
        )
    st.caption("Similarity is the cosine similarity of the reduced text vectors (1 means identical profile).")


def render_data(view, data, result):
    labels_df = pd.DataFrame({
        "kmeans_cluster": result["labels"]["K-Means"],
        "birch_cluster": result["labels"]["BIRCH"],
    }, index=data.index)
    shown = ["title", "type", "release_year", "year_added", "rating", "duration", "country", "listed_in"]
    table = view[shown].join(labels_df)
    show_df(table)
    export_cols = REQUIRED_COLUMNS + ["year_added", "month_added", "duration_value", "duration_unit"]
    export = data[export_cols].join(labels_df)
    st.download_button(
        "Download all titles with cluster labels (CSV)",
        export.to_csv(index=False).encode("utf-8"),
        file_name="netflix_clusters.csv",
        mime="text/csv",
    )


# ---------------------------------------------------------------------------
# Sidebar: data source
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown('<div class="side-brand"><span class="logo">🎬</span>CineCluster</div>', unsafe_allow_html=True)
    st.markdown('<span class="muted">Netflix catalogue explorer</span>', unsafe_allow_html=True)
    side_section("Data")
    upload = st.file_uploader("Netflix CSV", type="csv", help="Leave empty to use the CSV saved next to app.py.")

default_path = find_default_csv()
if upload is not None:
    raw, source = read_csv_bytes(upload.getvalue()), upload.name
elif default_path:
    raw = read_csv_path(default_path, os.path.getmtime(default_path))
    source = os.path.basename(default_path)
else:
    render_hero("Upload the Netflix movies and TV shows CSV in the sidebar to begin.")
    st.write("")
    steps = [
        ("01", "Upload", "Drop the Netflix CSV into the sidebar."),
        ("02", "Explore", "Charts, outliers and hypothesis tests on the catalogue."),
        ("03", "Cluster", "Group titles by text with K-Means and BIRCH, then read the strategy."),
    ]
    for col, (num, title, text) in zip(st.columns(3), steps):
        col.markdown(
            f'<div class="step-card"><div class="step-num">STEP {num}</div>'
            f'<div class="step-title">{title}</div><div class="muted">{text}</div></div>',
            unsafe_allow_html=True,
        )
    st.stop()

missing_cols = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
if missing_cols:
    st.error(f"This CSV is missing columns: {', '.join(missing_cols)}. Upload the original Netflix dataset.")
    st.stop()

data = prepare(raw)

# ---------------------------------------------------------------------------
# Sidebar: filters and clustering settings
# ---------------------------------------------------------------------------
with st.sidebar:
    side_section("Filters")
    types = sorted(data["type"].dropna().unique())
    selected_types = st.multiselect("Content type", types, default=types)
    years = data["release_year"].dropna()
    if len(years) and int(years.min()) < int(years.max()):
        lo, hi = int(years.min()), int(years.max())
        year_range = st.slider("Release year", lo, hi, (lo, hi))
    else:
        year_range = (-np.inf, np.inf)
    st.caption("Filters apply to the Overview, Explore and Hypothesis tabs.")

    side_section("Clustering")
    defaults = {"max_features": 5000, "n_components": 100, "auto_k": True, "k_manual": 6}
    params = st.session_state.setdefault("cluster_params", defaults)
    with st.form("cluster_form"):
        max_features = st.slider("Text features (TF-IDF)", 1000, 8000, params["max_features"], step=500)
        n_components = st.slider("SVD components", 20, 150, params["n_components"], step=10)
        auto_k = st.checkbox("Pick the number of clusters automatically", value=params["auto_k"])
        k_manual = st.slider("Number of clusters (when set manually)", 2, 12, params["k_manual"])
        if st.form_submit_button("Run clustering"):
            st.session_state["cluster_params"] = {
                "max_features": max_features, "n_components": n_components,
                "auto_k": auto_k, "k_manual": k_manual,
            }
            params = st.session_state["cluster_params"]

mask = data["type"].isin(selected_types) & data["release_year"].between(*year_range)
view = data[mask]

# ---------------------------------------------------------------------------
# Top navigation bar
# ---------------------------------------------------------------------------
PAGES = [
    ("overview", "📊", "Overview"),
    ("explore", "🔎", "Explore"),
    ("tests", "🧪", "Tests"),
    ("clusters", "🧩", "Clusters"),
    ("similar", "🎯", "Similar"),
    ("insights", "💡", "Insights"),
    ("data", "🗂️", "Data"),
]


def go_to(page_key):
    st.session_state["page"] = page_key


page = st.session_state.setdefault("page", "overview")
if page not in {key for key, _, _ in PAGES}:
    page = "overview"

with st.container(key="topnav"):
    nav_cols = st.columns([2.4] + [1] * len(PAGES))
    nav_cols[0].markdown(
        '<div class="nav-brand"><span class="logo">🎬</span>'
        '<span class="nav-name">Cine<span>Cluster</span></span></div>',
        unsafe_allow_html=True,
    )
    for col, (key, icon, label) in zip(nav_cols[1:], PAGES):
        col.button(
            f"{icon} {label}", key=f"nav_{key}", on_click=go_to, args=(key,),
            type="primary" if page == key else "secondary",
        )

empty_msg = "No titles match the current filters. Add a content type or widen the year range."

# Clustering uses the full catalogue so labels stay stable across filters.
# It only runs on the pages that need it, and the result is cached.
result = None
if page in ("clusters", "similar", "insights", "data") and len(data) >= 50:
    with st.spinner("Building text features and clustering. The first run takes a few seconds."):
        result = run_pipeline(
            tuple(data["processed_text"]),
            params["max_features"], params["n_components"], params["auto_k"], params["k_manual"],
        )
    run_key = tuple(sorted(params.items()))
    if st.session_state.get("toast_key") != run_key:
        st.session_state["toast_key"] = run_key
        st.toast("Clustering is ready", icon="✨")

# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
if page == "overview":
    render_hero("See how the Netflix catalogue sorts itself by story, genre and cast.", source)
    if view.empty:
        st.write("")
        st.info(empty_msg)
    else:
        ticker(view)
        st.write("")
        c1, c2, c3, c4 = st.columns(4)
        stat(c1, f"{len(view):,}", f"titles in view (of {len(data):,})", "🎞️")
        stat(c2, f"{(view['type'] == 'Movie').mean():.0%}", "are movies", "🍿")
        stat(c3, f"{count_items(view['country'], 10_000).size:,}", "countries represented", "🌍")
        ry = view["release_year"].dropna()
        stat(c4, f"{int(ry.min())} to {int(ry.max())}" if len(ry) else "n/a", "release years", "📅")
        st.write("")
        spotlight_row(view)
        st.write("")
        render_overview(view)

elif page == "explore":
    page_header("🔎", "Explore", "Genres, runtime, cast, outliers, and how country and director relate to rating.")
    if view.empty:
        st.info(empty_msg)
    else:
        render_explore(view)

elif page == "tests":
    page_header("🧪", "Hypothesis tests", "Five statistical tests on the catalogue, with plain-language decisions.")
    if view.empty:
        st.info(empty_msg)
    else:
        render_hypotheses(view)

elif page == "clusters":
    page_header("🧩", "Clusters", "Titles grouped by their text with K-Means and BIRCH.")
    if result is None:
        st.warning("Clustering needs at least 50 titles.")
    else:
        render_clusters(data, result)

elif page == "similar":
    page_header("🎯", "Similar titles", "Pick a title and find the ones with the closest text profile.")
    if result is None:
        st.warning("Clustering needs at least 50 titles.")
    else:
        render_similar(data, result)

elif page == "insights":
    page_header("💡", "Insights and strategy", "Key findings, a strategy for each cluster, and the conclusion.")
    render_insights(data, result)

elif page == "data":
    page_header("🗂️", "Data", "Browse the titles with their cluster labels and download them.")
    if result is None:
        st.warning("Clustering needs at least 50 titles.")
    elif view.empty:
        st.info(empty_msg)
    else:
        render_data(view, data, result)

st.markdown(
    f'<div class="footer">CineCluster · {html.escape(source)} · TF-IDF and Truncated SVD · '
    "K-Means and BIRCH · Built with Streamlit</div>",
    unsafe_allow_html=True,
)
