"""Official posters from the TMDB API, looked up by each film's exact TMDB id.

Optional: set TMDB_API_KEY in .streamlit/secrets.toml (or as an environment
variable). Without a key, or if a lookup fails, the interface draws a title
card. The key stays on the server and is never written into the page or logs.
"""
import json
import os
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import streamlit as st


def api_key():
    try:
        key = st.secrets.get("TMDB_API_KEY", "")
    except Exception:  # no secrets file
        key = ""
    return str(key or os.environ.get("TMDB_API_KEY", "")).strip()


@lru_cache(maxsize=2048)
def _poster_path(tmdb_id, key):
    url = f"https://api.themoviedb.org/3/movie/{int(tmdb_id)}"
    headers = {"Accept": "application/json"}
    if key.startswith("eyJ"):  # v4 read access token
        headers["Authorization"] = f"Bearer {key}"
    else:
        url += "?" + urllib.parse.urlencode({"api_key": key})
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=3) as r:
        return json.load(r).get("poster_path") or ""


def _safe(tmdb_id, key):
    try:
        path = _poster_path(tmdb_id, key)
    except Exception:  # offline, bad key, unknown id: fall back, do not cache, do not log the URL
        return None
    if not re.fullmatch(r"/[A-Za-z0-9._-]+", path):
        return None
    return f"https://image.tmdb.org/t/p/w500{path}"


def poster_urls(tmdb_ids):
    """{tmdb_id: url} for the posters that could be found."""
    key = api_key()
    if not key or not tmdb_ids:
        return {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        urls = pool.map(lambda i: _safe(i, key), tmdb_ids)
    return {i: u for i, u in zip(tmdb_ids, urls) if u}
