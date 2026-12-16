"""Step 5. Score every model on the same test users and write the results.

Run:  python -m src.evaluation
"""

import json

import pandas as pd

from src.averages import Averages
from src.config import PROCESSED_DIR, RESULTS_DIR
from src.hybrid import OriginalHybrid
from src.item_cf import ItemCF
from src.metrics import ranking_metrics, rmse, top_k
from src.popularity import Popularity
from src.recommend import load_model
from src.train_test_split import load_holdout, load_train
from src.user_cf import UserCF

HISTORY_SIZES = [1, 3, 5, 10, 20, 40]  # for the new-visitor test


def score_ranking(model, history, hidden, already_seen):
    return ranking_metrics(top_k(model.rank_scores(history), already_seen), hidden)


def markdown_table(table):
    rows = [list(table.columns), ["---"] * len(table.columns), *table.values.tolist()]
    return "\n".join("| " + " | ".join(str(cell) for cell in row) + " |" for row in rows)


def main():
    movies = pd.read_parquet(PROCESSED_DIR / "movies.parquet")
    n_movies = len(movies)
    train = load_train(n_movies)
    history, hidden = load_holdout("test", n_movies)

    hybrid, _ = load_model()  # exactly the file the app uses
    user_cf, item_cf = UserCF().fit(train), ItemCF().fit(train)
    star_models = {
        "Averages only": Averages().fit(train),
        "UserCF": user_cf,
        "ItemCF": item_cf,
        "SVD": hybrid.svd,
    }
    ranking_models = {
        "Popularity": Popularity().fit(train),
        "UserCF": user_cf,
        "ItemCF": item_cf,
        "SVD": hybrid.svd,
        "Original hybrid (v1)": OriginalHybrid(hybrid.svd).fit(train),
        "EASE": hybrid.ease,
        "Dynamic hybrid (v2)": hybrid,
    }

    stars = {name: rmse(m.predict_stars(history), hidden) for name, m in star_models.items()}
    ranking = {
        name: score_ranking(m, history, hidden, history) for name, m in ranking_models.items()
    }

    new_visitor = {name: [] for name in ranking if name not in ("UserCF", "ItemCF")}
    for size in HISTORY_SIZES:
        short_history, _ = load_holdout("test", n_movies, first_n=size)
        for name in new_visitor:
            # Still skip everything the user had already rated: it can't be in the hidden part.
            result = score_ranking(ranking_models[name], short_history, hidden, history)
            new_visitor[name].append(result["map"])

    results = {
        "dataset": {
            "ratings": int(pd.read_parquet(PROCESSED_DIR / "model_dataset.parquet").shape[0]),
            "train_users": train.shape[0],
            "test_users": history.shape[0],
            "movies": n_movies,
            "hidden_ratings": int(hidden.nnz),
        },
        "rmse": stars,
        "ranking": ranking,
        "new_visitor": {"ratings_given": HISTORY_SIZES, "map": new_visitor},
    }
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "results.json").write_text(json.dumps(results, indent=2) + "\n")

    star_table = pd.DataFrame({"Model": stars.keys(), "RMSE": [f"{v:.3f}" for v in stars.values()]})
    ranking_table = pd.DataFrame(
        {
            "Model": ranking.keys(),
            "MAP@10": [f"{r['map']:.3f}" for r in ranking.values()],
            "NDCG@10": [f"{r['ndcg']:.3f}" for r in ranking.values()],
            "Users with a hit": [f"{r['hit_rate']:.0%}" for r in ranking.values()],
            "Catalogue shown": [f"{r['coverage']:.0%}" for r in ranking.values()],
        }
    )
    ranking_table.to_csv(RESULTS_DIR / "model_comparison.csv", index=False)
    report = (
        "# Results\n\nWritten by `python -m src.evaluation`.\n\n"
        f"## Predicting stars (lower is better)\n\n{markdown_table(star_table)}\n\n"
        f"## Top 10 recommendations (higher is better)\n\n{markdown_table(ranking_table)}\n"
    )
    (RESULTS_DIR / "results.md").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
