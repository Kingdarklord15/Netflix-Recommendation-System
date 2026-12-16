"""Item-based collaborative filtering: find titles that get similar ratings.

1. Two titles are similar when the same people are pleasantly surprised by both.
2. To predict a title, look at similar titles the user already rated.
"""

import numpy as np

from src.averages import Averages, same_cells


class ItemCF:
    def __init__(self, neighbours=300, caution=100):
        self.neighbours = neighbours
        self.caution = caution  # trust a pair less when only a few people rated both

    def fit(self, ratings):
        self.averages = Averages().fit(ratings)
        surprises = self.averages.surprises(ratings)
        seen = same_cells(ratings, np.ones(ratings.nnz))

        dot = (surprises.T @ surprises).toarray()
        rated_both = (seen.T @ seen).toarray()
        squares = (surprises.multiply(surprises).T @ seen).toarray()

        similarity = dot / np.sqrt(squares * squares.T + 1e-6)
        similarity = np.maximum(similarity * rated_both / (rated_both + self.caution), 0)
        np.fill_diagonal(similarity, 0)

        k = min(self.neighbours, len(similarity))
        cutoff = np.partition(similarity, -k, axis=0)[-k]
        self.similarity = np.where(similarity >= cutoff, similarity, 0).astype("float32")
        return self

    def predict_stars(self, history):
        seen = same_cells(history, np.ones(history.nnz))
        weighted_sum = self.averages.surprises(history) @ self.similarity
        total_weight = seen @ self.similarity
        return self.averages.predict_stars(history) + weighted_sum / (total_weight + 0.5)

    rank_scores = predict_stars
