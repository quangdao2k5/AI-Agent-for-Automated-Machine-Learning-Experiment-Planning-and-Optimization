import unittest,json
from dataclasses import replace
from scripts.matched_v1.data import BASE,bundle
from scripts.grounded_suite import read
from scripts.planning_v7.decision import build_request,validate_response
from scripts.planning_v7.repeated import aggregate
from src.schemas import ExperimentResult

class PlanningV7Tests(unittest.TestCase):
    def setUp(self):
        self.b=bundle(43,42);self.r=ExperimentResult.from_dict(read(BASE/'initial/openml_43_seed_42/result.json'))
        self.h=[aggregate(self.r.config,[self.r,self.r,self.r],0)]
    def test_repeat_aggregation_and_failure(self):
        a=self.h[0];self.assertEqual(len(a.cv_scores['macro_f1']),9)
        self.assertAlmostEqual(a.mean_cv_macro_f1,self.r.mean_cv_macro_f1)
        b=aggregate(self.r.config,[self.r,replace(self.r,status='error'),self.r],0)
        self.assertEqual(b.status,'error');self.assertIsNone(b.mean_cv_macro_f1)
    def test_no_metric_leak_and_bounds_not_rounded(self):
        a,sa,ca=build_request(self.h,self.b['metadata'],feedback=True)
        z,sz,cz=build_request(self.h,self.b['metadata'],feedback=False)
        self.assertEqual(sa,sz);self.assertEqual(a[0],z[0])
        ca['experiment_feedback']=None;ca['feedback_summary']=None;self.assertEqual(ca,cz)
        self.assertGreater(cz['continuous_bounds']['gaussian_nb']['var_smoothing']['low'],0)
        changed=[replace(self.h[0],mean_cv_macro_f1=.99,mean_train_macro_f1=.99,status='error',cv_scores={'macro_f1':[.99]*9})]
        self.assertEqual(z,build_request(changed,self.b['metadata'],feedback=False)[0])
    def test_config_and_reference_validation(self):
        _,schema,ctx=build_request(self.h,self.b['metadata'],feedback=True)
        d={k:'Hypothesis only' for k in ('hypothesis','rationale','expected_outcome','reflection','next_plan')}
        d.update(basis_ids=[self.r.experiment_id],config={'model_id':'gaussian_nb','hyperparameters':{'var_smoothing':1e-9},'preprocessing':{'numeric_imputation':'median','numeric_scaling':'standard'},'class_weight':None})
        cfg,_,a=validate_response(json.dumps(d),schema,ctx,self.h,dataset='openml_43',seed=42,experiment_id='new')
        self.assertEqual(cfg.model_id,'gaussian_nb');self.assertFalse(a['free_text_verified'])
        d['config']['hyperparameters']['var_smoothing']=999
        with self.assertRaises(ValueError):validate_response(json.dumps(d),schema,ctx,self.h,dataset='openml_43',seed=42,experiment_id='new')

if __name__=='__main__':unittest.main()
