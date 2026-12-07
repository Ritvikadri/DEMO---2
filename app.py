"""CineCluster: Streamlit front end for the Netflix movies and TV shows clustering project."""

import io
import os
import re

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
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
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=DM+Sans:wght@400;500;700&display=swap');

    .stApp, .stApp p, .stApp label, .stApp button, .stApp input, .stApp textarea,
    .stApp [data-baseweb="tab"], .stApp [data-testid="stMarkdownContainer"] {{
        font-family: 'DM Sans', system-ui, sans-serif;
    }}
    .stApp h1, .stApp h2, .stApp h3, .stApp h4, .hero-title, .stat-value {{
        font-family: 'Bricolage Grotesque', 'DM Sans', system-ui, sans-serif;
        letter-spacing: -0.02em;
    }}
    .block-container {{ max-width: 1280px; padding-top: 2.4rem; padding-bottom: 4rem; }}

    .hero-title {{ font-size: 3.4rem; font-weight: 700; line-height: 1.05; margin: 0; color: {TEXT}; }}
    .hero-sub {{ color: {MUTED}; font-size: 1.1rem; margin: 0.5rem 0 0 0; max-width: 46rem; }}
    .hero-bar {{ width: 56px; height: 4px; background: {CRIMSON}; border-radius: 2px; margin: 1rem 0 0.2rem 0; }}

    .stat {{ border-left: 3px solid {CRIMSON}; padding: 0.1rem 0 0.1rem 0.9rem; }}
    .stat-value {{ font-size: 1.9rem; font-weight: 700; color: {TEXT}; line-height: 1.15; }}
    .stat-label {{ color: {MUTED}; font-size: 0.9rem; }}

    .chip {{ display: inline-block; padding: 2px 11px; margin: 3px 6px 3px 0; border-radius: 999px;
             background: rgba(214,52,71,0.16); color: #F4BDC4; font-size: 0.85rem; }}
    .chip.alt {{ background: rgba(79,179,191,0.16); color: #B5E4E9; }}

    .badge {{ display: inline-block; padding: 4px 12px; border-radius: 6px; font-weight: 700; font-size: 0.9rem; }}
    .badge.reject {{ background: rgba(214,52,71,0.2); color: #F4BDC4; }}
    .badge.keep {{ background: rgba(163,155,163,0.18); color: {TEXT}; }}

    .stTabs [data-baseweb="tab-list"] {{ gap: 1.4rem; }}
    .stTabs [data-baseweb="tab"] {{ padding-left: 0; padding-right: 0; font-weight: 500; }}
    [data-testid="stSidebar"] {{ border-right: 1px solid {GRID}; }}
    .side-brand {{ font-family: 'Bricolage Grotesque', sans-serif; font-size: 1.5rem; font-weight: 700; }}
    .muted {{ color: {MUTED}; }}
    </style>
    """,
    unsafe_allow_html=True,
)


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


def stat(col, value, label):
    col.markdown(
        f'<div class="stat"><div class="stat-value">{value}</div>'
        f'<div class="stat-label">{label}</div></div>',
        unsafe_allow_html=True,
    )


def chips(items, alt=False):
    cls = "chip alt" if alt else "chip"
    return "".join(f'<span class="{cls}">{i}</span>' for i in items)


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
        hoverlabel=dict(font_family="DM Sans, sans-serif"),
    )
    if title:
        fig.update_layout(title=dict(text=title, x=0, font=dict(size=16, color=TEXT)))
    fig.update_xaxes(gridcolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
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
        chi2, p, _, _ = chi2_contingency(table)
        r.update(stat=chi2, p=p)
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
    genres_tab, runtime_tab, people_tab, quality_tab = st.tabs(
        ["Genres", "Runtime and release", "Cast and directors", "Data quality"]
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


def render_hypotheses(view):
    alpha = st.select_slider("Significance level", options=[0.01, 0.05, 0.10], value=0.05)
    st.caption("Tests run on the titles that match your sidebar filters.")
    for r in hypothesis_tests(view):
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


def render_clusters(data, result):
    X, Xr, features = result["X"], result["Xr"], result["features"]
    scores = result["scores"]
    winner = max(scores, key=lambda m: -np.inf if np.isnan(scores[m]["silhouette"]) else scores[m]["silhouette"])

    c1, c2, c3, c4 = st.columns(4)
    stat(c1, result["k"], "clusters")
    stat(c2, f"{scores['K-Means']['silhouette']:.3f}", "K-Means silhouette")
    stat(c3, f"{result['variance']:.0%}", "text variance kept by SVD")
    stat(c4, winner, "scores higher on silhouette")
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


def render_similar(data, result):
    Xr = result["Xr"]
    st.markdown("Pick a title and see which others have the closest text profile.")
    left, right = st.columns([3, 1])
    labels = data["label"].tolist()
    choice = left.selectbox("Title", options=list(range(len(data))), format_func=lambda i: labels[i])
    top_n = right.slider("Results", 3, 20, 8)
    same_type = st.checkbox("Only show the same type (Movie or TV Show)")

    row = data.iloc[choice]
    with st.container(border=True):
        st.markdown(f"**{row['title']}**")
        st.markdown(chips([g for g in row["listed_in"].split(", ") if g], alt=True), unsafe_allow_html=True)
        st.write(row["description"])
        st.caption(
            f"K-Means cluster {result['labels']['K-Means'][choice]}, "
            f"BIRCH cluster {result['labels']['BIRCH'][choice]}"
        )

    similarity = Xr @ Xr[choice]
    similarity[choice] = -np.inf
    if same_type:
        similarity[(data["type"] != row["type"]).to_numpy()] = -np.inf
    nearest = np.argsort(similarity)[::-1][:top_n]
    out = data.loc[nearest, ["title", "type", "release_year", "listed_in"]].copy()
    out["similarity"] = similarity[nearest]
    out["release_year"] = out["release_year"].astype("Int64")
    out.columns = ["Title", "Type", "Released", "Genres", "Similarity"]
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
    st.markdown('<div class="side-brand">CineCluster</div>', unsafe_allow_html=True)
    st.markdown('<span class="muted">Netflix catalogue explorer</span>', unsafe_allow_html=True)
    st.write("")
    upload = st.file_uploader("Netflix CSV", type="csv", help="Leave empty to use the CSV saved next to app.py.")

default_path = find_default_csv()
if upload is not None:
    raw, source = read_csv_bytes(upload.getvalue()), upload.name
elif default_path:
    raw = read_csv_path(default_path, os.path.getmtime(default_path))
    source = os.path.basename(default_path)
else:
    st.markdown(
        '<div class="hero-title">CineCluster</div><div class="hero-bar"></div>'
        '<p class="hero-sub">Upload the Netflix movies and TV shows CSV in the sidebar to begin.</p>',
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
    st.markdown("#### Filters")
    types = sorted(data["type"].dropna().unique())
    selected_types = st.multiselect("Content type", types, default=types)
    years = data["release_year"].dropna()
    if len(years) and int(years.min()) < int(years.max()):
        lo, hi = int(years.min()), int(years.max())
        year_range = st.slider("Release year", lo, hi, (lo, hi))
    else:
        year_range = (-np.inf, np.inf)
    st.caption("Filters apply to the Overview, Explore and Hypothesis tabs.")

    st.markdown("#### Clustering")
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
# Header
# ---------------------------------------------------------------------------
st.markdown(
    '<div class="hero-title">CineCluster</div><div class="hero-bar"></div>'
    '<p class="hero-sub">See how the Netflix catalogue sorts itself by story, genre and cast.</p>',
    unsafe_allow_html=True,
)
st.write("")

c1, c2, c3, c4 = st.columns(4)
if view.empty:
    stat(c1, "0", f"titles in view (of {len(data):,})")
else:
    stat(c1, f"{len(view):,}", f"titles in view (of {len(data):,})")
    stat(c2, f"{(view['type'] == 'Movie').mean():.0%}", "are movies")
    stat(c3, f"{count_items(view['country'], 10_000).size:,}", "countries represented")
    ry = view["release_year"].dropna()
    stat(c4, f"{int(ry.min())} to {int(ry.max())}" if len(ry) else "n/a", "release years")
st.write("")

empty_msg = "No titles match the current filters. Add a content type or widen the year range."

overview_tab, explore_tab, tests_tab, clusters_tab, similar_tab, data_tab = st.tabs(
    ["Overview", "Explore", "Hypothesis tests", "Clusters", "Similar titles", "Data"]
)

with overview_tab:
    if view.empty:
        st.info(empty_msg)
    else:
        render_overview(view)

with explore_tab:
    if view.empty:
        st.info(empty_msg)
    else:
        render_explore(view)

with tests_tab:
    if view.empty:
        st.info(empty_msg)
    else:
        render_hypotheses(view)

# Clustering always uses the full catalogue so cluster labels stay stable across filters
result = None
if len(data) < 50:
    st.session_state["cluster_error"] = "Clustering needs at least 50 titles."
else:
    with clusters_tab:
        with st.spinner("Building text features and clustering. The first run takes a few seconds."):
            result = run_pipeline(
                tuple(data["processed_text"]),
                params["max_features"], params["n_components"], params["auto_k"], params["k_manual"],
            )

with clusters_tab:
    if result is None:
        st.warning("Clustering needs at least 50 titles.")
    else:
        render_clusters(data, result)

with similar_tab:
    if result is None:
        st.warning("Clustering needs at least 50 titles.")
    else:
        render_similar(data, result)

with data_tab:
    if result is None:
        st.warning("Clustering needs at least 50 titles.")
    elif view.empty:
        st.info(empty_msg)
    else:
        render_data(view, data, result)

st.caption(f"Source file: {source}")
