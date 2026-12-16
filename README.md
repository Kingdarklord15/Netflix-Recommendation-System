# Netflix Recommendation System

Rate a few films and get recommendations, with the reasons behind each one.
Built with Python and trained on real ratings from the Netflix Prize dataset.

![The home page, with a billboard and rows of recommended films](docs/images/home.png)

## Run it

You need Python 3.10 or newer. The trained model is included, so there is nothing to download.

```bash
git clone https://github.com/Kingdarklord15/Netflix-Recommendation-System.git
cd Netflix-Recommendation-System
pip install -r requirements.txt
uvicorn app.main:app
```

Open <http://localhost:8000> and pick a profile.

## What you can do

| | |
|---|---|
| **See why a film was picked.** Each title shows which of your ratings led to it. | ![Reasons behind a recommendation](docs/images/details.png) |
| **Explore the taste map.** The model was never told about genres. It placed films together because the same people like them. | ![Map of all titles](docs/images/map.png) |

The posters are drawn by code. The typeface comes from the film's decade, and the colour from its
place on the taste map.

## How it works

Three models score every film, and the scores are added together.

| Model | What it learns | Code |
|---|---|---|
| **EASE** | How much liking one film says about liking another | [`src/ease.py`](src/ease.py) |
| **SVD** | Hidden tastes, used to predict your stars | [`src/svd.py`](src/svd.py) |
| **Popularity** | How many people liked each film | [`src/popularity.py`](src/popularity.py) |

The mix is **dynamic**: it depends on how many films you have rated.

```text
score = EASE score + (SVD weight × predicted stars) + (popularity weight × share who liked it)
```

| Films you rated | SVD weight | Popularity weight |
|---|---|---|
| Fewer than 10 | 0.05 | 0.1 |
| 10 to 29 | 0.1 | 0.2 |
| 30 or more | 0.1 | 0 |

## Results

We tested on 2,500 people the models had never seen. We hid their latest 20% of ratings and asked
each model for 10 films. A pick counts as a hit if the person gave it 4 or 5 stars.

| Model | MAP@10 | People with at least one hit |
|---|---|---|
| UserCF | 0.026 | 23% |
| ItemCF | 0.034 | 27% |
| Popularity | 0.044 | 43% |
| SVD | 0.057 | 40% |
| Version 1 of this project (SVD + popularity) | 0.066 | 42% |
| EASE | 0.125 | 70% |
| **Dynamic hybrid (version 2)** | **0.130** | **70%** |

**The main lesson:** predicting stars well is not the same as recommending well. ItemCF is nearly
the best at guessing stars (error 0.853, against 0.851 for SVD), yet it recommends worse than plain
popularity.

Every number comes from `python -m src.evaluation`. See [`results/results.md`](results/results.md)
for all the scores.

## What changed from version 1

| Problem in version 1 | Fix |
|---|---|
| Four pipeline scripts were empty, so nothing could be reproduced | The full pipeline runs with one command |
| It sampled random rows, leaving a typical person with 2 ratings | It samples whole people, who typically have 98 |
| The README gave MAP@10 as 0.028 to 0.036, but the report measured 0.0028 to 0.0036 | Scores are written by a script |
| UserCF and ItemCF were tested on different ratings from SVD | Every model is tested on the same people and films |
| The app and the test used different popularity weights | Both load the same saved model |

Version 1 and version 2 scores in the results table were measured again on the new test. They can't
be compared with the numbers in the old report.

## Train it yourself

1. Download the Netflix Prize data from
   [Kaggle](https://www.kaggle.com/datasets/netflix-inc/netflix-prize-data) or the
   [Internet Archive](https://archive.org/details/nf_prize_dataset.tar).
2. Put `movie_titles.csv` (or `.txt`) in `data/raw/`, along with either the `combined_data_*.txt`
   files or the extracted `training_set` folder.
3. Run:

```bash
pip install -r requirements-dev.txt
python -m src.run_all     # every step, about 5 minutes
pytest                    # the tests
```

## Project structure

```text
app/
  main.py                  the web API
  profiles.py              the invented demo profiles
  static/                  the pages: plain HTML, CSS and JavaScript
src/
  config.py                every setting in one place
  preprocessing.py         step 1: read the raw files
  build_model_dataset.py   step 2: drop rare films and users
  train_test_split.py      step 3: set the test people aside
  train.py                 step 4: train and save the model
  evaluation.py            step 5: score every model
  averages.py, popularity.py, user_cf.py, item_cf.py, svd.py, ease.py, hybrid.py
                           one model per file
  recommend.py             use the trained model
models/                    the trained model (4 MB)
notebooks/eda.ipynb        a look at the data
tests/                     tests, with scores checked by hand
docs/GUIDE.md              the ideas explained, with interview questions
report/                    the report and slides for version 1
```

**Tools:** Python, NumPy, pandas, SciPy, FastAPI, HTML, CSS and JavaScript. No deep learning library
and no front-end build step.

## Limits

- The data ends in 2005, so newer films are missing.
- Only the 5,346 titles with at least 200 ratings in our sample are included.
- The model knows ratings only. It knows nothing about genre, cast or plot.
- For people with fewer than 10 ratings, we chose weights that keep picks personal. Another mix
  scored slightly higher in validation, but showed almost everyone the same famous films.

## Credits

Made by Keshav ([Kingdarklord15](https://github.com/Kingdarklord15)) and Manya Singhal
([manyasinghal06](https://github.com/manyasinghal06)).

Data: the Netflix Prize dataset, for research and non-commercial use. Its licence does not allow
sharing the ratings, so this repository holds only what the models learned. This project is not
made by, endorsed by or connected to Netflix.

EASE comes from Harald Steck,
[Embarrassingly Shallow Autoencoders for Sparse Data](https://arxiv.org/abs/1905.03375) (2019).
