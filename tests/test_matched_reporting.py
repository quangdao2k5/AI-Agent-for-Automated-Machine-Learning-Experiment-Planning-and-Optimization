import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from scripts.evaluate_matched_study import aggregate,main
from scripts.run_matched_shard import allocation
from scripts.grounded_suite import read,sha
from scripts.matched_v1.data import BASE
from src.storage import write_json_atomic


class ReportingTests(unittest.TestCase):
    def test_repeat_average_not_best_repeat_and_failure_not_dropped(self):
        rows=[]
        for did in (1,2,3):
            for seed in (42,137,2026):
                for method in ('with_feedback','without_feedback'):
                    for repeat in (1,2):
                        score=(.4 if repeat==1 else .8) if method=='with_feedback' else .7
                        rows.append({'data_id':did,'seed':seed,'method':method,'repeat':repeat,'test_macro_f1':score,'status':'success'})
        out=aggregate(rows)
        self.assertAlmostEqual(out['overall_equal_dataset_means']['with_feedback'],.6)
        self.assertAlmostEqual(out['overall_equal_dataset_means']['without_feedback'],.7)
        rows[0].update(status='error',test_macro_f1=None)
        self.assertIsNone(aggregate(rows)['overall_equal_dataset_means']['with_feedback'])

    def test_shards_are_disjoint_and_caps_sum_to_authorization(self):
        matrix=read(BASE/'matrix.json');first,shards=allocation(matrix)
        self.assertEqual(len(first),2)
        self.assertEqual(sum(len(s) for s in shards.values()),34)
        ids=[s['id'] for s in first]+[s['id'] for ss in shards.values() for s in ss]
        self.assertEqual(len(set(ids)),36)
        self.assertAlmostEqual(sum(s['cap_usd'] for s in first)+sum(s['cap_usd'] for ss in shards.values() for s in ss),3.564)

    def test_incomplete_lock_blocks_test_data_access(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory)
            write_json_atomic(base/'matrix.json',{'sessions':[]})
            write_json_atomic(base/'test_selections.json',{'matrix_sha256':sha(base/'matrix.json'),'selections':[],'initial':[]})
            with patch('scripts.evaluate_matched_study.BASE',base),patch('scripts.evaluate_matched_study.load_data') as loader:
                with self.assertRaises(ValueError):main()
                loader.assert_not_called()


if __name__=='__main__':unittest.main()
