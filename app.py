"""CineScore, film rating and recommendation, by Yacine Belasri. Streamlit interface."""
import base64
import csv
import io
import json
from html import escape

import pandas as pd
import streamlit as st

import ml
from components import LANGS, Text, bdi, film_card, icon, num, poster, ring, tree_spread
from posters import api_key, poster_urls

AUTHOR = "Yacine Belasri"
VIEWS = ["home", "studio", "explore", "stats", "history", "about"]
LANG_NAMES = {"en": "EN", "fr": "FR", "ar": "ع"}

st.set_page_config(page_title=f"CineScore · {AUTHOR}", page_icon=str(ml.ROOT / "favicon.png"), layout="wide")
s = st.session_state

# ---------- state (reassigning keeps widget values when a view is hidden) ----------
first = "lang" not in s
defaults = {"lang": "en", "view": "home", "director": None, "genres": [], "year": 2015,
            "runtime": 110, "budget": 30_000_000, "film": None, "g_filter": "all",
            "sort": "sort_r", "shown": 10, "genre_order": "by_rating"}
for k, v in defaults.items():
    s[k] = s.get(k, v)
s.setdefault("history", [])
s.setdefault("runs", 0)
if first:  # shareable links: ?lang=ar&view=studio (allow-listed values only)
    if st.query_params.get("lang") in LANGS:
        s.lang = st.query_params["lang"]
    if st.query_params.get("view") in VIEWS:
        s.view = st.query_params["view"]
t = Text(s.lang)


def go(view, **state):
    s.view = view
    s.update(state)


def pick(film):
    go("explore", film=film)


# ---------- styles ----------
css = (ml.ROOT / "style.css").read_text(encoding="utf-8")
if s.lang == "ar":
    css += (ml.ROOT / "rtl.css").read_text(encoding="utf-8")
images = "".join(f'--img-{m}:url("data:image/webp;base64,{base64.b64encode((ml.ROOT / f"bg-{m}.webp").read_bytes()).decode()}");'
                 for m in ("dark", "light"))
st.html(f"<style>:root{{{images}}}{css}</style>")

# day / night switch: runs in the browser, so the page does not reload
with st.container(key="themejs"):
    options = json.dumps({"label": t("theme"), "rtl": s.lang == "ar"})
    script = (ml.ROOT / "theme.js").read_text(encoding="utf-8").replace("OPTIONS", options)
    st.html(f"<script>{script}</script>", unsafe_allow_javascript=True)

# ---------- header ----------
with st.container(key="topbar"):
    with st.container(key="brandrow", horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
        st.html(f'<div class="logo" dir="ltr">{icon("mark", "mark")}<span><span>Cine<b>Score</b></span><small>by {AUTHOR}</small></span></div>', width="content")
        st.radio(t("nav_label"), VIEWS, key="view", horizontal=True, label_visibility="collapsed",
                 format_func=lambda v: t(f"nav_{v}"), width="content")
        st.radio(t("lang_label"), LANGS, key="lang", horizontal=True, label_visibility="collapsed",
                 format_func=LANG_NAMES.get, width="content")
st.query_params.update(lang=s.lang, view=s.view)


# ---------- data ----------
@st.cache_resource(show_spinner=False)
def load():
    df, reco, dummies, columns, model, vectors = ml.load()
    ids = pd.read_csv(ml.ROOT / "film_ids.csv")
    if len(ids) != len(reco) or not (ids["title"].fillna("").values == reco["title"].values).all():
        ids = None  # ids out of step with the data: show title cards, never a wrong poster
    films = [{"i": i, "id": i if ids is None else int(ids.at[i, "tmdb_id"]),
              "real_id": ids is not None,
              "title": str(reco.at[i, "title"]), "director": str(df.at[i, "director"]),
              "year": "" if pd.isna(df.at[i, "year"]) else int(df.at[i, "year"]),
              "rating": float(df.at[i, "vote_average"]),
              "votes": 0 if ids is None else int(ids.at[i, "vote_count"]),
              "genres": [g for g in df.at[i, "genres"].split("|") if g]} for i in range(len(df))]
    return df, dummies, columns, model, vectors, films, ml.evaluate(df, model)


loader = st.empty()
loader.html(f'<div class="loader" role="status">{icon("mark", "mark")}<p>{t("loading")}</p></div>')
try:
    df, dummies, columns, model, vectors, films, scores = load()
except FileNotFoundError:
    loader.empty()
    st.error(t("missing"))
    st.stop()
loader.empty()

AVG = float(df["vote_average"].mean())
LAST_YEAR = int(df["year"].max())
TOP = sorted((f for f in films if f["votes"] >= 1000), key=lambda f: (-f["rating"], -f["votes"])) or films


def urls_for(ids):
    real = [films[i]["id"] for i in ids if films[i]["real_id"]]
    found = poster_urls(real)
    return {i: found.get(films[i]["id"]) for i in ids}


def heading(title, sub="", level=2):
    st.html(f'<header class="head"><h{level}>{escape(title)}</h{level}><p>{escape(sub)}</p></header>')


def grid(items, key, per_row=4):
    """items: list of (index, explanation, similarity or None)."""
    urls = urls_for([i for i, _, _ in items])
    with st.container(key=f"grid_{key}", horizontal=True, gap="medium"):
        for n, (i, why, match) in enumerate(items):
            with st.container(key=f"cell_{key}_{i}", width=250):
                st.html(film_card(t, films[i], urls[i], why, match, n % per_row))
                st.button(t("more"), key=f"{key}{i}", on_click=pick, args=(i,), width="stretch")


def reason(i, genres, director):
    out = [t("same")] if director and films[i]["director"] == director else []
    common = [t.genre(g) for g in films[i]["genres"] if g in genres]
    if common:
        out.append(f"{t('common')}: " + ("، " if s.lang == "ar" else ", ").join(common))
    return " · ".join(out) or t("story")


# ---------- views ----------
def home():
    wall = [f["i"] for f in TOP[:5]]
    urls = urls_for(wall)
    with st.container(key="hero"):
        left, right = st.columns([6, 5], vertical_alignment="center", gap="large")
        with left:
            st.html(f'<div class="hero-copy"><h1>{t("hero")}</h1><p>{t("intro")}</p></div>')
            with st.container(horizontal=True, key="ctas"):
                st.button(t("cta"), type="primary", on_click=go, args=("studio",))
                st.button(t("cta2"), on_click=go, args=("explore",))
            st.html(f'<p class="byline">{t("by")} <strong><bdi>{AUTHOR}</bdi></strong></p>')
        with right:
            fan = "".join(
                f'<figure style="--k:{k - 2}">{poster(films[i], urls[i])}'
                f'<figcaption>{icon("star")}{num(f"{films[i]["rating"]:.1f}")}</figcaption></figure>'
                for k, i in enumerate(wall))
            st.html(f'<div class="fan" dir="ltr">{fan}</div><p class="fan-note">{t("wall")} · TMDB</p>')

    n = f"{len(df):,}"
    facts = [(n, t("films")), (f"{AVG:.2f}", t("avg")), (f"{df['director'].nunique():,}", t("dirs")),
             (f"{scores['mae']:.3f}", t("mae"))]
    st.html('<dl class="facts">' + "".join(f"<div><dd>{num(v)}</dd><dt>{k}</dt></div>" for v, k in facts) + "</dl>")
    heading(t("how_h"))
    steps = [("s1", t("s1p")), ("s2", t("s2p", n=num(f"{scores['train']:,}"))), ("s3", t("s3p"))]
    st.html('<ol class="steps">' + "".join(
        f'<li style="--d:{i * 90}ms"><i>{i + 1}</i><h3>{t(k)}</h3><p>{p}</p></li>' for i, (k, p) in enumerate(steps)) + "</ol>")


def run_prediction():
    if not s.genres:
        return
    note, trees = ml.predict(model, columns, s.genres, s.director, s.year, s.runtime, s.budget)
    s.runs += 1
    s.result = {"note": note, "trees": trees, "genres": list(s.genres), "director": s.director,
                "year": s.year, "runtime": s.runtime, "budget": s.budget, "run": s.runs}
    s.history = [s.result] + s.history[:9]


def studio():
    heading(t("predict_h"), t("studio_p"), 1)
    left, right = st.columns([5, 6], gap="large")
    with left:
        with st.container(border=True, key="in_director"):
            st.html(f"<h3>{t('c_director')}</h3>")
            st.selectbox(t("director"), sorted(df["director"].dropna().unique()), key="director",
                         placeholder=t("optional"), label_visibility="collapsed")
            if s.director:
                seen = scores["director_train"].get(s.director, 0)
                st.caption(t("dir_known", n=seen) if seen >= 3 else t("dir_rare"))
        with st.container(border=True, key="in_genres"):
            st.html(f"<h3>{t('c_genres')}</h3>")
            st.pills(t("genres"), list(dummies.columns), selection_mode="multi", key="genres",
                     format_func=t.genre, label_visibility="collapsed")
        with st.container(border=True, key="in_prod"):
            st.html(f"<h3>{t('c_prod')}</h3>")
            c1, c2 = st.columns(2)
            c1.number_input(t("year"), 1930, 2030, key="year")
            c2.number_input(t("runtime"), 40, 300, key="runtime")
            st.number_input(t("budget"), 0, 500_000_000, step=1_000_000, key="budget")
            st.caption(t("budget_v", v=f"\u2066\\${s.budget:,}\u2069") if s.budget else t("budget_u"))
            if s.year > LAST_YEAR:
                st.caption(t("future", y=LAST_YEAR))
        clicked = st.button(t("btn"), type="primary", width="stretch", key="predict", on_click=run_prediction)

    with right:
        if clicked and not s.genres:
            st.error(t("need"))
        r = s.get("result")
        if not r:
            st.html(f'<div class="panel empty"><div class="ghost"></div><h3>{t("empty_h")}</h3><p>{t("empty_p")}</p></div>')
        else:
            n = r["note"]
            stale = any(r[k] != (list(s[k]) if k == "genres" else s[k])
                        for k in ("genres", "director", "year", "runtime", "budget"))
            chips = "".join(f"<li>{escape(t.genre(g))}</li>" for g in r["genres"])
            summary = f"{bdi(r['director'])} · " if r["director"] else ""
            st.html(
                f'<div class="panel result {t.level(n)}"><p class="ai">{t("ai")}</p>{ring(n, t("ai"), run=r["run"])}'
                f'<h3 class="verdict">{t(t.level(n))}</h3>'
                f'<p class="delta">{t("vs_avg", d=num(f"{n - AVG:+.1f}"), a=num(f"{AVG:.1f}"))}</p>'
                f'<p class="what">{summary}{num(r["year"])}</p><ul class="chips">{chips}</ul>'
                f'<p class="explain">{t("mean", mae=num(f"{scores["mae"]:.3f}"))}</p>'
                f'<p class="warn">{t("not_tmdb")}</p>{tree_spread(t, r["trees"], n)}</div>')
            if stale:
                st.info(t("stale"))

    heading(t("rec_h"), t("close") if s.get("result") else t("rec_empty"))
    r = s.get("result")
    if r:
        ids = ml.closest(df, dummies, r["genres"], r["director"], r["year"])
        grid([(i, reason(i, r["genres"], r["director"]), None) for i in ids], "p")


def explore():
    heading(t("explore"), t("explore_p"), 1)
    st.selectbox(t("search"), range(len(films)), key="film", placeholder=t("search"), label_visibility="collapsed",
                 format_func=lambda i: f"{films[i]['title']} ({films[i]['year']})")
    if s.film is not None:
        f = films[s.film]
        url = urls_for([s.film])[s.film]
        chips = "".join(f"<li>{escape(t.genre(g))}</li>" for g in f["genres"])
        votes = f'<span>{t("votes", n=num(f"{f["votes"]:,}"))}</span>' if f["votes"] else ""
        st.html(f'<div class="spotlight">{poster(f, url)}<div><p class="ai">{t("selected")}</p>'
                f'<h2 dir="auto">{escape(f["title"])}</h2><p class="meta">{votes}<span>{num(f["year"])}</span></p>'
                f'<p class="dir">{t("director")}: {bdi(f["director"])}</p><ul class="chips">{chips}</ul></div>'
                f'<div class="real">{ring(f["rating"], t("real"), "small", s.film)}<p>{t("real")}</p></div></div>')
        st.button(t("clear_film"), on_click=s.update, kwargs={"film": None})
        heading(t("similar_h"))
        grid([(i, reason(i, f["genres"], f["director"]), sim) for i, sim in ml.similar(vectors, s.film, 8)], "f")
        return
    c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
    c1.selectbox(t("filter"), ["all"] + list(dummies.columns), key="g_filter",
                 format_func=lambda g: t("all") if g == "all" else t.genre(g), on_change=s.update, kwargs={"shown": 10})
    c2.radio(t("sort"), ["sort_r", "sort_v", "sort_y"], key="sort", format_func=t, horizontal=True)
    pool = [f for f in films if (s.g_filter == "all" or s.g_filter in f["genres"])]
    keys = {"sort_r": lambda f: (-(f["votes"] >= 300), -f["rating"], -f["votes"]),
            "sort_v": lambda f: -f["votes"], "sort_y": lambda f: (-(f["year"] or 0), -f["votes"])}
    pool.sort(key=keys[s.sort])
    grid([(f["i"], "", None) for f in pool[:s.shown]], "b", 5)
    if s.shown < len(pool):
        st.button(t("load_more"), on_click=s.update, kwargs={"shown": s.shown + 10}, key="loadmore")


def bars(rows, lo=0.0, hi=10.0):
    """rows: (label, value, note). Horizontal bars; mirrors itself in Arabic."""
    return '<ul class="bars">' + "".join(
        f'<li title="{escape(label)} · {value:.2f} · {escape(note)}"><span class="lab">{bdi(label)}</span>'
        f'<span class="trk"><i style="--w:{max(0.02, (value - lo) / (hi - lo)):.3f};--d:{k * 30}ms"></i></span>'
        f'<span class="val">{num(f"{value:.2f}")}</span><small>{escape(note)}</small></li>'
        for k, (label, value, note) in enumerate(rows)) + "</ul>"


def columns_chart(rows):
    """rows: (label, height value, tooltip)."""
    top = max(v for _, v, _ in rows) or 1
    return '<div class="cols" dir="ltr">' + "".join(
        f'<div title="{escape(tip)}" tabindex="0" aria-label="{escape(tip)}"><b>{v:,.0f}</b>'
        f'<i style="--h:{v / top:.3f};--d:{k * 40}ms"></i><span>{escape(label)}</span></div>'
        for k, (label, v, tip) in enumerate(rows)) + "</div>"


def stats():
    heading(t("stats"), t("stats_p"), 1)
    years = f"{int(df['year'].min())}–{LAST_YEAR}"
    facts = [(f"{len(df):,}", t("films")), (f"{AVG:.2f}", t("avg")),
             (f"{df['director'].nunique():,}", t("dirs")), (years, t("span"))]
    st.html('<dl class="facts">' + "".join(f"<div><dd>{num(v)}</dd><dt>{k}</dt></div>" for v, k in facts) + "</dl>")

    with st.container(border=True, key="ch_dist"):
        heading(t("dist"), t("dist_p"), 3)
        half = (df["vote_average"] * 2).astype(int).value_counts().sort_index()
        full = range(int(half.index.min()), int(half.index.max()) + 1)
        st.html(columns_chart([(f"{k / 2:g}", int(half.get(k, 0)),
                                f"{k / 2:.1f}–{k / 2 + .4:.1f} · " + t("n_films", n=f"{int(half.get(k, 0)):,}")) for k in full]))

    left, right = st.columns([6, 5], gap="medium")
    with left, st.container(border=True, key="ch_genre"):
        heading(t("bygenre"), t("genre_p"), 3)
        st.radio(t("sort"), ["by_rating", "by_count"], key="genre_order", format_func=t, horizontal=True,
                 label_visibility="collapsed")
        rows = [(t.genre(g), float(df.loc[dummies[g] == 1, "vote_average"].mean()), int(dummies[g].sum()))
                for g in dummies]
        rows.sort(key=lambda r: -r[1 if s.genre_order == "by_rating" else 2])
        st.html(bars([(a, b, t("n_films", n=f"{c:,}")) for a, b, c in rows]))
    with right:
        with st.container(border=True, key="ch_dec"):
            heading(t("decade"), t("decade_p"), 3)
            dec = df.groupby((df["year"] // 10 * 10).astype(int))["vote_average"].agg(["mean", "count"])
            dec = dec[dec["count"] >= 10]
            st.html(bars([(f"{d}", float(r["mean"]), t("n_films", n=f"{int(r['count']):,}")) for d, r in dec.iterrows()]))
        with st.container(border=True, key="ch_dirs"):
            heading(t("topdirs"), "", 3)
            d = df[df["director"] != "Unknown"].groupby("director")["vote_average"].agg(["mean", "count"])
            d = d[d["count"] >= 5].nlargest(8, "mean")
            st.html(bars([(name, float(r["mean"]), t("n_films", n=int(r["count"]))) for name, r in d.iterrows()]))


def reuse(k):
    h = s.history[k]
    go("studio", genres=list(h["genres"]), director=h["director"], year=h["year"],
       runtime=h["runtime"], budget=h["budget"], result=h)


def history():
    heading(t("history"), t("history_p"), 1)
    if not s.history:
        st.html(f'<div class="panel empty"><div class="ghost"></div><h3>{t("history_empty")}</h3></div>')
        st.button(t("cta"), type="primary", on_click=go, args=("studio",))
        return
    for k, h in enumerate(s.history):
        with st.container(border=True, key=f"hist_{k}", horizontal=True, vertical_alignment="center"):
            chips = "".join(f"<li>{escape(t.genre(g))}</li>" for g in h["genres"])
            st.html(f'<div class="hrow">{ring(h["note"], t("ai"), "mini", h["run"])}<div>'
                    f'<h4>{t(t.level(h["note"]))} · <span>{t("ai")}</span></h4>'
                    f'<p>{bdi(h["director"] or "-")} · {num(h["year"])} · {num(h["runtime"])} min</p>'
                    f'<ul class="chips">{chips}</ul></div></div>')
            st.button(t("reuse"), key=f"reuse{k}", on_click=reuse, args=(k,))
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["ai_predicted_rating", "genres", "director", "year", "runtime", "budget_usd"])
    for h in s.history:
        w.writerow([round(h["note"], 2), "|".join(h["genres"]), h["director"] or "", h["year"], h["runtime"], h["budget"]])
    with st.container(horizontal=True, key="hist_actions"):
        st.download_button(t("download"), out.getvalue().encode("utf-8-sig"), "cinescore_history.csv", "text/csv")
        st.button(t("clear"), on_click=lambda: (s.update(history=[]), s.pop("result", None)))


def scatter():
    lo, hi = 3, 9
    def pos(v): return (min(max(v, lo), hi) - lo) / (hi - lo) * 100
    dots = "".join(f'<i style="left:{pos(a):.1f}%;bottom:{pos(p):.1f}%" title="{a:.1f} → {p:.1f}"></i>'
                   for a, p in zip(scores["actual"], scores["pred"]))
    ticks = "".join(f"<span>{v}</span>" for v in range(lo, hi + 1))
    return (f'<div class="scatter" dir="ltr" role="img" aria-label="{escape(t("scatter"))}">'
            f'<p class="yt">{t("y_pred")}</p><div class="ys">{ticks}</div><div class="plot">{dots}</div>'
            f'<div class="xs">{ticks}</div><p class="xt">{t("x_real")}</p></div>')


def about():
    heading(t("about"), t("about_p"), 1)
    st.html(f'<p class="lead">{t("how")}</p>')
    steps = [("p1", t("p1p")), ("p2", t("p2p")),
             ("p3", t("p3p", a=num(f"{scores['train']:,}"), b=num(f"{scores['test']:,}"))), ("p4", t("p4p"))]
    st.html('<ol class="steps four">' + "".join(
        f'<li style="--d:{i * 80}ms"><i>{i + 1}</i><h3>{t(k)}</h3><p>{p}</p></li>' for i, (k, p) in enumerate(steps)) + "</ol>")
    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True, key="ch_perf"):
        heading(t("perf"), t("mae"), 3)
        base, mae, r2 = scores["base"], scores["mae"], scores["r2"]
        st.html(f'<div class="mae"><p><span>{t("base")}</span>{num(f"{base:.3f}")}</p><i style="--w:1"></i>'
                f'<p><span><bdi>Random Forest</bdi></span>{num(f"{mae:.3f}")}</p><i class="best" style="--w:{mae / base:.3f}"></i></div>'
                f'<p class="explain">{t("r2", r2=num(f"{r2:.2f}"), pct=num(f"{r2 * 100:.0f}"))}</p>')
    with right, st.container(border=True, key="ch_scatter"):
        heading(t("scatter"), t("scatter_p"), 3)
        st.html(scatter())
    st.html(f'<div class="credit"><i dir="ltr">YB</i><div><p>{t("created")}</p><h2><bdi>{AUTHOR}</bdi></h2>'
            f'<p>{t("made")}</p><small>{t("project")}</small></div></div>')


{"home": home, "studio": studio, "explore": explore, "stats": stats, "history": history, "about": about}[s.view]()

attribution = f'<p>{t("tmdb_note")}</p>' if api_key() else ""
st.html(f'<footer><p>{t("by")} <strong><bdi>{AUTHOR}</bdi></strong> · {t("project")}</p>'
        f'<p>{t("data_note")}</p>{attribution}</footer>')
