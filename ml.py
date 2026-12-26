"""Machine learning core of CineScore (Yacine Belasri).

load() is the original training code, unchanged: same data, same preprocessing,
same Random Forest, same vectors. The other functions are the original
prediction and recommendation formulas, moved out of the interface code.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).parent


def _features(df):
    dummies = df["genres"].str.get_dummies()
    return dummies, pd.concat([df[["budget", "runtime", "year", "director"]], dummies], axis=1)


def load():
    df = pd.read_csv(ROOT / "films_clean.csv")
    reco = pd.read_csv(ROOT / "films_reco.csv").fillna("")
    if len(df) != len(reco):
        raise ValueError("films_clean.csv and films_reco.csv do not match: run both notebook cells again.")
    df["genres"] = df["genres"].fillna("")
    dummies, X = _features(df)
    X_train, _, y_train, _ = train_test_split(X, df["vote_average"], test_size=0.2, random_state=42)
    prep = ColumnTransformer([
        ("num", SimpleImputer(strategy="median"), ["budget", "runtime", "year"]),
        ("dir", OneHotEncoder(min_frequency=3, handle_unknown="infrequent_if_exist"), ["director"]),
    ], remainder="passthrough")
    model = Pipeline([("prep", prep), ("rf", RandomForestRegressor(
        n_estimators=300, min_samples_leaf=2, random_state=42))]).fit(X_train, y_train)
    vectors = CountVectorizer(max_features=5000, stop_words="english").fit_transform(reco["tags"])
    return df, reco, dummies, list(X.columns), model, vectors


def evaluate(df, model):
    """Scores on the same held-out 20% of films as the notebook (seed 42)."""
    _, X = _features(df)
    X_train, X_test, y_train, y_test = train_test_split(X, df["vote_average"], test_size=0.2, random_state=42)
    pred = model.predict(X_test)
    return {
        "mae": mean_absolute_error(y_test, pred),
        "r2": r2_score(y_test, pred),
        "base": mean_absolute_error(y_test, np.full(len(y_test), y_train.mean())),
        "actual": y_test.to_numpy(),
        "pred": pred,
        "train": len(X_train),
        "test": len(X_test),
        # films per director in the training split: below 3 the encoder pools them together
        "director_train": X_train["director"].value_counts().to_dict(),
    }


def predict(model, columns, genres, director, year, runtime, budget):
    """Return (rating, the 300 individual tree estimates). The rating is model.predict()."""
    row = dict.fromkeys(columns, 0)
    row.update(budget=budget or float("nan"), runtime=runtime, year=year, director=director or "Unknown")
    row.update({g: 1 for g in genres})
    frame = pd.DataFrame([row])[columns]
    note = float(model.predict(frame)[0])
    prepared = model.named_steps["prep"].transform(frame)
    if hasattr(prepared, "toarray"):
        prepared = prepared.toarray()
    prepared = np.asarray(prepared, dtype=float)
    trees = [float(tree.predict(prepared)[0]) for tree in model.named_steps["rf"].estimators_]
    return note, trees


def closest(df, dummies, genres, director, year, n=4):
    """Films closest to a description: genre overlap, director bonus, year penalty."""
    wanted = [g for g in genres if g in dummies]
    shared = dummies[wanted].sum(axis=1)
    score = (shared / (dummies.sum(axis=1) + len(wanted) - shared)
             + 0.5 * (df["director"] == director)
             - (df["year"] - year).abs().fillna(50) / 200)
    return [int(i) for i in score.nlargest(n).index]


def similar(vectors, film, n=4):
    """Cosine similarity on the text tags. Returns [(index, similarity), ...]."""
    sim = cosine_similarity(vectors[film], vectors)[0]
    ids = [i for i in sim.argsort()[::-1] if i != film][:n]
    return [(int(i), float(sim[i])) for i in ids]
