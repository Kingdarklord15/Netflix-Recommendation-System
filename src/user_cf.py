"""User-based collaborative filtering: find people with similar taste, then ask them.

1. Compare the user with every training user (cosine similarity of their surprises).
2. Keep the most similar neighbours.
3. Add the neighbours' average surprise to the expected stars.
"""

import numpy as np
from scipy.sparse import csr_matrix, diags

from src.averages import Averages, same_cells


class UserCF:
    def __init__(self, neighbours=300, caution=20):
        self.neighbours = neighbours
        self.caution = caution  # trust a neighbour less when we share only a few movies

    def fit(self, ratings):
        self.averages = Averages().fit(ratings)
        self.surprises = self.averages.surprises(ratings)
        self.unit_rows = unit_length(self.surprises)
        self.seen = same_cells(ratings, np.ones(ratings.nnz))
        return self

    def predict_stars(self, history, batch=250):
        parts = [self._predict(history[i : i + batch]) for i in range(0, history.shape[0], batch)]
        return np.vstack(parts)

    rank_scores = predict_stars

    def _predict(self, history):
        similarity = (unit_length(self.averages.surprises(history)) @ self.unit_rows.T).toarray()
        shared = (same_cells(history, np.ones(history.nnz)) @ self.seen.T).toarray()
        similarity = np.maximum(similarity * shared / (shared + self.caution), 0)

        k = min(self.neighbours, similarity.shape[1])
        cutoff = np.partition(similarity, -k, axis=1)[:, [-k]]
        similarity = csr_matrix(np.where(similarity >= cutoff, similarity, 0))

        weighted_sum = (similarity @ self.surprises).toarray()
        total_weight = (similarity @ self.seen).toarray()
        return self.averages.predict_stars(history) + weighted_sum / (total_weight + 0.5)


def unit_length(matrix):
    """Scale each row to length 1, so a dot product becomes cosine similarity."""
    lengths = np.sqrt(np.asarray(matrix.multiply(matrix).sum(axis=1)).ravel())
    return (diags(1 / np.maximum(lengths, 1e-6)) @ matrix).tocsr().astype("float32")
