import unittest
from scripts.request_policy_core import classify,replay_cap,select_cap,meets_quality

class RequestPolicyTests(unittest.TestCase):
    def test_routing_uses_supplied_request_and_metadata(self):
        m={'n_features':16,'minority_fraction':.5,'missing_fraction':0.,'has_categorical':False}
        r={'objective':'maximize','metric':'macro_f1','constraints':{}}
        self.assertEqual(classify(r,m),'maximize__numeric')
        self.assertEqual(classify(r,{**m,'missing_fraction':.01}),'maximize__structured')
        for b,t,expected in [(.7,.73,'target_modest__numeric'),(.95,.97,'target_stretch__numeric')]:
            self.assertEqual(classify({**r,'objective':'target','baseline_cv':b,'target_cv':t},m),expected)
        with self.assertRaises(ValueError):classify({**r,'objective':'target','target_cv':.9},m)
        with self.assertRaises(ValueError):classify({**r,'objective':'target','baseline_cv':.9,'target_cv':.99},m)
        with self.assertRaises(ValueError):classify({**r,'constraints':{'latency_ms':10}},m)

    def test_replay_includes_paid_rejections_but_not_future_score(self):
        results=[{'experiment_id':'init','status':'success','mean_cv_macro_f1':.7},
                 {'experiment_id':'one','status':'success','mean_cv_macro_f1':.8},
                 {'experiment_id':'two','status':'success','mean_cv_macro_f1':.99}]
        decisions=[{'source':'system','status':'executed','experiment_id':'init'},
                   {'source':'llm','status':'executed','experiment_id':'one','response_id':'r1'},
                   {'source':'llm','status':'executed','experiment_id':'two','response_id':'r3'}]
        calls=[{'status':'response','response_id':rid,'reserved_usd':.1,'upper_cost_usd':.02,'cost_usd':.01} for rid in ['r1','rejected','r3']]
        small=replay_cap(results,decisions,calls,.12)
        self.assertEqual(small['best_cv'],.8)
        self.assertEqual(small['allowed_calls'],2)
        self.assertAlmostEqual(small['cost_usd'],.02)
        self.assertEqual(replay_cap(results,decisions,calls,.14)['best_cv'],.99)
        self.assertIsNone(replay_cap(results,decisions,[{'status':'unknown'}],.14))

    def test_no_quality_no_budget_and_reference_is_not_optimum(self):
        self.assertIsNone(select_cap([{'cap_usd':.2,'usable':True,'quality_met':False}],[.2]))
        self.assertFalse(meets_quality(.8,{'objective':'target','target_cv':.9},.7))
        self.assertTrue(meets_quality(.81,{'objective':'maximize'},.82))
        evidence=[{'cap_usd':c,'usable':True,'quality_met':c>=.2} for c in [.12,.2,.3]]
        self.assertEqual(select_cap(evidence,[.3,.2,.12]),.2)


class ApplyPolicyTests(unittest.TestCase):
    def test_assigns_cap_without_running_an_experiment(self):
        from scripts.apply_request_budget import assign_budget
        policy={'status':'validated_pilot','classifier_version':'objective-data-v1','version':'fixture',
                'model':'fixture','max_ml_slots':24,'metadata_bounds':{'n_samples':[800,960],'n_features':[2,80],
                'minority_fraction':[.1,.5],'missing_fraction':[0,.15]},
                'groups':{'maximize__numeric':{'validated_cap_usd':.16}}}
        request={'objective':'maximize','metric':'macro_f1','constraints':{}}
        metadata={'n_samples':800,'n_features':16,'minority_fraction':.5,'missing_fraction':0.,'has_categorical':False}
        result=assign_budget(request,metadata,policy)
        self.assertEqual(result['session_cap_usd'],.16)
        with self.assertRaises(ValueError):assign_budget(request,{**metadata,'n_samples':5000},policy)
        with self.assertRaises(ValueError):assign_budget(request,{**metadata,'has_categorical':True},policy)

    def test_unvalidated_policy_is_never_applied(self):
        from scripts.apply_request_budget import assign_budget
        with self.assertRaises(ValueError):assign_budget({}, {}, {'status':'selected_on_training_only'})

if __name__=='__main__':unittest.main()
