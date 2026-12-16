"""Step 4. Train the final model and save it for the web app.

The saved file holds learned weights and per-title totals only. It contains no user's ratings.

Run:  python -m src.train
"""

import numpy as np
import pandas as pd
from sklearn.manifold import TSNE

from src.config import MODEL_DIR, PROCESSED_DIR, SEED
from src.hybrid import DynamicHybrid
from src.train_test_split import load_train


def draw_taste_map(movie_factors):
    """Place every title on a 2D map where titles with similar fans sit close together."""
    factors = movie_factors / np.linalg.norm(movie_factors, axis=1, keepdims=True)
    points = TSNE(metric="cosine", init="pca", perplexity=30, random_state=SEED).fit_transform(
        factors
    )
    return points / np.abs(points).max()


def count_stars(ratings):
    """How many 1, 2, 3, 4 and 5 star ratings each title received."""
    n_movies = ratings.shape[1]
    return np.stack(
        [np.bincount(ratings.indices[ratings.data == s], minlength=n_movies) for s in range(1, 6)],
        axis=1,
    )


def save_model(model, ratings, movies):
    weights = model.ease.weights
    MODEL_DIR.mkdir(exist_ok=True)
    np.savez_compressed(
        MODEL_DIR / "recommender.npz",
        ease_data=weights.data.astype("float16"),
        ease_indices=weights.indices.astype("int16"),
        ease_indptr=weights.indptr,
        movie_factors=model.svd.movie_factors.astype("float16"),
        overall=model.svd.averages.overall,
        movie_offset=model.svd.averages.movie_offset.astype("float32"),
        share_who_liked=model.popularity.share_who_liked.astype("float32"),
        star_counts=count_stars(ratings).astype("int32"),
        taste_map=draw_taste_map(model.svd.movie_factors).astype("float16"),
    )
    movies.to_csv(MODEL_DIR / "movies.csv", index=False)


def main():
    movies = pd.read_parquet(PROCESSED_DIR / "movies.parquet")
    ratings = load_train(len(movies))
    print("Training the hybrid (a few minutes)...")
    model = DynamicHybrid().fit(ratings)
    save_model(model, ratings, movies)
    print(f"Saved to {MODEL_DIR}.")


if __name__ == "__main__":
    main()
