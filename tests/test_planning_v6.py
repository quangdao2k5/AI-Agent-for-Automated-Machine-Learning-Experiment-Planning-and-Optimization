import unittest,json,tempfile
from dataclasses import replace
from types import SimpleNamespace
from scripts.matched_v1.data import BASE,bundle
from scripts.grounded_suite import read
from src.schemas import ExperimentResult
from scripts.planning_v6.decision import build_request,validate_response,key
from scripts.planning_v6.runner import run_llm
from src.proposer import ProposerBudgetExhausted

class PlanningV6Tests(unittest.TestCase):
    def setUp(self):
        self.b=bundle(43,42)
        self.initial=ExperimentResult.from_dict(read(BASE/'initial/openml_43_seed_42/result.json'))
        self.h=[self.initial]
    def output(self,schema):
        return json.dumps({'candidate_id':schema['properties']['candidate_id']['enum'][0],
            'basis_ids':[self.initial.experiment_id],**{k:'Test hypothesis only' for k in ('hypothesis','rationale','expected_outcome','reflection','next_plan')}})
    def test_blind_invariance_and_matched_menu(self):
        a,sa,ca=build_request(self.h,self.b['metadata'],feedback=True)
        b,sb,cb=build_request(self.h,self.b['metadata'],feedback=False)
        self.assertEqual(sa,sb);self.assertEqual(a[0],b[0]);ca['experiment_feedback']=None;self.assertEqual(ca,cb)
        changed=[replace(self.initial,mean_cv_macro_f1=.123,status='error',error_message='hidden',std_cv_macro_f1=99.)]
        self.assertEqual(b,build_request(changed,self.b['metadata'],feedback=False)[0])
    def test_all_historical_menus_legal_and_unique(self):
        for did in (43,1068,1467):
            b=bundle(did,42)
            state=read(BASE/f'sessions/openml_{did}_seed_42/with_feedback/repeat_1/state.json')
            history=[ExperimentResult.from_dict(r) for r in state['results']]
            for turn in (1,len(history)):
                h=history[:turn];_,schema,ctx=build_request(h,b['metadata'],feedback=True)
                seen=set()
                for c in ctx['candidates']:
                    d=json.loads(self.output(schema));d['candidate_id']=c['candidate_id'];d['basis_ids']=[h[0].experiment_id]
                    cfg,_,audit=validate_response(json.dumps(d),schema,ctx,h,dataset=f'openml_{did}',seed=42,experiment_id='new')
                    signature=key(cfg,b['metadata']);self.assertNotIn(signature,seen);seen.add(signature)
                    self.assertFalse(audit['free_text_verified'])
    def test_unknown_candidate_and_reference_fail(self):
        _,schema,ctx=build_request(self.h,self.b['metadata'],feedback=True)
        for field,value in [('candidate_id','invented'),('basis_ids',['invented'])]:
            d=json.loads(self.output(schema));d[field]=value
            with self.assertRaises(ValueError):validate_response(json.dumps(d),schema,ctx,self.h,dataset='openml_43',seed=42,experiment_id='next')
    def test_resume_never_double_calls(self):
        calls=[]
        def chat(messages,response_schema):
            calls.append(1);return SimpleNamespace(text=self.output(response_schema),response_id='mock')
        def interrupted(*a,**kw):raise RuntimeError('CPU interrupted')
        def executed(cfg,*a,**kw):return ExperimentResult(cfg.experiment_id,cfg,'success',mean_cv_macro_f1=.5)
        with tempfile.TemporaryDirectory() as folder:
            args=({'id':'mock','method':'with_feedback'},{'data_id':43,'seed':42},self.b,self.initial,folder,SimpleNamespace(chat=chat))
            with self.assertRaises(RuntimeError):run_llm(*args,executor=interrupted,max_slots=2)
            state=run_llm(*args,executor=executed,max_slots=2,recover_cpu=True)
            self.assertEqual(len(calls),1);self.assertEqual(state['status'],'completed')
    def test_budget_exhaustion_no_fake_experiment(self):
        def denied(*a,**kw):raise ProposerBudgetExhausted('cap')
        with tempfile.TemporaryDirectory() as folder:
            state=run_llm({'id':'mock','method':'with_feedback'},{'data_id':43,'seed':42},self.b,self.initial,folder,SimpleNamespace(chat=denied))
            self.assertEqual(state['status'],'budget_exhausted');self.assertEqual(len(state['results']),1)

if __name__=='__main__':unittest.main()
