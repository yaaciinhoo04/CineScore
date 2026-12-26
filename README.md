# CineScore, by Yacine Belasri

AI film rating and recommendation (Random Forest + cosine similarity) in English, French and Arabic.

## Run it (Windows, Anaconda Prompt or Command Prompt)

    cd "C:\Users\yacin\Desktop\My Project\Films rating ML\film_app"
    python -m pip install -r requirements.txt
    python -m streamlit run app.py

Stop with Ctrl+C.

## Movie posters (optional)

Without a key, films are shown as title cards. For official posters, get a free
TMDB API key, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`
and fill it in. On Streamlit Cloud, paste the same line in Settings > Secrets.
Never commit `secrets.toml`.

## Files

| File | Role |
|---|---|
| `app.py` | Interface |
| `ml.py` | Training, prediction, recommendations (original logic) |
| `components.py`, `style.css`, `rtl.css` | Design |
| `posters.py` | TMDB posters |
| `theme.js`, `bg-dark.webp`, `bg-light.webp` | Day and night mode, backgrounds |
| `i18n.py` | Three languages |
| `films_clean.csv`, `films_reco.csv` | Data from the notebook |
| `film_ids.csv` | TMDB id and vote count of each film, same row order |

If you regenerate the data in the notebook, regenerate `film_ids.csv` too
(`df[["id", "title", "vote_count"]]`, with `id` renamed to `tmdb_id`). If it is
out of step, the app shows title cards instead of risking a wrong poster.
