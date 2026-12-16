"""Baseline: recommend the titles that most people liked. The same list for everyone."""

import numpy as np

from src.config import LIKED


class Popularity:
    def fit(self, ratings):
        likes = np.bincount(ratings.indices[ratings.data >= LIKED], minlength=ratings.shape[1])
        self.share_who_liked = likes / ratings.shape[0]
        return self

    def rank_scores(self, history):
        return np.tile(self.share_who_liked, (history.shape[0], 1))
