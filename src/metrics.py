"""How we score the models. Each function is small enough to check by hand."""

import numpy as np

from src.config import LIKED, TOP_K


def rmse(predicted, hidden):
    """Typical size of the star-prediction error. Lower is better."""
    rows, columns = hidden.nonzero()
    actual = np.asarray(hidden[rows, columns]).ravel()
    guesses = np.clip(predicted[rows, columns], 1, 5)
    return float(np.sqrt(np.mean((guesses - actual) ** 2)))


def top_k(scores, already_seen, k=TOP_K):
    """Column numbers of the k best titles per user, best first, skipping rated ones."""
    scores = np.array(scores, dtype="float64")
    scores[already_seen.nonzero()] = -np.inf
    return np.argsort(-scores, axis=1, kind="stable")[:, :k]


def ranking_metrics(top, hidden):
    """Compare each user's top-k list with the hidden titles they went on to like.

    precision  share of the list they liked
    hit_rate   share of users with at least one liked title in the list
    map        average precision: rewards putting liked titles near the top
    ndcg       like map, with a gentler discount further down the list
    coverage   share of the catalogue that appears in somebody's list
    """
    liked = hidden.toarray() >= LIKED
    can_score = liked.any(axis=1)  # skip users who liked nothing in the hidden part
    shown = top
    top, liked = top[can_score], liked[can_score]

    k = top.shape[1]
    hits = np.take_along_axis(liked, top, axis=1)
    best_possible = np.minimum(liked.sum(axis=1), k)

    precision_so_far = hits.cumsum(axis=1) / np.arange(1, k + 1)
    average_precision = (precision_so_far * hits).sum(axis=1) / best_possible

    discount = 1 / np.log2(np.arange(2, k + 2))
    perfect = discount.cumsum()[best_possible - 1]

    return {
        "map": float(average_precision.mean()),
        "ndcg": float(((hits * discount).sum(axis=1) / perfect).mean()),
        "precision": float(hits.mean()),
        "hit_rate": float(hits.any(axis=1).mean()),
        "coverage": len(np.unique(shown)) / hidden.shape[1],
        "users": int(can_score.sum()),
    }
