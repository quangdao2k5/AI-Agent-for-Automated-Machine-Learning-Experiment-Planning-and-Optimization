import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from scripts.budget_repair_v4 import batch


class BatchTests(unittest.TestCase):
    def run_fake(self,returncode):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            cases=[{'id':i,'role':'calibration'} for i in ('a','b','c')]
            source=base/'source.txt';source.write_text('test source')
            (base/'contract.json').write_text(json.dumps({'files':{source.name:batch.sha(source)},'cases':cases}))
            with patch.object(batch.study,'BASE',base),patch.object(batch.study,'ROOT',base),patch.object(batch.subprocess,'run',return_value=SimpleNamespace(returncode=returncode)) as process,patch.object(batch,'checked',side_effect=lambda case,c:{'id':case['id']}):
                if returncode:
                    with self.assertRaises(ValueError):batch.main('calibration',1,True)
                else:batch.main('calibration',1,True)
                count=process.call_count
            stage=json.loads((base/'calibration_stage.json').read_text())
        return count,stage

    def test_failure_stops_queue_without_retry(self):
        count,stage=self.run_fake(1)
        self.assertEqual(count,1)
        self.assertEqual(len(stage['errors']),1)
        self.assertFalse(stage['complete'])

    def test_success_runs_each_manifest_case_once(self):
        count,stage=self.run_fake(0)
        self.assertEqual(count,3)
        self.assertTrue(stage['complete'])
        self.assertEqual({r['id'] for r in stage['done']},{'a','b','c'})


if __name__=='__main__':unittest.main()
