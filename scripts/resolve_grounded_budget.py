"""Assign the frozen pilot USD ceiling using only an incoming request and metadata."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.grounded_groups import classify
from scripts.grounded_suite import read,sha


def resolve(request,metadata,policy_path=None):
    path=Path(policy_path) if policy_path else ROOT/'configs/grounded_cost_policy_v1.json'
    policy=read(path);partition_path=ROOT/policy['partition_path']
    if policy['version']!='grounded-cost-policy-v1' or sha(partition_path)!=policy['partition_sha256']:
        raise ValueError('Unsupported or changed policy partition')
    group=classify(request,metadata,read(partition_path))
    return {'policy_version':policy['version'],'policy_sha256':sha(path),'group':group,
            'api_cap_usd':policy['groups'][group]['cap_usd'],'max_ml_slots':policy['max_ml_slots'],
            'model':policy['model']['id'],'target_feasibility_verified_by_router':False,
            'scope':'numeric binary classification pilot; spending limit, not a success guarantee'}


def main():
    p=argparse.ArgumentParser();p.add_argument('input_json',type=Path);a=p.parse_args()
    incoming=read(a.input_json)
    print(json.dumps(resolve(incoming['request'],incoming['metadata']),indent=2,ensure_ascii=False))

if __name__=='__main__':main()
