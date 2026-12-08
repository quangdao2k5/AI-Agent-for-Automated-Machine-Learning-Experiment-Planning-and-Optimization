import unittest
from scripts.budget_repair_v4.final_recovered_results import trajectory
from scripts.budget_repair_v4 import final_validation as f
from scripts.grounded_suite import read
from scripts.selection_v2.guard import quote


class UnknownHoldTests(unittest.TestCase):
    def fixture(self):
        c=read(f.BASE/'contract.json');msg=[{'role':'user','content':'test'}];schema={'type':'object','properties':{},'additionalProperties':False}
        q=quote(msg,schema,{'model':c['model'],'max_output_tokens':4000},c['input_profile'])
        cost=(10*c['model']['input']+50*c['model']['output'])/1e6
        paid={'status':'response','request_quote':q,'reserved_usd':q['reserved_usd'],'prompt_tokens':10,'completion_tokens':50,'cached_tokens':0,'cost_usd':cost,'upper_cost_usd':cost}
        events=[{'messages':msg,'schema':schema,'status':'rejected'},
                {'messages':msg,'schema':schema,'status':'requesting'},
                {'messages':msg,'schema':schema,'status':'executed','experiment_id':'x','response_id':'b','config':{}}]
        rows=[{**paid,'response_id':'a'},{'status':'unknown','request_quote':q,'reserved_usd':q['reserved_usd']},{**paid,'response_id':'b'}]
        state={'results':[{'mean_cv_macro_f1':.6},{'experiment_id':'x','status':'success','mean_cv_macro_f1':.8,'config':{}}],'events':events}
        return c,state,rows,cost,q['reserved_usd']

    def test_unknown_is_charged_as_hold_not_invented_usage(self):
        c,s,rows,cost,hold=self.fixture();p=trajectory(s,rows,c,[1])
        self.assertEqual(p[1]['best_cv'],.6)
        self.assertAlmostEqual(p[-1]['known_usd'],2*cost)
        self.assertAlmostEqual(p[-1]['upper_usd'],2*cost+hold)
        self.assertAlmostEqual(p[-1]['admission_cap_usd'],cost+2*hold)

    def test_unreviewed_unknown_is_rejected(self):
        c,s,rows,_,_=self.fixture()
        with self.assertRaises(ValueError):trajectory(s,rows,c,[])


if __name__=='__main__':unittest.main()
