"""Read-only verification binding every study witness to exact development folds."""
from scripts.budget_repair_v4 import study
from scripts.grounded_suite import read,sha,require,validate_result_context
from scripts.attainable_target_gate import verify_hashes
from scripts.prepare_budget_witness_v3 import signature
from scripts.verify_published_targets import split_fingerprint
from scripts.quality_study_v1.repeated import aggregate
from src.schemas import ExperimentResult
from src.storage import write_json_atomic


def main():
    c=read(study.BASE/'contract.json');verify_hashes(study.ROOT,c['files'])
    count=0;parts_count=0;hashes={}
    for case in c['cases']:
        b=study.bundle(case['data_id'],case['seed'])
        require(split_fingerprint(b['split'])==case['split_sha256'] and
                split_fingerprint(b['foldsets'])==case['foldsets_sha256'],'Split mismatch')
        paths={case['baseline_file']}
        paths.update(p for t in case['targets'] for p in t['witness_files'])
        paths.update(r['file'] for r in case['non_improving_references'])
        for relative in sorted(paths):
            path=study.ROOT/relative;raw=read(path);cfg=ExperimentResult.from_dict(raw).config;parts=[]
            for tag,folds in b['foldsets'].items():
                parent=path.parent/'parts' if (path.parent/'parts').exists() else path.parent
                pp=parent/f'{path.stem}_{tag}.json';value=read(pp)
                receipt=pp.with_suffix('.receipt.json')
                if not receipt.exists():receipt=pp.with_suffix('.sha.json')
                rc=read(receipt)
                require(rc['sha256']==sha(pp) and rc.get('folds_sha256',rc.get('folds'))==split_fingerprint(folds),'Receipt mismatch')
                require(signature(value['config'])==signature(cfg),'Configuration mismatch')
                validate_result_context(value,case['data_id'],case['seed'],{'cv_folds':folds})
                parts.append(ExperimentResult.from_dict(value));hashes[str(pp.relative_to(study.ROOT))]=sha(pp);parts_count+=1
            recomputed=aggregate(cfg,parts,raw['elapsed_seconds']).to_dict()
            require(all(raw[k]==recomputed[k] for k in raw if k!='timestamp'),'Aggregate mismatch')
            hashes[relative]=sha(path);count+=1
    out={'status':'verified','aggregates':count,'three_fold_blocks':parts_count,
         'source_sha256':hashes,'contract_sha256':sha(study.BASE/'contract.json'),'api_calls':0,'new_ml_fits':0,'test_evaluated':False}
    write_json_atomic(study.BASE/'reference_verification.json',out)
    print({k:v for k,v in out.items() if k!='source_sha256'})


if __name__=='__main__':main()
