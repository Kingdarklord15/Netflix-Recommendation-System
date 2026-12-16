"""Use the trained model: give it some ratings, get recommendations with reasons.

Try it:  python -m src.recommend "The Matrix" "Finding Nemo"
"""

import sys

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix

from src.averages import Averages
from src.config import MODEL_DIR
from src.ease import EASE, stars_to_liking
from src.hybrid import DynamicHybrid
from src.metrics import top_k
from src.popularity import Popularity
from src.svd import SVD


def load_model(model_dir=MODEL_DIR):
    """Rebuild the trained hybrid from the saved file."""
    saved = np.load(model_dir / "recommender.npz")
    n_movies = len(saved["movie_offset"])

    ease = EASE()
    ease.weights = csr_matrix(
        (saved["ease_data"].astype("float32"), saved["ease_indices"], saved["ease_indptr"]),
        shape=(n_movies, n_movies),
    )
    svd = SVD()
    svd.movie_factors = saved["movie_factors"].astype("float32")
    svd.averages = Averages()
    svd.averages.overall = float(saved["overall"])
    svd.averages.movie_offset = saved["movie_offset"]

    popularity = Popularity()
    popularity.share_who_liked = saved["share_who_liked"]
    return DynamicHybrid(ease, svd, popularity), saved


class Recommender:
    """Titles are identified by 'movie': their row in movies.csv."""

    def __init__(self, model_dir=MODEL_DIR):
        self.model, saved = load_model(model_dir)
        self.star_counts = saved["star_counts"]
        self.taste_map = saved["taste_map"].astype("float32")
        self.movies = pd.read_csv(model_dir / "movies.csv", keep_default_na=False)
        self.titles = self.movies["title"].tolist()
        self.years = self.movies["year"].tolist()
        self.n_ratings = self.star_counts.sum(axis=1)
        self.average = (self.star_counts @ np.arange(1, 6)) / self.n_ratings

    def to_history(self, ratings):
        """Turn {movie: stars} into a grid with one row."""
        columns = sorted(ratings)
        stars = np.array([ratings[c] for c in columns], dtype="float32")
        return csr_matrix((stars, columns, [0, len(columns)]), shape=(1, len(self.titles)))

    def scores(self, ratings, engine="hybrid"):
        engines = {
            "hybrid": self.model,
            "ease": self.model.ease,
            "svd": self.model.svd,
            "popularity": self.model.popularity,
        }
        return engines[engine].rank_scores(self.to_history(ratings))[0]

    def recommend(self, ratings, n=20, engine="hybrid"):
        """The n best titles this person has not rated yet, best first."""
        scores = self.scores(ratings, engine)
        return top_k(scores[None, :], self.to_history(ratings), n)[0].tolist()

    def predict_stars(self, ratings):
        return np.clip(self.model.predict_stars(self.to_history(ratings))[0], 1, 5)

    def reasons(self, ratings, movie, n=3):
        """Which of the person's ratings pushed this title up the most, as (movie, weight)."""
        history = self.to_history(ratings)
        links = self.model.ease.weights[history.indices, movie].toarray().ravel()
        pushes = links * stars_to_liking(history).data
        best = np.argsort(-pushes)[:n]
        return [(int(history.indices[i]), float(pushes[i])) for i in best if pushes[i] > 0]

    def similar(self, movie, n=12):
        """Titles most strongly linked to this one."""
        return self.recommend({movie: 5}, n, engine="ease")

    def search(self, text, n=20):
        """Titles containing the text, most rated first."""
        text = text.lower().strip()
        found = [i for i, title in enumerate(self.titles) if text in title.lower()]
        return sorted(found, key=lambda i: -self.n_ratings[i])[:n]


def main():
    recommender = Recommender()
    ratings = {}
    for text in sys.argv[1:] or ["The Matrix", "Finding Nemo"]:
        for movie in recommender.search(text, 1):
            ratings[movie] = 5
            print(f"You liked: {recommender.titles[movie]}")

    print("\nRecommended for you:")
    for movie in recommender.recommend(ratings, 10):
        print(f"  {recommender.titles[movie]} ({recommender.years[movie]})")


if __name__ == "__main__":
    main()
