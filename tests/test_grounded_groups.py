import copy
import json
import unittest
import warnings
from pathlib import Path
from unittest.mock import patch
import numpy as np
from sklearn.svm import SVC
from scripts.grounded_groups import classify,fit_boundaries,relative_gap,VERSION,GROUPS
from scripts import grounded_extension as ext
from scripts.freeze_grounded_cases import collect_rows,make_entries

META={'n_features':8,'minority_fraction':.3,'missing_fraction':0.,'has_categorical':False}


def entry(dataset, gap, structured=False, seed=42):
    return {'request':{'request_id':f'{dataset}_{seed}', 'dataset':dataset,'seed':seed,'role':'calibration',
            'objective':'reach_target','metric':'mean_cv_macro_f1','baseline_cv':.5,'target_cv':.5+.5*gap},
            'metadata':{**META,'n_features':40 if structured else 8}}


class GroundedGroupTests(unittest.TestCase):
    def entries(self):
        return [entry('a',.125),entry('b',.375),entry('c',.25,True),entry('d',.75,True)]

    def test_dataset_weighting_and_no_validation_fit(self):
        es=self.entries();fit=fit_boundaries(es)
        self.assertEqual(fit['boundaries'],{'numeric':.25,'structured':.5})
        es += [entry('a',.125,seed=i) for i in range(50,150)]
        self.assertEqual(fit_boundaries(es)['boundaries'],fit['boundaries'])
        v=entry('validation',.9);v['request']['role']='validation'
        with self.assertRaisesRegex(ValueError,'Validation'):fit_boundaries(es+[v])
        with self.assertRaisesRegex(ValueError,'Repeated'):fit_boundaries(es+[es[0]])

    def test_all_six_routes_and_no_point_four_cutoff(self):
        p=fit_boundaries(self.entries());groups=set()
        for structured in (False,True):
            for gap in (.125,1.):
                e=entry('x',gap,structured);groups.add(classify(e['request'],e['metadata'],p))
            e=entry('x',.125,structured);e['request']['objective']='maximize';del e['request']['target_cv']
            groups.add(classify(e['request'],e['metadata'],p))
        self.assertEqual(groups,set(GROUPS))
        e=entry('x',.5,True)
        self.assertEqual(classify(e['request'],e['metadata'],p),'target_lower_gap__structured')

    def test_bad_inputs_and_outcomes_cannot_route(self):
        p=fit_boundaries(self.entries());e=entry('x',.25)
        for field,value in [('target_cv',float('nan')),('target_cv',True),('target_cv',.5),
                            ('target_cv',1.01),('cost_usd',.1),('witness_config',{}),('constraints',{})]:
            with self.assertRaises(ValueError):classify({**e['request'],field:value},e['metadata'],p)
        for changes in [{'has_categorical':True},{'n_features':True},{'minority_fraction':.7},
                        {'missing_fraction':float('nan')},{'llm_success':True}]:
            with self.assertRaises(ValueError):classify(e['request'],{**e['metadata'],**changes},p)
        bad=copy.deepcopy(p);bad['boundaries']['numeric']=float('nan')
        with self.assertRaises(ValueError):classify(e['request'],e['metadata'],bad)
        maxreq={**e['request'],'objective':'maximize'}
        with self.assertRaises(ValueError):relative_gap(maxreq)
        del maxreq['target_cv'];maxreq['baseline_cv']=1.
        self.assertIsNone(relative_gap(maxreq))

    def test_reject_under_supported_calibration(self):
        with self.assertRaisesRegex(ValueError,'two calibration datasets'):fit_boundaries(self.entries()[:-1])

    def test_svc_default_alias_really_disables_probability(self):
        X=np.array([[0,0],[0,1],[1,0],[1,1],[2,1],[2,2]]);y=[0,0,0,1,1,1]
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',FutureWarning)
            a=SVC().fit(X,y);b=SVC(probability=False).fit(X,y)
        self.assertFalse(a._effective_probability)
        np.testing.assert_array_equal(a.predict(X),b.predict(X))
        np.testing.assert_allclose(a.decision_function(X),b.decision_function(X))
        c,_=ext.compile_reference(10588014,37,['x'],42)
        self.assertEqual(c.model_id,'svc')

    def test_source_probability_and_extra_steps_not_silently_changed(self):
        original=ext.read
        def altered(path):
            obj=original(path)
            if path.name=='run_10588014.json':
                for p in obj['run']['parameter_setting']:
                    if p['name']=='probability':p['value']='true'
            return obj
        with patch.object(ext,'read',side_effect=altered):
            with self.assertRaisesRegex(ValueError,'probability'):ext.compile_reference(10588014,37,['x'],42)

    def test_real_suite_has_witnesses_without_solution_in_public_requests(self):
        rows,_=collect_rows();entries,private=make_entries(rows)
        p=fit_boundaries([e for e in entries if e['request']['role']=='calibration'])
        self.assertEqual(len(entries),64)
        self.assertEqual(sum(e['request']['objective']=='reach_target' for e in entries),31)
        for role in ('calibration','validation'):
            es=[e for e in entries if e['request']['role']==role]
            self.assertEqual({classify(e['request'],e['metadata'],p) for e in es},set(GROUPS))
        refs={r['request_id']:r for r in private}
        for e in entries:
            r=e['request'];w=refs[r['request_id']]
            self.assertFalse({'model_id','hyperparameters','source','reference'} & r.keys())
            if r['objective']=='reach_target':
                self.assertEqual(r['target_cv'],w['reference']['witness_cv'])
                self.assertGreater(r['target_cv'],r['baseline_cv'])
            else:self.assertGreaterEqual(w['reference_cv'],r['baseline_cv'])


if __name__=='__main__':unittest.main()
