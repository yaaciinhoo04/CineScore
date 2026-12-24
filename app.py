from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.impute import SimpleImputer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from i18n import AR_GENRES, FR_GENRES, T

ROOT = Path(__file__).parent
AUTHOR = "Yacine Belasri"
st.set_page_config(page_title=f"CineScore · {AUTHOR}", layout="wide")

# Keep inputs when the language changes
defaults = {"lang": "English", "director": None, "genres": [], "year": 2015,
            "runtime": 110, "budget": 30_000_000, "film": None}
for k, v in defaults.items():
    st.session_state[k] = st.session_state.get(k, v)
st.session_state.setdefault("history", [])
LANG = ["English", "Français", "العربية"].index(st.session_state.lang)


def t(key):
    return T[key][LANG]


def g_name(g):
    return [g, FR_GENRES.get(g, g), AR_GENRES.get(g, g)][LANG]


st.markdown(f"<style>{(ROOT / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
if LANG == 2:
    st.markdown("<style>.stApp{direction:rtl;text-align:right}.stApp input{text-align:right}</style>", unsafe_allow_html=True)


def html(s):
    st.markdown(s, unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def load():
    df = pd.read_csv(ROOT / "films_clean.csv")
    reco = pd.read_csv(ROOT / "films_reco.csv").fillna("")
    if len(df) != len(reco):
        raise ValueError("films_clean.csv and films_reco.csv do not match: run both notebook cells again.")
    df["genres"] = df["genres"].fillna("")
    dummies = df["genres"].str.get_dummies()
    X = pd.concat([df[["budget", "runtime", "year", "director"]], dummies], axis=1)
    X_train, _, y_train, _ = train_test_split(X, df["vote_average"], test_size=0.2, random_state=42)
    prep = ColumnTransformer([
        ("num", SimpleImputer(strategy="median"), ["budget", "runtime", "year"]),
        ("dir", OneHotEncoder(min_frequency=3, handle_unknown="infrequent_if_exist"), ["director"]),
    ], remainder="passthrough")
    model = Pipeline([("prep", prep), ("rf", RandomForestRegressor(
        n_estimators=300, min_samples_leaf=2, random_state=42))]).fit(X_train, y_train)
    vectors = CountVectorizer(max_features=5000, stop_words="english").fit_transform(reco["tags"])
    return df, reco, dummies, list(X.columns), model, vectors


with st.container(key="topbar"):
    a, b = st.columns([3, 2])
    a.markdown(f"<div class='logo'>Cine<b>Score</b><small>{AUTHOR}</small></div>", unsafe_allow_html=True)
    b.radio("Language", ["English", "Français", "العربية"], key="lang", horizontal=True,
            label_visibility="collapsed", format_func=lambda x: {"English": "🇬🇧 English", "Français": "🇫🇷 Français"}.get(x, "🇩🇿 العربية"))

html(f"<section class='hero'><span class='eyebrow'>{t('brand')}</span><h1>{t('hero')}</h1><p>{t('intro')}</p>"
     f"<div class='sign'><i>YB</i><div><small>{t('by')}</small><strong>{AUTHOR}</strong><small>{t('project')}</small></div></div></section>")

try:
    with st.spinner(t("loading")):
        df, reco, dummies, columns, model, vectors = load()
except FileNotFoundError:
    st.error(t("missing"))
    st.stop()


def card(i, why):
    year = "" if pd.isna(df.at[i, "year"]) else int(df.at[i, "year"])
    genres = ", ".join(g_name(g) for g in df.at[i, "genres"].split("|") if g)
    html(f"<div class='card'><h4>{escape(str(reco.at[i, 'title']))}</h4><span class='gold'>★ {df.at[i, 'vote_average']:.1f}</span> "
         f"<small>{t('real')} · {year}<br>{escape(str(df.at[i, 'director']))}<br>{genres}</small><em>{escape(why)}</em></div>")


def reason(i, genres, director):
    out = [t("same")] if director and df.at[i, "director"] == director else []
    common = [g_name(g) for g in df.at[i, "genres"].split("|") if g in genres]
    if common:
        out.append(f"{t('common')}: " + ", ".join(common))
    return " · ".join(out) or t("story")


def cards(ids, genres, director, prefix):
    for col, i in zip(st.columns(len(ids) or 1), ids):
        with col:
            card(i, reason(i, genres, director))
            st.button(t("more"), key=f"{prefix}{i}", on_click=st.session_state.update,
                      kwargs={"film": int(i)}, width="stretch")


st.header(t("predict_h"))
left, right = st.columns([1, 1], gap="large")
with left:
    st.selectbox(t("director"), sorted(df["director"].dropna().unique()), key="director", placeholder=t("optional"))
    st.multiselect(t("genres"), list(dummies.columns), key="genres", format_func=g_name, placeholder=t("choose"))
    c1, c2 = st.columns(2)
    c1.number_input(t("year"), 1930, 2030, key="year")
    c2.number_input(t("runtime"), 40, 300, key="runtime")
    st.number_input(t("budget"), 0, 500_000_000, step=1_000_000, key="budget")
    clicked = st.button(t("btn"), type="primary", width="stretch")

s = st.session_state
with right:
    if clicked and not s.genres:
        st.error(t("need"))
    elif clicked:
        with st.spinner(t("loading")):
            row = dict.fromkeys(columns, 0)
            row.update(budget=s.budget or float("nan"), runtime=s.runtime, year=s.year, director=s.director or "Unknown")
            row.update({g: 1 for g in s.genres})
            note = float(model.predict(pd.DataFrame([row])[columns])[0])
        s.result = {"note": note, "genres": list(s.genres), "director": s.director, "year": s.year}
        s.history = [s.result] + s.history[:9]
    if "result" in s:
        n = s.result["note"]
        level = "l4" if n >= 7.5 else "l3" if n >= 7 else "l2" if n >= 6.3 else "l1" if n >= 5.5 else "l0"
        html(f"<div class='result'><svg viewBox='0 0 120 120' role='img' aria-label='{n:.1f} / 10'><circle cx='60' cy='60' r='52' class='track'/>"
             f"<circle cx='60' cy='60' r='52' class='ring' pathLength='10' style='--v:{10 - n}'/>"
             f"<text x='60' y='66'>{n:.1f}</text><text x='60' y='86' class='of'>/ 10</text></svg>"
             f"<h3>{t(level)}</h3><p>{t('mean')}</p><small>{t('by')} {AUTHOR}</small></div>")

st.header(t("rec_h"))
if "result" in s:
    r = s.result
    wanted = [g for g in r["genres"] if g in dummies]
    shared = dummies[wanted].sum(axis=1)
    score = (shared / (dummies.sum(axis=1) + len(wanted) - shared)
             + 0.5 * (df["director"] == r["director"])
             - (df["year"] - r["year"]).abs().fillna(50) / 200)
    st.caption(t("close"))
    cards(score.nlargest(4).index, r["genres"], r["director"], "p")

st.subheader(t("explore"))
st.selectbox(t("search"), reco.index, key="film", format_func=lambda i: reco.at[i, "title"], placeholder=t("search"))
if s.film is not None:
    sim = cosine_similarity(vectors[s.film], vectors)[0]
    ids = [i for i in sim.argsort()[::-1] if i != s.film][:4]
    cards(ids, df.at[s.film, "genres"].split("|"), df.at[s.film, "director"], "f")

if s.history:
    st.header(t("history"))
    st.dataframe(pd.DataFrame([{t("real").replace("TMDB", "AI"): round(h["note"], 1), t("genres"): ", ".join(map(g_name, h["genres"])),
                  t("director"): h["director"] or "-", t("year"): h["year"]} for h in s.history]), hide_index=True, width="stretch")

st.header(t("stats"))
m1, m2, m3 = st.columns(3)
m1.metric(t("films"), f"{len(df):,}")
m2.metric(t("avg"), f"{df['vote_average'].mean():.2f}")
m3.metric(t("dirs"), f"{df['director'].nunique():,}")
c1, c2 = st.columns(2)
c1.subheader(t("dist"))
dist = df["vote_average"].round().astype(int).value_counts().sort_index()
c1.bar_chart(dist, color="#F5B942")
c2.subheader(t("bygenre"))
by = pd.Series({g_name(g): df.loc[dummies[g] == 1, "vote_average"].mean() for g in dummies})
c2.bar_chart(by, color="#F5B942", horizontal=True)

st.header(t("about"))
html(f"<div class='card'><p>{t('how')}</p><h4>{t('mae')}</h4>"
     f"<span>{t('base')} · 0.666</span><div class='bar' style='width:100%'></div>"
     f"<span>Random Forest · 0.517</span><div class='bar best' style='width:{0.517 / 0.666:.0%}'></div><p>{t('r2')}</p></div>")

html(f"<footer><i>YB</i><small>{t('by')}</small><h2>{AUTHOR}</h2><p>{t('made')}</p><small>{t('project')}</small></footer>")
