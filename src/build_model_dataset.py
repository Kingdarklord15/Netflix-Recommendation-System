"""Step 2. Drop users and movies with too little data, then number the rest 0, 1, 2, ...

The models work on a big grid with one row per user and one column per movie,
so each user and movie needs a row or column number.

Run:  python -m src.build_model_dataset
"""

import pandas as pd

from src.config import MIN_RATINGS_PER_MOVIE, MIN_RATINGS_PER_USER, PROCESSED_DIR


def filter_ratings(ratings, min_per_movie=MIN_RATINGS_PER_MOVIE, min_per_user=MIN_RATINGS_PER_USER):
    """Keep movies and users that have enough ratings to learn from."""
    movie_counts = ratings["movie_id"].value_counts()
    ratings = ratings[ratings["movie_id"].isin(movie_counts.index[movie_counts >= min_per_movie])]

    user_counts = ratings["user_id"].value_counts()
    return ratings[ratings["user_id"].isin(user_counts.index[user_counts >= min_per_user])]


def number_rows_and_columns(ratings, titles):
    """Add 'user' (row number) and 'movie' (column number). Also return the movie list."""
    movies = titles[titles["movie_id"].isin(ratings["movie_id"])]
    movies = movies.sort_values("movie_id").reset_index(drop=True)
    column_of = pd.Series(movies.index, index=movies["movie_id"])

    ratings = ratings.copy()
    ratings["movie"] = ratings["movie_id"].map(column_of).astype("int32")
    ratings["user"] = ratings["user_id"].astype("category").cat.codes.astype("int32")
    return ratings[["user", "movie", "rating", "date"]], movies


def main():
    ratings = pd.read_parquet(PROCESSED_DIR / "ratings.parquet")
    titles = pd.read_parquet(PROCESSED_DIR / "titles.parquet")

    dataset, movies = number_rows_and_columns(filter_ratings(ratings), titles)
    dataset.to_parquet(PROCESSED_DIR / "model_dataset.parquet", index=False)
    movies.to_parquet(PROCESSED_DIR / "movies.parquet", index=False)
    print(f"{len(dataset):,} ratings, {dataset['user'].nunique():,} users, {len(movies):,} movies.")


if __name__ == "__main__":
    main()
