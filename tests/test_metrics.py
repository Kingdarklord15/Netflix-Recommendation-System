"""Scores checked against numbers worked out by hand."""

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from src.metrics import ranking_metrics, rmse, top_k


def test_rmse():
    hidden = csr_matrix([[4, 0, 2]])
    # Errors are 1 and 1; the middle title has no rating, so it is ignored.
    assert rmse(np.array([[5, 1, 1]]), hidden) == pytest.approx(1.0)


def test_rmse_limits_guesses_to_1_to_5():
    assert rmse(np.array([[9.0]]), csr_matrix([[5]])) == 0


def test_top_k_skips_rated_titles():
    seen = csr_matrix([[5, 0, 0, 0]])
    assert top_k(np.array([[9, 1, 3, 2]]), seen, k=2).tolist() == [[2, 3]]


def test_ranking_metrics_by_hand():
    # The user liked titles 0 and 2 (4+ stars). We recommended 0, 1, 2 in that order.
    hidden = csr_matrix([[5, 2, 4, 0]])
    result = ranking_metrics(np.array([[0, 1, 2]]), hidden)
    assert result["precision"] == pytest.approx(2 / 3)
    assert result["hit_rate"] == 1
    assert result["map"] == pytest.approx((1 / 1 + 2 / 3) / 2)
    ideal = 1 + 1 / np.log2(3)
    assert result["ndcg"] == pytest.approx((1 + 1 / np.log2(4)) / ideal)
    assert result["coverage"] == 0.75


def test_users_who_liked_nothing_are_not_scored():
    hidden = csr_matrix([[5, 0], [1, 0]])
    assert ranking_metrics(np.array([[0], [0]]), hidden)["users"] == 1
