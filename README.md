# RecSys AI · Five films to a shortlist

Choose five films and explore ten recommendations. Compare collaborative filtering with genre similarity and popularity on the same profile. Open a score breakdown to see how much each signal contributed. No keys, external services or GPU required.

![RecSys AI showing a sci-fi profile, recommendations and score breakdown](demo.png)

## Run the browser edition

The [web folder](web) contains the model and the standalone interface. From the repository root, run the command below and open [localhost:8080](http://127.0.0.1:8080/). Try the sci-fi profile or search for a favorite. The browser scores movies locally using the exported dual matrix and catalog. No API server is needed for this edition.

```sh
python -m http.server 8080 --bind 127.0.0.1 --directory web
```

## Run the Python API and interface

From this folder in a Python 3.12 virtual environment run

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open [the app](http://127.0.0.1:8000/) or [interactive API](http://127.0.0.1:8000/docs). First load fits the serving model from the bundled data in memory. If linear algebra startup is slow, set OPENBLAS_NUM_THREADS to 1 before starting Python.

## Demo for an interview

1. Start empty. The first screen uses the count of ratings at least four stars. Point out that this fallback works without user history.
2. Try the sci-fi profile. Change the method to Popularity, then Hybrid. Selected films stay excluded in every mode.
3. Filter to Sci-Fi and open a score breakdown. Genre matches explain some picks while co-likes can cross genres. Components are additive ranking contributions, not probabilities.
4. Reset and choose a less popular title. Little collaborative evidence increases reliance on the remaining signals. No ratings or profiles are persisted by the app.

## Architecture and evaluation

The engine converts ratings of four stars or higher to implicit likes. Collaborative scores come from [Harald Steck's EASE model](https://arxiv.org/abs/1905.03375). A ridge regression predicts each film from other liked films with the self coefficient fixed to zero. A dual solve uses a user-sized matrix instead of a dense 9,742 × 9,742 inverse. The unit tests check this against a small direct inverse.

The model adds 65% normalized collaborative score, 15% average cosine similarity of binary genre vectors and 20% normalized popularity. The first and third components use their respective maximum as scale. EASE coefficients can be negative. Genre filtering is applied after scoring.

Run `python engine.py` to rebuild [evaluation.json](evaluation.json), then restart the API. Reproduction uses NumPy seed 42. Of 610 users, 609 had a positive event. Randomly reserve 100 users each for validation and testing before fitting on 409 others. Retain profiles with at least ten likes in the two reserved groups. Reveal five random likes and score the remaining positives against the full catalog excluding those five. Validation selected ridge 300 and the hybrid weights by mean NDCG@10 over 88 profiles. Results below use 95 separate test profiles.

| Ranker | Hit rate@10 | Recall@10 | NDCG@10 |
| --- | ---: | ---: | ---: |
| Popularity | 0.853 | 0.0717 | 0.3757 |
| EASE | 0.937 | 0.0906 | 0.4133 |
| Hybrid | 0.926 | 0.0966 | 0.4392 |

The hybrid improved NDCG@10 by 16.9% relative to popularity. EASE alone hit at least one relevant film for one more profile. Choose the metric to match the goal. Hit rate measures whether any target appeared. Recall measures the share of all hidden likes recovered. NDCG rewards placing hits near the top. Metrics are means across users.

## Limits and next experiments

This is an offline reconstruction experiment with a small 2018 development snapshot. Randomly hiding likes does not simulate future traffic. Unrated items are treated as irrelevant, so exposure bias matters. No experiment measures engagement or revenue. The demo refits on all 609 positive profiles after evaluation. Its live ranks can differ from evaluation ranks. Next experiments should measure catalog coverage and use a global time cutoff and repeated user splits.

## Data and credit

GroupLens MovieLens latest-small includes 100,836 ratings from 610 users across a catalog of 9,742 films. The unmodified [snapshot](https://files.grouplens.org/datasets/movielens/ml-latest-small.zip) is redistributed with its original [terms](MOVIELENS.txt) for research. Commercial or revenue-bearing use requires prior permission. No endorsement is implied.

F. Maxwell Harper and Joseph A. Konstan. 2015. [The MovieLens Datasets: History and Context](https://doi.org/10.1145/2827872). ACM Transactions on Interactive Intelligent Systems 5(4).
