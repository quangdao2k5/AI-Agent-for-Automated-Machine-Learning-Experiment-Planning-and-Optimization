import copy
import unittest
from scripts.budget_repair_v4.completion import resume_state
from scripts.budget_repair_v4 import study,analysis
from scripts.grounded_suite import read
from scripts.run_budget_calibration import read_rows


class CompletionTests(unittest.TestCase):
    def test_actual_pending_states_preserve_all_paid_events_and_results(self):
        c=read(study.BASE/'contract.json')
        for id in ('1489_2026','1464_42','1464_2026'):
            folder=study.BASE/'sessions'/id;s=read(folder/'state.json');original=copy.deepcopy(s)
            st,event=resume_state(s)
            self.assertEqual(s,original)
            self.assertEqual(st['results'],s['results'])
            self.assertEqual(st['events'],s['events'][:-1])
            self.assertEqual(st.get('event_prefix_count'),s.get('event_prefix_count'))
            ledger=read_rows(folder/'ledger.jsonl')
            self.assertEqual(analysis.trajectory(st,ledger,c),analysis.trajectory(s,ledger,c))
            self.assertEqual(event['status'],'budget_exhausted')

    def test_paid_or_wrong_terminal_events_cannot_be_removed(self):
        s={'status':'budget_exhausted','results':[{}],'events':[{'status':'budget_exhausted','turn':2}]}
        for field,value in (('response_id','paid'),('raw_response','paid')):
            st=copy.deepcopy(s);st['events'][-1][field]=value
            with self.assertRaises(ValueError):resume_state(st)
        s['status']='completed'
        with self.assertRaises(ValueError):resume_state(s)


if __name__=='__main__':unittest.main()
