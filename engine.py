"""Few-shot movie ranking with EASE, genre similarity and popularity."""
from pathlib import Path
import csv, zipfile, io, hashlib, json
import numpy as np

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / 'ml-latest-small.zip'
DIGEST = '696d65a3dfceac7c45750ad32df2c259311949efec81f0f144fdfb91ebc9e436'


def dataset():
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('Unexpected MovieLens snapshot')
    with zipfile.ZipFile(ARCHIVE) as z:
        def rows(table):
            with z.open('ml-latest-small/' + table + '.csv') as f:
                yield from csv.DictReader(io.TextIOWrapper(f, encoding='utf-8'))
        movies = list(rows('movies'))
        idx = {m['movieId']: i for i, m in enumerate(movies)}
        likes = {}
        for row in rows('ratings'):
            if float(row['rating']) >= 4:
                likes.setdefault(int(row['userId']), []).append(idx[row['movieId']])
    return movies, likes


def features(movies):
    tags = [set(m['genres'].split('|')) - {'(no genres listed)'} for m in movies]
    names = sorted(set.union(*tags))
    a = np.array([[g in t for g in names] for t in tags], dtype=float)
    return a / np.maximum(np.linalg.norm(a,axis=1,keepdims=True), 1)


def normalize(x):
    return x / max(float(x.max()), 1e-9)


class Ranker:
    def __init__(self, movies, likes, users, ridge=100):
        self.movies = movies
        self.genres = features(movies)
        self.x = np.zeros((len(users),len(movies)))
        for u, uid in enumerate(users):
            self.x[u,likes[uid]] = 1
        self.count = self.x.sum(axis=0)
        self.pop = normalize(self.count)
        # Woodbury form avoids a dense movie-by-movie inverse.
        solved = np.linalg.solve(self.x @ self.x.T + ridge*np.eye(len(users)), self.x)
        self.coef = solved / (1 - (solved*self.x).sum(axis=0))

    def parts(self, picks):
        if not picks:
            return np.stack([self.pop]*3)
        cf = self.x[:,picks].sum(axis=1) @ self.coef
        cf[picks] = 0
        genre = self.genres @ self.genres[picks].mean(axis=0)
        return np.stack([normalize(cf), genre, self.pop])

    def top(self, picks, weights, k=10, genre=None, parts=None):
        parts = self.parts(picks) if parts is None else parts
        scores = np.asarray(weights) @ parts
        scores[picks] = -np.inf
        if genre:
            scores[[genre not in m['genres'].split('|') for m in self.movies]] = -np.inf
        best = np.argsort(-scores,kind='stable')[:k]
        return [int(i) for i in best if np.isfinite(scores[i])]


def profiles(likes):
    rng = np.random.default_rng(42)
    ids = rng.permutation(sorted(likes)).tolist()
    def holdout(group):
        for uid in group:
            items = rng.permutation(likes[uid]).tolist()
            if len(items) >= 10:
                yield items[:5], set(items[5:])
    return ids[200:], list(holdout(ids[:100])), list(holdout(ids[100:200]))


def evaluate(model, cases, variants):
    discount = 1 / np.log2(np.arange(2,12))
    results = {key: [] for key in variants}
    for seeds, truth in cases:
        p = model.parts(seeds)
        for key,w in variants.items():
            top = model.top(seeds,w,parts=p)
            hits = np.array([i in truth for i in top])
            results[key].append([hits.any(), hits.sum()/len(truth),
                                 hits @ discount / discount[:len(truth)].sum()])
    return {key:dict(zip(['hit@10','recall@10','ndcg@10'],np.mean(r,axis=0).tolist()))
            for key,r in results.items()}


def benchmark():
    movies, likes = dataset()
    train, val, test = profiles(likes)
    variants = {'popularity':[0,0,1], 'genre':[0,1,0], 'ease':[1,0,0],
                'blend1':[.85,.10,.05], 'blend2':[.65,.15,.20], 'blend3':[.7,.05,.25]}
    trials = {}
    for ridge in (30,100,300):
        model = Ranker(movies,likes,train,ridge)
        trials[ridge] = evaluate(model,val,variants)
    ridge, name = max(((r,n) for r in trials for n in variants),
                      key=lambda x: trials[x[0]][x[1]]['ndcg@10'])
    model = Ranker(movies,likes,train,ridge)
    final = evaluate(model,test,{'popularity':variants['popularity'],'ease':variants['ease'],
                                 'selected':variants[name]})
    result = dict(train=len(train),validation=len(val),test=len(test),ridge=ridge,
                  selected=name,weights=variants[name],metrics=final,trials=trials)
    (ROOT/'evaluation.json').write_text(json.dumps(result,indent=2))
    print(name,ridge,len(train),len(val),len(test),final)


if __name__ == '__main__':
    benchmark()
