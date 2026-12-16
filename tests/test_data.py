"""The data steps: reading, filtering and splitting."""

import pandas as pd

from src.build_model_dataset import filter_ratings, number_rows_and_columns
from src.preprocessing import read_ratings, read_titles
from src.titles import clean_title, one_per_film
from src.train_test_split import hide_latest_ratings, split_users, to_matrix


def test_read_ratings_keeps_whole_users(tmp_path):
    file = tmp_path / "mv_1.txt"
    file.write_text("1:\n10,3,2005-09-06\n11,5,2005-05-13\n2:\n10,4,2005-10-19\n")
    ratings = read_ratings([file], keep_one_user_in=10)
    assert ratings["user_id"].tolist() == [10, 10]
    assert ratings["movie_id"].tolist() == [1, 2]
    assert ratings["rating"].tolist() == [3, 4]


def test_read_titles_handles_commas_and_missing_years(tmp_path):
    (tmp_path / "movie_titles.csv").write_text("1,2001,Monsters, Inc.\n2,NULL,Mystery\n")
    titles = read_titles(tmp_path)
    assert titles["title"].tolist() == ["Monsters, Inc.", "Mystery"]
    assert titles["year"].tolist() == [2001, 0]


def test_filter_and_number():
    ratings = pd.DataFrame(
        {"user_id": [7, 7, 9, 9, 5], "movie_id": [30, 40, 30, 40, 50], "rating": 4, "date": "2005"}
    )
    titles = pd.DataFrame({"movie_id": [30, 40, 50], "year": 2000, "title": ["A", "B", "C"]})
    kept = filter_ratings(ratings, min_per_movie=2, min_per_user=2)
    dataset, movies = number_rows_and_columns(kept, titles)
    assert movies["title"].tolist() == ["A", "B"]
    assert dataset["movie"].tolist() == [0, 1, 0, 1]
    assert dataset["user"].tolist() == [0, 0, 1, 1]


def test_split_groups_share_no_users():
    dataset = pd.DataFrame({"user": range(10), "movie": 0, "rating": 3})
    groups = split_users(dataset, validation_users=2, test_users=3)
    sizes = {name: len(rows) for name, rows in groups.items()}
    assert sizes == {"test": 3, "validation": 2, "train": 5}
    assert set(pd.concat(groups.values())["user"]) == set(range(10))


def test_hidden_ratings_are_the_latest():
    dates = pd.date_range("2005-01-01", periods=10)
    ratings = pd.DataFrame({"user": 1, "movie": range(10), "rating": 4, "date": dates})
    result = hide_latest_ratings(ratings, hidden_share=0.2)
    assert result.loc[result["hidden"], "movie"].tolist() == [8, 9]


def test_to_matrix():
    ratings = pd.DataFrame({"user": [5, 5, 8], "movie": [0, 2, 1], "rating": [4, 1, 5]})
    assert to_matrix(ratings, 3).toarray().tolist() == [[4, 0, 1], [0, 5, 0]]


def test_titles():
    assert clean_title("Shrek (Full-screen)") == "Shrek"
    assert clean_title("Aliens: Collector's Edition") == "Aliens"
    assert clean_title("The Matrix") == "The Matrix"
    titles = ["Shrek (Full-screen)", "Shrek (Widescreen)", "Shrek 2", "Big"]
    assert one_per_film([0, 1, 2, 3], titles, skip=[3]) == [0, 2]
