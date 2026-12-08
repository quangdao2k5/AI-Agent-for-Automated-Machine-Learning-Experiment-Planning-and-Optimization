import unittest
from scripts.selection_v4.study import prefix,points_from,mean_by_dataset_seed


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.points=[dict(calls=1,accepted=1,best_cv=.7,upper_usd=.002,known_usd=.001,admission_cap_usd=.008),
                     dict(calls=2,accepted=1,best_cv=.7,upper_usd=.004,known_usd=.003,admission_cap_usd=.011),
                     dict(calls=3,accepted=2,best_cv=.9,upper_usd=.006,known_usd=.005,admission_cap_usd=.012)]
    def test_target_stops_on_first_hit(self):
        r=prefix(self.points,.6,{'cap_usd':.02,'target':.7})
        self.assertEqual(r['calls'],1);self.assertTrue(r['hit'])
    def test_rejected_request_can_exhaust_budget(self):
        r=prefix(self.points,.6,{'cap_usd':.01,'target':.9})
        self.assertEqual(r['calls'],1);self.assertFalse(r['hit']);self.assertEqual(r['reason'],'budget')
    def test_no_resurrection_after_large_quote(self):
        pts=self.points[:2]+[{**self.points[2],'admission_cap_usd':.009}]
        self.assertEqual(prefix(pts,.6,{'cap_usd':.01,'target':None})['calls'],1)
    def test_cap_boundary_inclusive(self):
        self.assertEqual(prefix(self.points,.6,{'cap_usd':.012,'target':None})['calls'],3)
    def test_seed_and_dataset_balance(self):
        rows=[dict(data_id=1,seed=1,x=1.)]*9+[dict(data_id=1,seed=2,x=0.),dict(data_id=2,seed=1,x=0.)]
        self.assertEqual(mean_by_dataset_seed(rows,'x'),.25)
    def test_unknown_hold_no_gain(self):
        st={'results':[{'mean_cv_macro_f1':.6}],'events':[{'status':'requesting'}]}
        pts=points_from(st,[{'status':'unknown','reserved_usd':.008}])
        self.assertEqual(pts[0]['upper_usd'],.008);self.assertEqual(pts[0]['known_usd'],0);self.assertEqual(pts[0]['accepted'],0)
    def test_empty_history_maximize_remains_active(self):
        self.assertFalse(prefix([],.6,{'cap_usd':.01,'target':None})['closed'])


if __name__=='__main__':unittest.main()
