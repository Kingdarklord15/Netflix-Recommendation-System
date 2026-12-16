"""The final model: EASE + SVD + popularity, mixed according to how well we know the user.

    score = EASE score + w_svd x SVD predicted stars + w_pop x share of people who liked it

With only a few ratings, EASE has little to add up, so the other two get more say.
The weights were chosen on the validation users. For new users we picked a mix slightly below
the top score, because the top-scoring mix showed almost everyone the same famous films.
"""

import numpy as np

from src.ease import EASE
from src.popularity import Popularity
from src.svd import SVD

# (fewer ratings than this, SVD weight, popularity weight)
WEIGHTS = [
    (10, 0.05, 0.1),  # new user
    (30, 0.1, 0.2),  # getting to know them
    (np.inf, 0.1, 0.0),  # regular user
]


def mixing_weights(n_ratings):
    """Return (SVD weight, popularity weight) for a user with this many ratings."""
    for limit, svd_weight, popularity_weight in WEIGHTS:
        if n_ratings < limit:
            return svd_weight, popularity_weight


class DynamicHybrid:
    def __init__(self, ease=None, svd=None, popularity=None):
        self.ease = ease or EASE()
        self.svd = svd or SVD()
        self.popularity = popularity or Popularity()

    def fit(self, ratings):
        for model in (self.ease, self.svd, self.popularity):
            model.fit(ratings)
        return self

    def predict_stars(self, history):
        return self.svd.predict_stars(history)

    def rank_scores(self, history):
        weights = np.array([mixing_weights(n) for n in np.diff(history.indptr)])
        return (
            self.ease.rank_scores(history)
            + weights[:, [0]] * self.svd.predict_stars(history)
            + weights[:, [1]] * self.popularity.rank_scores(history)
        )


class OriginalHybrid:
    """Version 1 of this project: SVD stars plus a popularity score. Kept for comparison."""

    def __init__(self, svd):
        self.svd = svd

    def fit(self, ratings):
        averages = self.svd.averages
        votes = np.bincount(ratings.indices, minlength=ratings.shape[1])
        popularity = (averages.overall + averages.movie_offset) * np.log1p(votes)
        self.popularity = popularity / popularity.max()
        return self

    def rank_scores(self, history):
        n_ratings = np.diff(history.indptr)
        weight = np.select([n_ratings < 10, n_ratings < 30], [0.25, 0.10], 0.05)[:, None]
        stars = np.clip(self.svd.predict_stars(history), 1, 5)
        return (1 - weight) * stars + weight * 5 * self.popularity
