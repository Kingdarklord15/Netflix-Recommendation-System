"""Every path and setting in one place. Change a number here and re-run the pipeline."""

from pathlib import Path

# ---------- Folders ----------
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"  # the Netflix Prize files you download
PROCESSED_DIR = ROOT / "data" / "processed"  # made by our scripts
MODEL_DIR = ROOT / "models"  # the trained model that the web app loads
RESULTS_DIR = ROOT / "results"  # every score shown in the README and the app

# ---------- Data ----------
# Keep every 10th customer, with ALL of their ratings. Sampling whole people keeps each
# person's taste in one piece. Sampling random rows would leave most people with 1 or 2 ratings.
KEEP_ONE_USER_IN = 10
MIN_RATINGS_PER_USER = 20
MIN_RATINGS_PER_MOVIE = 200

# ---------- Train / validation / test ----------
VALIDATION_USERS = 2_500  # used to choose settings
TEST_USERS = 2_500  # used once, for the final scores
HIDDEN_SHARE = 0.2  # we hide each test user's most recent 20% of ratings

# ---------- What counts as a good recommendation ----------
LIKED = 4  # a hidden movie is a "hit" if the user gave it 4 or 5 stars
TOP_K = 10

SEED = 42
