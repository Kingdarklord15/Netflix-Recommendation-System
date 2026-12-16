"""EASE: learn how much liking one title says about liking another.

It learns one weight for every pair of titles. To score a title for you, it adds up the
weights from everything you rated. There is an exact formula, so there is no training loop.

Paper: Harald Steck, "Embarrassingly Shallow Autoencoders for Sparse Data", 2019.
https://arxiv.org/abs/1905.03375
"""

import numpy as np
from scipy.sparse import csr_matrix

from src.averages import same_cells


class EASE:
    def __init__(self, penalty=1000, keep=200):
        self.penalty = penalty
        self.keep = keep  # strongest links kept per title, which keeps the saved model small

    def fit(self, ratings):
        liking = stars_to_liking(ratings)
        together = (liking.T @ liking).toarray().astype("float32")
        together[np.diag_indices_from(together)] += self.penalty

        inverse = np.linalg.inv(together)
        weights = -inverse / np.diag(inverse)
        np.fill_diagonal(weights, 0)  # a title may not recommend itself

        k = min(self.keep, len(weights))
        strength = np.abs(weights)
        cutoff = np.partition(strength, -k, axis=0)[-k]
        self.weights = csr_matrix(np.where(strength >= cutoff, weights, 0).astype("float32"))
        return self

    def rank_scores(self, history):
        return (stars_to_liking(history) @ self.weights).toarray()


def stars_to_liking(ratings):
    """1 star = -0.33, 2 = 0, 3 = 0.33, 4 = 0.67, 5 = 1."""
    return same_cells(ratings, (ratings.data - 2) / 3)
