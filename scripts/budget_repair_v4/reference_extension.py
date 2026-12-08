"""Pre-API coverage extension; preserve the first locked reference measurements."""
import ast
from pathlib import Path
from scripts.budget_repair_v4 import references as base
from scripts.grounded_suite import read,sha,require
from scripts.verify_published_targets import compare_model_parameters
from src.schemas import ExperimentConfig,PreprocessingConfig
from src.registry import get_registry
from src.validator import validate_config
from src.pipeline_builder import build_pipeline
from src.storage import write_json_atomic

OUT=base.BASE/'coverage_extension'
PLAN={1496:{'role':'confirmation','runs':[1836581]},1067:{'role':'confirmation','runs':[1836412]}}


def compile_reference(did,rid,X,seed):
    require(did in PLAN and rid in PLAN[did]['runs'],'Undeclared reference')
    require(not X.isna().any().any(),'No-imputer source with missing data')
    run=read(base.SOURCES/f'run_{rid}.json')['run']
    flow=read(base.SOURCES/f"flow_{run['flow_id']}.json")['flow']
    require(int(run['input_data']['dataset']['did'])==did and flow['name']=='sklearn.tree.tree.DecisionTreeClassifier'
            and flow.get('external_version')=='sklearn_0.18' and not flow.get('component'),'Unexpected pipeline')
    params={}
    for p in run['parameter_setting']:
        require(p['component']==run['flow_id'] and p['name'] not in params,'Unexpected binding')
        try:v=ast.literal_eval(p['value'])
        except (ValueError,SyntaxError):v=p['value']
        params[p['name']]=v
    mapped,proof=base.legacy_tree_parameters(params,len(X))
    cfg=ExperimentConfig('decision_tree',{k:mapped[k] for k in ('max_depth','min_samples_leaf')},
                         PreprocessingConfig('median','none'),mapped['class_weight'],f'openml_{did}',seed,f'ref_{rid}')
    require(validate_config(cfg,get_registry()).is_valid,'Outside registry')
    actual=build_pipeline(cfg,list(X.columns),[],random_state=seed).named_steps['model'].get_params()
    compare_model_parameters(mapped,actual)
    extra=set(actual)-set(mapped);allowed={'ccp_alpha':0.,'min_impurity_decrease':0.,'monotonic_cst':None}
    require(extra<=set(allowed) and all(actual[k]==allowed[k] for k in extra),'Unknown default')
    evaluations=[e for e in run['output_data']['evaluation'] if e['name']=='predictive_accuracy' and 'fold' not in e]
    require(len(evaluations)==1,'Missing published evaluation')
    return cfg,{'run_id':rid,'url':f'https://www.openml.org/search?type=run&id={rid}',
                'published_accuracy':float(evaluations[0]['value']),'legacy_tree_stop_proof':proof,
                'adaptations':['Project seed/library/dev folds/macro-F1',
                               'No-op imputer on completely observed numerical data; removed stop proven inactive for non-pure nodes']}


def configure():
    base.BASE=OUT;base.PLAN=PLAN;base.compile_reference=compile_reference


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','measure']);p.add_argument('--dataset',type=int)
    a=p.parse_args();configure()
    if a.stage=='prepare':
        base.prepare()
        path=OUT/'additional_reference_contract.json';c=read(path)
        c['files'][str(Path(__file__).relative_to(base.ROOT))]=sha(Path(__file__))
        c['reason']='Fill missing confirmation target coverage before any agent costs; keep original unsuccessful reference outcomes'
        write_json_atomic(path,c)
    else:base.measure(a.dataset)
