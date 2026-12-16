"""Run the whole pipeline, from the raw files to the final scores.

Run:  python -m src.run_all
"""

from src import build_model_dataset, evaluation, preprocessing, train, train_test_split

if __name__ == "__main__":
    for step in (preprocessing, build_model_dataset, train_test_split, train, evaluation):
        print(f"\n=== {step.__name__} ===")
        step.main()
