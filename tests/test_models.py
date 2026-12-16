"""Every model should tell two obvious groups of fans apart."""

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from src.averages import Averages
from src.ease import EASE, stars_to_liking
from src.hybrid import DynamicHybrid, OriginalHybrid, mixing_weights
from src.item_cf import ItemCF
from src.popularity import Popularity
from src.svd import SVD
from src.user_cf import UserCF

# Titles 0-2 are loved by one group, titles 3-5 by the other. Some ratings are missing.
GROUP_A = [5, 5, 4, 1, 2, 1]
GROUP_B = [1, 2, 1, 5, 4, 5]


@pytest.fixture
def ratings():
    grid = np.array([GROUP_A, GROUP_B] * 30)
    grid[np.random.default_rng(0).random(grid.shape) < 0.2] = 0
    return csr_matrix(grid.astype("float32"))


@pytest.fixture
def new_fan():
    """Someone who loves title 0 and dislikes title 3."""
    return csr_matrix(np.array([[5, 0, 0, 1, 0, 0]], dtype="float32"))


@pytest.mark.parametrize(
    "model",
    [
        UserCF(neighbours=10, caution=1),
        ItemCF(neighbours=5, caution=1),
        SVD(n_factors=2, penalty=1),
        EASE(penalty=5),
        DynamicHybrid(EASE(penalty=5), SVD(n_factors=2, penalty=1)),
    ],
    ids=lambda model: type(model).__name__,
)
def test_model_prefers_the_right_group(model, ratings, new_fan):
    scores = model.fit(ratings).rank_scores(new_fan)[0]
    assert min(scores[1], scores[2]) > max(scores[4], scores[5])


def test_averages_by_hand():
    model = Averages(movie_caution=0, user_caution=0).fit(csr_matrix([[4.0, 2.0], [4.0, 2.0]]))
    assert model.overall == 3
    assert model.movie_offset.tolist() == [1, -1]
    # This user rates one star above average, so we expect 3 stars for title 1.
    assert model.predict_stars(csr_matrix([[5.0, 0.0]]))[0].tolist() == [5, 3]


def test_popularity_counts_likes():
    model = Popularity().fit(csr_matrix([[5.0, 3.0], [4.0, 0.0]]))
    assert model.share_who_liked.tolist() == [1, 0]


def test_stars_to_liking():
    liking = stars_to_liking(csr_matrix([[1.0, 2.0, 5.0]]))
    assert liking.data.tolist() == pytest.approx([-1 / 3, 0, 1])


def test_ease_never_links_a_title_to_itself(ratings):
    assert EASE(penalty=5).fit(ratings).weights.diagonal().sum() == 0


def test_mixing_weights_change_with_activity():
    assert mixing_weights(3) != mixing_weights(15) != mixing_weights(100)
    assert mixing_weights(100)[1] == 0  # no popularity for regular users


def test_original_hybrid_runs(ratings, new_fan):
    svd = SVD(n_factors=2, penalty=1).fit(ratings)
    assert OriginalHybrid(svd).fit(ratings).rank_scores(new_fan).shape == (1, 6)
