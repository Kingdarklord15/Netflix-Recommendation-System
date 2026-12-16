"""Step 1. Read the raw Netflix Prize text files and keep a sample of whole users.

The raw files look like this (a movie id, a colon, then one line per rating):

    1:
    1488844,3,2005-09-06
    822109,5,2005-05-13

Run:  python -m src.preprocessing
"""

import pandas as pd

from src.config import KEEP_ONE_USER_IN, PROCESSED_DIR, RAW_DIR


def find_rating_files(raw_dir=RAW_DIR):
    """Find the rating files. Both common downloads of the dataset work."""
    kaggle_files = sorted(raw_dir.glob("combined_data_*.txt"))
    original_files = sorted(raw_dir.glob("training_set/mv_*.txt"))
    files = kaggle_files or original_files
    if not files:
        raise FileNotFoundError(
            f"No rating files in {raw_dir}. See 'Train it yourself' in the README."
        )
    return files


def read_ratings(files, keep_one_user_in=KEEP_ONE_USER_IN):
    """Read ratings line by line, keeping only the users in our sample.

    Customer ids were assigned at random by Netflix, so "every id that divides by 10"
    is a fair random sample of people.
    """
    users, movies, stars, dates = [], [], [], []
    movie_id = None

    for file in files:
        with open(file, encoding="utf-8") as lines:
            for line in lines:
                line = line.strip()
                if line.endswith(":"):
                    movie_id = int(line[:-1])
                    continue
                user_id, rating, date = line.split(",")
                user_id = int(user_id)
                if user_id % keep_one_user_in == 0:
                    users.append(user_id)
                    movies.append(movie_id)
                    stars.append(int(rating))
                    dates.append(date)

    return pd.DataFrame(
        {
            "user_id": pd.array(users, dtype="int32"),
            "movie_id": pd.array(movies, dtype="int16"),
            "rating": pd.array(stars, dtype="int8"),
            "date": pd.to_datetime(dates),
        }
    )


def read_titles(raw_dir=RAW_DIR):
    """Read movie id, year and title. Titles can contain commas, so split only twice."""
    path = next(raw_dir.glob("movie_titles.*"), None)
    if path is None:
        raise FileNotFoundError(f"movie_titles.csv is missing from {raw_dir}.")

    rows = []
    with open(path, encoding="latin-1") as lines:
        for line in lines:
            movie_id, year, title = line.strip().split(",", 2)
            rows.append((int(movie_id), 0 if year == "NULL" else int(year), title))
    return pd.DataFrame(rows, columns=["movie_id", "year", "title"])


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    print("Reading the raw ratings (about 100 million lines, this takes a few minutes)...")
    ratings = read_ratings(find_rating_files())
    ratings.to_parquet(PROCESSED_DIR / "ratings.parquet", index=False)
    print(f"Kept {len(ratings):,} ratings from {ratings['user_id'].nunique():,} users.")

    titles = read_titles()
    titles.to_parquet(PROCESSED_DIR / "titles.parquet", index=False)
    print(f"Saved {len(titles):,} movie titles.")


if __name__ == "__main__":
    main()
