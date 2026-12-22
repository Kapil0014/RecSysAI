import unittest
import numpy as np
from fastapi.testclient import TestClient
from app import app, ranker, config, likes
from engine import profiles, Ranker

client = TestClient(app)
seeds = [2571,260,1196,79132,589]

class TestRanking(unittest.TestCase):
    def test_home_and_catalog(self):
        self.assertIn('RecSys AI',client.get('/').text)
        self.assertEqual(len(client.get('/api/catalog').json()['movies']),9742)

    def test_fallback(self):
        data = client.post('/api/recommend',json={}).json()
        self.assertTrue(data['cold_start'])
        self.assertEqual(data['results'][0]['likes'],max(ranker.count))

    def test_filter_exclusions(self):
        for mode in ['hybrid','popular','similar','ease']:
            res = client.post('/api/recommend',json={'picks':seeds,'mode':mode,'genre':'Sci-Fi'})
            rows = res.json()['results']
            self.assertEqual(len(set(r['movieId'] for r in rows)),10)
            for r in rows:
                self.assertNotIn(int(r['movieId']),seeds)
                self.assertIn('Sci-Fi',r['genres'])

    def test_invalid(self):
        for data in [{'picks':[-1]},{'mode':'foo'},{'genre':'bar'},{'picks':seeds*3}]:
            self.assertEqual(client.post('/api/recommend',json=data).status_code,422)

    def test_splits(self):
        tr,va,te = profiles(likes)
        self.assertEqual([len(tr),len(va),len(te)],[config[k] for k in ['train','validation','test']])
        for picks,other in va+te:
            self.assertFalse(set(picks)&other)

    def test_dual_equals_dense(self):
        m = Ranker([{'genres':'Comedy'}]*4,{1:[1,2],2:[0,2,3]},[1,2],3)
        inv = np.linalg.inv(m.x.T@m.x+3*np.eye(4))
        dense = -inv / inv.diagonal()
        np.fill_diagonal(dense,0)
        dual = m.x.T @ m.coef
        np.fill_diagonal(dual,0)
        np.testing.assert_allclose(dual,dense,atol=1e-10)
