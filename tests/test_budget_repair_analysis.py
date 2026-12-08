import copy
import unittest
from scripts.budget_repair_v4.analysis import trajectory,first_hit,replay_at_cap,weighted_rate,fit_group
from scripts.selection_v2.guard import quote


def fixture():
    model={'id':'gpt-5-mini-2025-08-07','input':.25,'cached':.025,'output':2.,'context':58192}
    profile={'model':model['id'],'encoding':'o200k_base','overhead_tokens':0}
    c={'model':model,'input_profile':profile,'normal_output_tokens':4000,'repair_output_tokens':2000}
    messages=[{'role':'user','content':'test'}];schema={'type':'object','properties':{},'additionalProperties':False,'required':[]}
    q=quote(messages,schema,{'model':model,'max_output_tokens':4000},profile)
    cfg={'model_id':'example'}
    events=[{'messages':messages,'schema':schema,'status':'rejected'},
            {'messages':messages,'schema':schema,'status':'executed','response_id':'r2','experiment_id':'turn_02','config':cfg}]
    rows=[{'status':'response','request_quote':q,'reserved_usd':q['reserved_usd'],'prompt_tokens':10,'completion_tokens':100,
           'cached_tokens':0,'upper_cost_usd':.0002025,'cost_usd':.0002025,'response_id':f'r{i}'} for i in (1,2)]
    state={'results':[{'status':'success','mean_cv_macro_f1':.6},
                      {'status':'success','mean_cv_macro_f1':.7,'experiment_id':'turn_02','config':cfg}],
           'events':events}
    return c,state,rows


class AnalysisTests(unittest.TestCase):
    def test_rejected_call_counts_and_request_reserve_not_added_to_spend(self):
        c,s,rs=fixture();p=trajectory(s,rs,c)
        self.assertEqual(p[0]['best_cv'],.6)
        self.assertAlmostEqual(p[1]['upper_usd'],.000405)
        self.assertAlmostEqual(p[1]['admission_cap_usd'],rs[0]['upper_cost_usd']+rs[1]['reserved_usd'])
        self.assertEqual(first_hit(.7,.6,p)['calls'],2)

    def test_replay_stops_before_unaffordable_request(self):
        c,s,rs=fixture();p=trajectory(s,rs,c)
        cap=p[-1]['admission_cap_usd']
        self.assertTrue(replay_at_cap(p,cap,.6,.7)['hit'])
        self.assertFalse(replay_at_cap(p,cap-.00001,.6,.7)['hit'])
        self.assertLessEqual(replay_at_cap(p,cap,.6)['budget_usd'],cap)

    def test_targets_monotonic_and_unreached_is_none(self):
        c,s,rs=fixture();p=trajectory(s,rs,c)
        self.assertLessEqual(first_hit(.65,.6,p)['admission_cap_usd'],first_hit(.7,.6,p)['admission_cap_usd'])
        self.assertIsNone(first_hit(.71,.6,p))
        self.assertEqual(first_hit(.6,.6,p)['admission_cap_usd'],0)

    def test_receipts_reject_changed_identity_config_and_cost(self):
        c,s,rs=fixture()
        for mutate in ('response','config','cost','quote','missing'):
            st,rr=copy.deepcopy(s),copy.deepcopy(rs)
            if mutate=='response':rr[1]['response_id']='wrong'
            if mutate=='config':st['events'][1]['config']={}
            if mutate=='cost':rr[0]['upper_cost_usd']=0
            if mutate=='quote':rr[0]['request_quote']['input_tokens_reserved']+=1
            if mutate=='missing':rr.pop()
            with self.assertRaises(ValueError):trajectory(st,rr,c)

    def test_dataset_seed_and_target_balance(self):
        rows=[{'data_id':1,'seed':42,'required_cap_usd':.01} for _ in range(10)]
        rows.extend([{'data_id':1,'seed':137,'required_cap_usd':None},
                     {'data_id':2,'seed':42,'required_cap_usd':None}])
        self.assertEqual(weighted_rate(rows,.02)['rate'],.25)

    def test_unattained_targets_stay_in_denominator(self):
        rows=[{'id':str(i),'role':'calibration','data_id':i//3,'seed':i%3,
               'required_cap_usd':.0101 if i<4 else None} for i in range(6)]
        f=fit_group(rows)
        self.assertIsNone(f['cap_usd']);self.assertEqual(f['unreached'],2)
        f=fit_group(rows,coverage=.6)
        self.assertEqual(f['cap_usd'],.011)

    def test_confirmation_cannot_fit_and_duplicate_rejected(self):
        r={'id':'a','role':'confirmation','data_id':1,'seed':42,'required_cap_usd':.01}
        with self.assertRaises(ValueError):fit_group([r])
        r['role']='calibration'
        with self.assertRaises(ValueError):fit_group([r,r])

    def test_pending_unknown_call_does_not_create_success(self):
        c,s,rs=fixture();s['events']=s['events'][:1];s['events'][0]['status']='requesting'
        s['results']=s['results'][:1];rs=rs[:1];rs[0]['status']='unknown'
        self.assertEqual(trajectory(s,rs,c),[])


if __name__=='__main__':unittest.main()
