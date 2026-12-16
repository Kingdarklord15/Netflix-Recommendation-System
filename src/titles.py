"""Tidy up DVD titles.

The dataset lists DVDs, so one film can appear several times ("Widescreen", "Extended Edition").
The app shows each film once.
"""

import re

EDITION = re.compile(
    r"(:|\s)\s*\(?(the )?(widescreen|full-?screen|extreme|extended|special|collector's|deluxe|"
    r"ultimate|platinum|anniversary|restored|limited|superbit|bonus material|director's cut|"
    r"unrated|\d+th anniversary)( edition| version| cut)?\)?(?=$|:)",
    re.IGNORECASE,
)


def clean_title(title):
    """'Shrek (Full-screen)' -> 'Shrek'."""
    return EDITION.sub("", title).strip(" :") or title


def same_film_key(title):
    """Two editions of one film get the same key."""
    return re.sub(r"^the |[^a-z0-9]", "", clean_title(title).lower())


def one_per_film(movies, titles, skip=()):
    """Keep the first edition of each film, and drop films that are in 'skip'."""
    used = {same_film_key(titles[movie]) for movie in skip}
    kept = []
    for movie in movies:
        key = same_film_key(titles[movie])
        if key not in used:
            used.add(key)
            kept.append(movie)
    return kept
