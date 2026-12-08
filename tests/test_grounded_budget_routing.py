import json
from pathlib import Path
import tempfile
import unittest
from scripts.resolve_grounded_budget import resolve,ROOT
from scripts.grounded_suite import read,sha

class RoutingTests(unittest.TestCase):
    def test_each_frozen_case_routes_without_witness_or_future_results(self):
        partition=ROOT/'configs/grounded_partition_v1.json'
        groups=read(partition)['cost_caps_usd']
        policy={'version':'grounded-cost-policy-v1','partition_path':str(partition.relative_to(ROOT)),
                'partition_sha256':sha(partition),'groups':{g:{'cap_usd':.10+i*.01} for i,g in enumerate(groups)},
                'max_ml_slots':24,'model':{'id':'test-model'}}
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'policy.json';p.write_text(json.dumps(policy))
            for c in read(ROOT/'configs/grounded_requests_v2.json')['cases']:
                result=resolve(c['request'],c['metadata'],p)
                self.assertEqual(result['group'],c['group'])
                self.assertEqual(result['api_cap_usd'],policy['groups'][c['group']]['cap_usd'])
                self.assertFalse(result['target_feasibility_verified_by_router'])
            bad=read(ROOT/'configs/grounded_requests_v2.json')['cases'][0]
            with self.assertRaises(ValueError):resolve(bad['request'],{**bad['metadata'],'has_categorical':True},p)
            policy['partition_sha256']='changed';p.write_text(json.dumps(policy))
            with self.assertRaises(ValueError):resolve(bad['request'],bad['metadata'],p)

if __name__=='__main__':unittest.main()
