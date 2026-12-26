"""HTML building blocks. Every dataset string is escaped here."""
from html import escape

from i18n import AR_GENRES, FR_GENRES, T

LANGS = ["en", "fr", "ar"]

def icon(name, cls="ico"):
    """st.html strips inline SVG, so icons are CSS masks (see style.css)."""
    return f'<i class="{cls} i-{name}" aria-hidden="true"></i>'


class Text:
    def __init__(self, lang):
        self.lang = lang
        self.i = LANGS.index(lang)

    def __call__(self, key, **kw):
        s = T[key][self.i]
        return s.format(**kw) if kw else s

    def genre(self, g):
        return [g, FR_GENRES.get(g, g), AR_GENRES.get(g, g)][self.i]

    def level(self, n):
        return "l4" if n >= 7.5 else "l3" if n >= 7 else "l2" if n >= 6.3 else "l1" if n >= 5.5 else "l0"


def bdi(s):
    return f"<bdi>{escape(str(s))}</bdi>"


def num(s):
    return f'<bdi dir="ltr">{escape(str(s))}</bdi>'


def poster(film, url, tag="div", extra=""):
    """Real poster when we have one, otherwise a typographic title card."""
    title = escape(film["title"])
    if url:
        inner = f'<img src="{escape(url)}" alt="{title}" loading="lazy">'
    else:
        inner = (f'<div class="titlecard tone{film["id"] % 6}">{icon("film")}<strong dir="auto">{title}</strong>'
                 f'<span><bdi>{escape(film["director"])}</bdi></span><em>{film["year"]}</em></div>')
    return f'<{tag} class="poster" {extra}>{inner}</{tag}>'


def film_card(t, film, url, why="", match=None, order=0):
    genres = "".join(f"<li>{escape(t.genre(g))}</li>" for g in film["genres"][:3])
    match_html = f'<span class="match">{t("match", n=num(f"{match:.0%}"))}</span>' if match is not None else ""
    why_html = f'<p class="why">{escape(why)}{match_html}</p>' if why or match_html else ""
    return (f'<article class="card" style="--d:{order * 70}ms">{poster(film, url)}<div class="body">'
            f'<h4 dir="auto">{escape(film["title"])}</h4>'
            f'<p class="meta"><span class="score" title="{t("real")}">{icon("star")}{num(f"{film["rating"]:.1f}")}</span>'
            f'<span>{t("real")}</span><span>{num(film["year"])}</span></p>'
            f'<p class="dir">{bdi(film["director"])}</p><ul class="chips">{genres}</ul>{why_html}</div></article>')


def ring(value, label, size="big", run=0):
    """Animated circular score; the digits count up with a CSS counter."""
    tenths = int(f"{value:.1f}".replace(".", ""))
    return (f'<div class="ring {size}" data-run="{run}" role="img" aria-label="{escape(label)} {value:.1f} / 10">'
            f'<span class="dial" style="--v:{value * 36:.1f}deg"></span>'
            f'<div class="num" dir="ltr" aria-hidden="true"><b style="--to:{tenths}"></b><small>/ 10</small></div></div>')


def tree_spread(t, trees, note):
    """Histogram of the individual tree estimates behind one prediction."""
    step, lo, hi = 0.25, 3.0, 9.0
    bins = [0] * int((hi - lo) / step)
    for v in trees:
        bins[min(len(bins) - 1, max(0, int((v - lo) / step)))] += 1
    top = max(bins) or 1
    here = min(len(bins) - 1, max(0, int((note - lo) / step)))
    bars = "".join(
        f'<i class="{"on" if k == here else ""}" style="--h:{c / top:.3f};--d:{k * 25}ms" '
        f'title="{lo + k * step:.2f}–{lo + (k + 1) * step:.2f} · {c}"></i>' for k, c in enumerate(bins))
    ordered = sorted(trees)
    a, b = ordered[len(ordered) // 10], ordered[len(ordered) * 9 // 10]
    return (f'<figure class="trees"><figcaption><strong>{t("trees_h", n=len(trees))}</strong>'
            f'<span>{t("trees_p", a=num(f"{a:.1f}"), b=num(f"{b:.1f}"))}</span></figcaption>'
            f'<div class="hist" dir="ltr">{bars}</div><div class="axis" dir="ltr">'
            + "".join(f"<span>{v}</span>" for v in range(3, 10)) + "</div></figure>")
