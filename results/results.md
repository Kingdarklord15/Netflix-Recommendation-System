# Results

Written by `python -m src.evaluation`.

## Predicting stars (lower is better)

| Model | RMSE |
| --- | --- |
| Averages only | 0.914 |
| UserCF | 0.864 |
| ItemCF | 0.853 |
| SVD | 0.851 |

## Top 10 recommendations (higher is better)

| Model | MAP@10 | NDCG@10 | Users with a hit | Catalogue shown |
| --- | --- | --- | --- | --- |
| Popularity | 0.044 | 0.094 | 43% | 2% |
| UserCF | 0.026 | 0.053 | 23% | 6% |
| ItemCF | 0.034 | 0.066 | 27% | 11% |
| SVD | 0.057 | 0.106 | 40% | 13% |
| Original hybrid (v1) | 0.066 | 0.118 | 42% | 12% |
| EASE | 0.125 | 0.223 | 70% | 22% |
| Dynamic hybrid (v2) | 0.130 | 0.229 | 70% | 20% |
