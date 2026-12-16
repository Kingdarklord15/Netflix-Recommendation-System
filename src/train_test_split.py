"""Step 3. Split the users into train, validation and test groups.

We split by PERSON, not by rating. The models never see a test user during training,
which is exactly what happens when a new visitor opens the app.

For each validation or test user:
    history = their earlier ratings   -> shown to the model
    hidden  = their latest 20%        -> the model has to guess these

Run:  python -m src.train_test_split
"""

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix

from src.config import HIDDEN_SHARE, PROCESSED_DIR, SEED, TEST_USERS, VALIDATION_USERS


def split_users(dataset, validation_users=VALIDATION_USERS, test_users=TEST_USERS, seed=SEED):
    """Shuffle the users and cut them into three groups that share nobody."""
    users = np.random.default_rng(seed).permutation(dataset["user"].unique())
    groups = {
        "test": users[:test_users],
        "validation": users[test_users : test_users + validation_users],
        "train": users[test_users + validation_users :],
    }
    return {name: dataset[dataset["user"].isin(ids)] for name, ids in groups.items()}


def hide_latest_ratings(ratings, hidden_share=HIDDEN_SHARE, seed=SEED):
    """Number each user's ratings from oldest to newest and mark the newest ones as hidden."""
    # Shuffle first, so ratings made on the same day end up in a random order.
    ratings = ratings.sample(frac=1, random_state=seed)
    ratings = ratings.sort_values(["user", "date"], kind="stable").reset_index(drop=True)

    by_user = ratings.groupby("user")["movie"]
    ratings["position"] = by_user.cumcount()
    ratings["hidden"] = ratings["position"] >= by_user.transform("size") * (1 - hidden_share)
    return ratings


def to_matrix(ratings, n_movies):
    """Turn a ratings table into a sparse grid: rows are users, columns are movies."""
    rows = ratings["user"].astype("category").cat.codes
    stars = ratings["rating"].astype("float32")
    return csr_matrix((stars, (rows, ratings["movie"])), shape=(rows.max() + 1, n_movies))


def load_train(n_movies):
    return to_matrix(pd.read_parquet(PROCESSED_DIR / "train.parquet"), n_movies)


def load_holdout(name, n_movies, first_n=None):
    """Load 'validation' or 'test' as (history, hidden).

    first_n keeps only each user's first few ratings, to imitate a brand-new visitor.
    """
    ratings = pd.read_parquet(PROCESSED_DIR / f"{name}.parquet")
    shown = ratings[~ratings["hidden"]]
    if first_n is not None:
        shown = shown[shown["position"] < first_n]
    return to_matrix(shown, n_movies), to_matrix(ratings[ratings["hidden"]], n_movies)


def main():
    dataset = pd.read_parquet(PROCESSED_DIR / "model_dataset.parquet")
    for name, ratings in split_users(dataset).items():
        if name != "train":
            ratings = hide_latest_ratings(ratings)
        ratings.to_parquet(PROCESSED_DIR / f"{name}.parquet", index=False)
        print(f"{name:<11}{ratings['user'].nunique():>7,} users {len(ratings):>11,} ratings")


if __name__ == "__main__":
    main()
