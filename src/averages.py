"""The simplest star prediction: movie average, adjusted for how generous the user is.

    expected stars = overall average + movie offset + user offset

Every star-predicting model starts here and only learns what is left over.
"""

import numpy as np
from scipy.sparse import csr_matrix


class Averages:
    """Offsets are pulled towards 0 when there are few ratings, so one 5-star vote can't win."""

    def __init__(self, movie_caution=25, user_caution=10):
        self.movie_caution = movie_caution
        self.user_caution = user_caution

    def fit(self, ratings):
        self.overall = float(ratings.data.mean())
        votes = np.bincount(ratings.indices, minlength=ratings.shape[1])
        total = np.bincount(ratings.indices, weights=ratings.data, minlength=ratings.shape[1])
        self.movie_offset = (total - self.overall * votes) / (votes + self.movie_caution)
        return self

    def user_offset(self, history):
        n_users = history.shape[0]
        left_over = history.data - self.overall - self.movie_offset[history.indices]
        total = np.bincount(row_numbers(history), weights=left_over, minlength=n_users)
        return total / (np.diff(history.indptr) + self.user_caution)

    def predict_stars(self, history):
        return self.overall + self.movie_offset[None, :] + self.user_offset(history)[:, None]

    def surprises(self, history):
        """How far each given rating was above (+) or below (-) what we expected."""
        expected = self.overall + self.movie_offset[history.indices]
        expected = expected + self.user_offset(history)[row_numbers(history)]
        return same_cells(history, history.data - expected)


def row_numbers(matrix):
    """The row (user) that each stored value belongs to."""
    return np.repeat(np.arange(matrix.shape[0]), np.diff(matrix.indptr))


def same_cells(matrix, values):
    """A matrix with the same filled cells, but different values in them."""
    values = np.asarray(values, dtype="float32")
    return csr_matrix((values, matrix.indices, matrix.indptr), shape=matrix.shape)
