"""Matrix factorisation, known as "SVD" in recommender systems.

Each user and each movie gets a short list of numbers (its "factors"). Multiply a user's
list by a movie's list and you get how much better than expected the user will rate it.

Training (alternating least squares) repeats two steps:
    1. hold the movies still and solve for the best user factors
    2. hold the users still and solve for the best movie factors

A new visitor only needs step 1, so the app can learn someone's taste in milliseconds.
"""

import numpy as np

from src.averages import Averages
from src.config import SEED


class SVD:
    def __init__(self, n_factors=50, penalty=25, rounds=10):
        self.n_factors = n_factors
        self.penalty = penalty  # keeps factors small, which prevents memorising
        self.rounds = rounds

    def fit(self, ratings):
        self.averages = Averages().fit(ratings)
        by_user = self.averages.surprises(ratings)
        by_movie = by_user.T.tocsr()

        random = np.random.default_rng(SEED)
        shape = (ratings.shape[1], self.n_factors)
        self.movie_factors = random.normal(0, 0.1, shape).astype("float32")
        for _ in range(self.rounds):
            user_factors = solve_factors(by_user, self.movie_factors, self.penalty)
            self.movie_factors = solve_factors(by_movie, user_factors, self.penalty)
        return self

    def predict_stars(self, history):
        surprises = self.averages.surprises(history)
        user_factors = solve_factors(surprises, self.movie_factors, self.penalty)
        return self.averages.predict_stars(history) + user_factors @ self.movie_factors.T

    rank_scores = predict_stars


def solve_factors(targets, fixed, penalty):
    """For each row, find the factors that best explain its values (ridge regression)."""
    factors = np.zeros((targets.shape[0], fixed.shape[1]), dtype="float32")
    penalty = penalty * np.eye(fixed.shape[1], dtype="float32")
    for row in range(targets.shape[0]):
        start, end = targets.indptr[row], targets.indptr[row + 1]
        known = fixed[targets.indices[start:end]]
        factors[row] = np.linalg.solve(known.T @ known + penalty, known.T @ targets.data[start:end])
    return factors
