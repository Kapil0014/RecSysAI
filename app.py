from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import json
from engine import Ranker, dataset, ROOT

movies, likes = dataset()
config = json.loads((ROOT/'evaluation.json').read_text())
ranker = Ranker(movies,likes,sorted(likes),config['ridge'])
lookup = {int(m['movieId']):i for i,m in enumerate(movies)}
genres = sorted({g for m in movies for g in m['genres'].split('|') if not g.startswith('(')})
popular = sorted(range(len(movies)),key=lambda i:-ranker.count[i])
app = FastAPI(title='RecSys AI',version='1.0')


class Profile(BaseModel):
    picks: list[int] = Field(default_factory=list,max_length=10)
    genre: str = ''
    mode: str = 'hybrid'


@app.get('/api/catalog')
def catalog():
    return dict(genres=genres,movies=[movies[i] for i in popular],metrics=config['metrics'])


@app.post('/api/recommend')
def recommend(profile: Profile):
    weights = {'hybrid':config['weights'],'popular':[0,0,1],'similar':[0,1,0],'ease':[1,0,0]}
    if profile.mode not in weights or profile.genre and profile.genre not in genres:
        raise HTTPException(422,'Unknown mode or genre')
    try:
        picks = list(dict.fromkeys(lookup[i] for i in profile.picks))
    except KeyError:
        raise HTTPException(422,'Unknown movie ID')
    w = weights[profile.mode] if picks else weights['popular']
    parts = ranker.parts(picks)
    rows = []
    for i in ranker.top(picks,w,genre=profile.genre,parts=parts):
        values = [round(float(a*b),5) for a,b in zip(w,parts[:,i])]
        rows.append(dict(**movies[i],likes=int(ranker.count[i]),components=values))
    return dict(results=rows,cold_start=not picks)


app.mount('/',StaticFiles(directory=ROOT/'static',html=True),name='web')
