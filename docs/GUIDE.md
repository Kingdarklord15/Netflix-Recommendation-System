# Study guide

Read this to understand the project well enough to explain it.

## Read the code in this order

1. `src/config.py`: the settings
2. `src/train_test_split.py`: how we keep the test fair
3. `src/metrics.py`: what a good score means
4. `src/averages.py`, then `src/svd.py`: predicting stars
5. `src/ease.py`: finding related films
6. `src/hybrid.py`: putting them together
7. `app/main.py`: serving it

Every model has the same shape: `fit(ratings)` learns, and `rank_scores(history)` scores every film
for someone with that history.

## The ideas

**Averages.** Some films are better liked, and some people are generous. Remove both effects first.
What is left, the "surprise", is a person's real taste.

**SVD.** Give each person and each film 50 numbers. Multiply them together to predict the surprise.
We learn them by turns: fix the films and solve for people, then fix the people and solve for films.

**EASE.** Build a table of which films are liked together, then invert it. The inverse separates
direct links from indirect ones. *Toy Story* and *The Godfather* are both popular, so many people
like both, but liking one says little about the other.

**Penalty.** Both models add a number that pulls weights towards zero. Without it they would
memorise the training data.

## Interview questions

**Why split by person, not by rating?**
A new visitor is someone the model has never seen. Testing on unseen people copies that.

**Why hide the latest ratings, not random ones?**
In real use we predict the future from the past. Random hiding would let the model see the future.

**Why use MAP@10 as well as RMSE?**
RMSE measures star guesses on films people chose to rate. Visitors only see the top of the list,
and MAP@10 measures that list.

**Why do UserCF and ItemCF rank so badly here?**
We rank by predicted stars, as version 1 did. That favours niche films with a few glowing ratings,
which most people never watch. Adding up similarities instead works much better, and that is close
to what EASE does.

**How can the app learn a new person's taste instantly?**
The film side is already learned. EASE only adds up rows of a table. SVD solves one small equation
with 50 unknowns.

**How were the settings chosen?**
On 2,500 validation people. The test people were kept for the final scores. They were scored a
second time after we fixed the new-visitor test, which had counted films a person rated in between
as misses. The hybrid weights were then chosen again, using validation people only.

**What would you improve next?**
Use the date of each rating, because tastes change. Add genres and cast, so films with few ratings
can be recommended too. Test with real visitors.

## Known weak points

- Other people's ratings in the training data can be newer than a test person's history, so a
  little information about the future leaks in.
- A film someone never rated counts as a miss, even if they would have loved it. Real quality is
  probably higher than the scores suggest.
