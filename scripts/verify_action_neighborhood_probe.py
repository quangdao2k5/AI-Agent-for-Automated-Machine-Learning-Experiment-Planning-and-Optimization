"""Verify finite diagnostic action set, cache provenance and all nine-fold results."""
import sys
import hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import run_action_neighborhood_probe as p
from scripts.planning_v6.decision import key
from scripts.grounded_suite import validate_result_context
from scripts.quality_study_v1.repeated import aggregate
from src.llm.integrity import decode_config
from src.registry import get_registry


def main():
    c=p.freeze()  # Rebuilds the entire prespecified action set and checks exact equality.
    for name,digest in {**c['source_sha256'],**c['input_sha256']}.items():assert p.sha(ROOT/name)==digest,name
    bundles={case['case_id']:p.bundle(case['data_id'],case['seed']) for case in c['cases']}
    for t in c['tasks']:
        case=next(x for x in c['cases'] if x['case_id']==t['case_id']);b=bundles[t['case_id']]
        config=decode_config(t['config'],get_registry());digest=hashlib.sha256(key(config,b['metadata']).encode()).hexdigest();parts=[]
        for tag,folds in {'primary':case['split']['cv_folds'],**case['confirmation_folds']}.items():
            path=p.BASE/'measurements'/case['case_id']/f'{digest}_{tag}.json';raw=p.read(path)
            provenance=p.read(path.with_suffix('.provenance.json'))
            if 'reused_from' in provenance:assert p.sha(ROOT/provenance['reused_from'])==provenance['sha256']
            if raw['status']=='success':validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':folds})
            result=p.ExperimentResult.from_dict(raw)
            assert key(result.config,b['metadata'])==key(config,b['metadata']);parts.append(result)
        rebuilt=aggregate(config,parts,0).to_dict();stored=p.read(p.BASE/'tasks'/t['id']/'result.json')
        for field in ('config','status','cv_scores','train_scores','mean_cv_macro_f1','mean_train_macro_f1','confusion_matrices'):
            assert rebuilt[field]==stored[field],(t['id'],field)
    before=p.read(p.BASE/'results.json');p.report(c);assert before==p.read(p.BASE/'results.json')
    result={'contexts_verified':len(c['contexts']),'actions_verified':len(c['tasks']),
            'contract_sha256':p.sha(p.BASE/'contract.json'),'results_sha256':p.sha(p.BASE/'results.json'),
            'source_files_verified':len(c['source_sha256']),'api_calls':0,'test_access':False}
    p.write_json_atomic(p.BASE/'verification.json',result);print('PASS',result)


if __name__=='__main__':main()
