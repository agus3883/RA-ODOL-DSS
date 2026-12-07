"""Mathematical unit fixtures only: no empirical or synthetic training data."""
import unittest
from ra_odol_candidate_v3 import moments,conformal_q,severity,rank_review
class Tests(unittest.TestCase):
    def test_shrinkage(self):
        glob,g=moments([0.,2.,4.,6.],["a","a","b","b"],2)
        self.assertEqual(glob[0],3)
        self.assertEqual(g["a"][0],2)
        self.assertEqual(g["b"][0],4)
    def test_positive_scale(self):self.assertGreater(moments([0.],["x"])[0][1],0)
    def test_quantile(self):self.assertEqual(conformal_q([1,2,3,4],.4),3)
    def test_insufficient_calibration(self):self.assertIsNone(conformal_q([1,2],.1))
    def test_severity(self):self.assertEqual(severity(0.,1.,[-1.,1.]),.5)
    def test_budget(self):
        a=[dict(id="a",lo=1,hi=2,utility=2),dict(id="b",lo=-1,hi=5,utility=1),dict(id="c",lo=2,hi=3,utility=3)]
        self.assertEqual(rank_review(a,2,.5),["b","c"])
        self.assertEqual(rank_review(a,2,0),["c","a"])
        self.assertEqual(rank_review(a,0,1),[])
    def test_invalid(self):
        with self.assertRaises(ValueError):rank_review([dict(id="a",lo=2,hi=1,utility=0)],1,0)
    def test_tie_and_duplicate(self):
        a=dict(id="a",lo=-1,hi=1,utility=1);b=dict(a,id="b")
        self.assertEqual(rank_review([b,a],1,0),["a"])
        with self.assertRaises(ValueError):rank_review([a,a],1,0)
if __name__=="__main__":unittest.main(verbosity=2)
