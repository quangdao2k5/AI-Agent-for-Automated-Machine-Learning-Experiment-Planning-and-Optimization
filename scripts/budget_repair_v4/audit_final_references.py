"""Read-only verification of every pre-API eligibility measurement."""
from pathlib import Path
from scripts.budget_repair_v4 import final_validation as f
from scripts.grounded_suite import read,sha,require,validate_result_context
from scripts.attainable_target_gate import verify_hashes
from scripts.verify_published_targets import split_fingerprint
from scripts.quality_study_v1.repeated import aggregate
from src.schemas import ExperimentConfig,ExperimentResult
from src.storage import write_json_atomic


def main():
    counts={'stored_aggregates':0,'stored_three_fold_blocks':0};sources={};unique=set()
    for folder in (f.BASE,f.BASE/'nb_witness',f.BASE/'eligibility_screen'):
        contract_path=folder/'additional_reference_contract.json';c=read(contract_path);verify_hashes(f.ROOT,c['files'])
        sources[str(contract_path.relative_to(f.ROOT))]=sha(contract_path)
        # The root also contains a byte-for-byte alias of selected screen
        # evidence. Verify it under its own contract, not the initial one.
        for did in sorted({case['data_id'] for case in c['cases']}):
            p=folder/f'reference_evidence_{did}.json'
            e=read(p);verify_hashes(f.ROOT,e['files']);require(e['contract_sha256']==sha(contract_path),'Reference contract changed')
            sources[str(p.relative_to(f.ROOT))]=sha(p)
            for row in e['rows']:
                did,seed=row['data_id'],row['seed'];b=f.bundle(did,seed)
                locked=next(x for x in c['cases'] if x['data_id']==did and x['seed']==seed)
                require(b['data']==locked['data'] and split_fingerprint(b['split'])==split_fingerprint(locked['split']) and split_fingerprint(b['foldsets'])==split_fingerprint(locked['folds']),'Data/folds differ')
                path=f.ROOT/row['file'];actual=read(path);cfg=ExperimentResult.from_dict(actual).config;parts=[]
                require(cfg.to_dict()==row['config'],'Summary configuration differs')
                for tag,ff in b['foldsets'].items():
                    part=path.parent/f'{cfg.experiment_id}_{tag}.json';raw=read(part)
                    require(read(part.with_suffix('.receipt.json'))=={'sha256':sha(part),'folds_sha256':split_fingerprint(ff)},'Changed receipt')
                    require(raw['config']==cfg.to_dict(),'Wrong config')
                    validate_result_context(raw,did,seed,{'cv_folds':ff});parts.append(ExperimentResult.from_dict(raw))
                    sources[str(part.relative_to(f.ROOT))]=sha(part);counts['stored_three_fold_blocks']+=1
                expected=aggregate(cfg,parts,sum(x.elapsed_seconds for x in parts)).to_dict()
                require(all(actual[k]==v for k,v in expected.items() if k!='timestamp'),'Wrong aggregate')
                require(row['score']==actual['mean_cv_macro_f1'] and row['status']==actual['status'],'Summary differs')
                sources[str(path.relative_to(f.ROOT))]=sha(path);counts['stored_aggregates']+=1
                unique.add((did,seed,cfg.model_id,str(cfg.hyperparameters),str(cfg.preprocessing),cfg.class_weight))
    counts['unique_dataset_seed_config_aggregates']=len(unique)
    write_json_atomic(f.BASE/'reference_verification.json',{'status':'verified','counts':counts,'source_sha256':sources,
        'auditor_sha256':sha(Path(__file__)),'api_calls':0,'new_ml_fits':0,'test_evaluated':False})
    print(counts)


if __name__=='__main__':main()
