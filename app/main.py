"""The web app: a small API around the recommender, plus the static pages.

Run:  uvicorn app.main:app --reload
Docs: http://localhost:8000/docs
"""

import json
from pathlib import Path
from typing import Annotated

import numpy as np
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.profiles import PROFILES
from src.config import RESULTS_DIR
from src.hybrid import mixing_weights
from src.recommend import Recommender
from src.titles import clean_title, one_per_film

STATIC = Path(__file__).parent / "static"
ROW_LENGTH = 18
HIDDEN_GEM_MAX_RATINGS = 1500

app = FastAPI(title="NextReel", description="Movie recommendations learned from Netflix Prize data")
app.add_middleware(GZipMiddleware, minimum_size=1000)
recommender = Recommender()


class Taste(BaseModel):
    """What the visitor has rated so far: {movie number: stars}."""

    ratings: dict[int, Annotated[int, Field(ge=1, le=5)]] = Field(max_length=500)


# ---------- Helpers ----------


def check_movies(movies):
    if any(not 0 <= movie < len(recommender.titles) for movie in movies):
        raise HTTPException(404, "Unknown title.")


def movie_card(movie, stars=None):
    """Everything the page needs to draw one title. 'stars' holds this visitor's predictions."""
    x, y = recommender.taste_map[movie]
    return {
        "id": movie,
        "title": clean_title(recommender.titles[movie]),
        "year": recommender.years[movie],
        "average": round(float(recommender.average[movie]), 2),
        "n_ratings": int(recommender.n_ratings[movie]),
        "predicted": None if stars is None else round(float(stars[movie]), 1),
        # The direction on the taste map sets the poster colour, so similar titles look alike.
        "hue": round(float(np.degrees(np.arctan2(y, x))) % 360),
    }


def build_row(title, note, ranked, ratings, stars, length=ROW_LENGTH):
    movies = one_per_film(ranked, recommender.titles, skip=ratings)[:length]
    return {"title": title, "note": note, "movies": [movie_card(m, stars) for m in movies]}


# ---------- API ----------


@app.get("/api/health")
def health():
    return {"status": "ok", "titles": len(recommender.titles)}


@app.get("/api/profiles")
def profiles():
    """Demo profiles, with titles turned into movie numbers."""
    number_of = {title: i for i, title in enumerate(recommender.titles)}
    return [
        {**profile, "ratings": {number_of[title]: stars for title, stars in profile["ratings"]}}
        for profile in PROFILES
    ]


@app.get("/api/starters")
def starters():
    """Well-known titles to rate first."""
    popular = np.argsort(-recommender.n_ratings)[:150].tolist()
    return [movie_card(m) for m in one_per_film(popular, recommender.titles)[:60]]


@app.get("/api/search")
def search(q: Annotated[str, Query(min_length=1, max_length=80)]):
    found = one_per_film(recommender.search(q, 60), recommender.titles)
    return [movie_card(m) for m in found[:24]]


@app.post("/api/cards")
def cards(taste: Taste):
    """The visitor's own rated titles."""
    check_movies(taste.ratings)
    return [movie_card(m) | {"rating": stars} for m, stars in taste.ratings.items()]


@app.post("/api/home")
def home(taste: Taste):
    """All the rows on the home page, built for this visitor."""
    ratings = taste.ratings
    check_movies(ratings)
    if not ratings:
        raise HTTPException(422, "Rate at least one title first.")

    stars = recommender.predict_stars(ratings)
    ranked = recommender.recommend(ratings, n=600)
    rows = [build_row("Top 10 for you", "Our best guesses, in order", ranked, ratings, stars, 10)]

    favourites = [m for m, s in sorted(ratings.items(), key=lambda r: -r[1]) if s >= 4][:3]
    for movie in favourites:
        name = clean_title(recommender.titles[movie])
        rows.append(
            build_row(
                f"Because you liked {name}",
                "People who like it also like these",
                recommender.similar(movie, 60),
                ratings,
                stars,
            )
        )

    closest = recommender.recommend(ratings, n=600, engine="ease")
    gems = [m for m in closest if recommender.n_ratings[m] < HIDDEN_GEM_MAX_RATINGS]
    rows.insert(
        2, build_row("Hidden gems", "Good matches that few people rated", gems, ratings, stars)
    )
    classics = [m for m in ranked if recommender.years[m] < 1980]
    rows.append(
        build_row("Made before 1980", "Older films that fit your taste", classics, ratings, stars)
    )
    everyone = recommender.recommend(ratings, n=60, engine="popularity")
    rows.append(
        build_row(
            "What everyone likes",
            "Not personal: the same for all visitors",
            everyone,
            ratings,
            stars,
        )
    )

    svd_weight, popularity_weight = mixing_weights(len(ratings))
    return {"rows": rows, "weights": {"svd": svd_weight, "popularity": popularity_weight}}


@app.post("/api/movies/{movie}")
def movie_details(movie: int, taste: Taste):
    """One title: predicted stars, the reasons behind it, how others rated it, similar titles."""
    check_movies([movie, *taste.ratings])
    others = {m: s for m, s in taste.ratings.items() if m != movie}
    stars = recommender.predict_stars(others) if others else None
    reasons = recommender.reasons(others, movie) if others else []
    similar = one_per_film(recommender.similar(movie, 40), recommender.titles, skip=[movie])
    return {
        "movie": movie_card(movie, stars),
        "reasons": [
            {"title": clean_title(recommender.titles[m]), "stars": others[m], "push": push}
            for m, push in reasons
        ],
        "star_counts": recommender.star_counts[movie].tolist(),
        "similar": [movie_card(m, stars) for m in similar[:8]],
    }


@app.post("/api/map")
def taste_map(taste: Taste):
    """Positions of every title, and which ones are the visitor's ratings and top picks."""
    check_movies(taste.ratings)
    picks = recommender.recommend(taste.ratings, n=60) if taste.ratings else []
    picks = one_per_film(picks, recommender.titles, skip=taste.ratings)[:10]
    return {
        "points": np.round(recommender.taste_map, 3).tolist(),
        "titles": [clean_title(t) for t in recommender.titles],
        "years": recommender.years,
        "n_ratings": recommender.n_ratings.tolist(),
        "picks": picks,
    }


@app.get("/api/results")
def results():
    return json.loads((RESULTS_DIR / "results.json").read_text())


# ---------- Pages ----------


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
