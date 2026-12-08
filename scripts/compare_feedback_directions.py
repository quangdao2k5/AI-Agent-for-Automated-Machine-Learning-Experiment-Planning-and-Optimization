"""Replay keep-versus-switch on fixed development histories without API calls."""
import argparse
from contextlib import ExitStack
from pathlib import Path
from statistics import mean
from unittest.mock import patch

from scripts import evaluate_quality_study as audit
from scripts import feedback_direction as direction
from scripts import run_feedback_direction_probe as previous
from scripts import run_feedback_v9_probe as runner
from scripts.action_changes_v2 import effective_key
from scripts.attainable_target_gate import verify_hashes
from scripts.grounded_suite import read, require, sha
from src.llm.integrity import decode_config
from src.registry import get_registry
from src.schemas import ExperimentResult
from src.storage import write_json_atomic
from src.validator import validate_config

ROOT = runner.ROOT
BASE = ROOT/'artifacts/feedback_direction_comparison'


def other_action(actions, parent, local, history):
    """Use a comparable edit if available, else a fixed complexity edit."""
    on_parent = [a for a in actions if a['reference_id']==parent.experiment_id and len(a['changes'])==1]
    local_change = local['changes'][0]
    equivalent = [a for a in on_parent if a['changes'][0]['field']==local_change['field']
                  and a['changes'][0]['after']==local_change['after']]
    if equivalent:
        return equivalent[0], 'same_field_and_value'
    priorities = {
        'extra_trees':('hyperparameters.min_samples_leaf',5),
        'random_forest':('hyperparameters.min_samples_leaf',5),
        'gaussian_nb':('hyperparameters.var_smoothing',parent.config.hyperparameters.get('var_smoothing',0)*2),
    }
    preferred = priorities.get(parent.config.model_id)
    for a in on_parent:
        change = a['changes'][0]
        if (change['field'],change['after'])==preferred:
            return a, 'fixed_family_edit'
    attempted_fields = {field for r in history if r.config.model_id==parent.config.model_id
                        for field,value in r.config.hyperparameters.items()
                        if value!=parent.config.hyperparameters[field]}
    if on_parent:
        return min(on_parent,key=lambda a:(a['changes'][0]['field'].split('.')[-1] in attempted_fields,
                                          a['action_id'])), 'first_edit_preferring_unvaried_field'
    defaults = [a for a in actions if a['reference_id'] is None and a['config']['model_id']==parent.config.model_id]
    require(defaults,'No available action in the competing family')
    return defaults[0], 'untried_family_default'


def prepare():
    contract_path = BASE/'contract.json'
    require(not contract_path.exists(),'Comparison already frozen')
    old = read(previous.BASE/'contract.json')
    results = read(previous.BASE/'results.json')
    verification = read(previous.BASE/'verification.json')
    require(verification['results_sha256']==sha(previous.BASE/'results.json'),'Unverified prior probe')
    verify_hashes(ROOT,{**old['source_sha256'],**old['input_sha256']})
    evidence = dict(old['input_sha256'])
    for path in (Path(__file__),previous.BASE/'contract.json',previous.BASE/'results.json',
                 previous.BASE/'verification.json',ROOT/'scripts/action_changes_v2.py'):
        evidence[str(path.relative_to(ROOT))] = sha(path)
    contexts = {c['id']:c['actions'] for c in old['contexts']}
    registry = get_registry()
    comparisons = []
    for t in [t for t in old['tasks'] if t['arm']=='with_feedback']:
        cid = previous.context_id(t)
        history = runner.history(t)
        case = next(c for c in old['cases'] if c['case_id']==t['case_id'])
        data = runner.bundle(case['data_id'],case['seed'])
        require(data['data']==case['data'] and data['split']==case['split'],'Dataset or split changed')
        pool = direction.pool(history,data['metadata'])
        require(pool==contexts[cid],'Original action pool changed')
        facts = direction.direction(history)
        incumbent = next(r for r in history if r.experiment_id==facts['incumbent_id'])
        parent = next(r for r in history if r.experiment_id==facts['closest_other_family']['id'])
        folder = previous.BASE/'tasks'/t['id']
        saved = read(folder/'decision.json')
        result_meta = next(r for r in results['tasks'] if r['id']==t['id'])
        require(saved['status']=='accepted' and sha(folder/'decision.json')==result_meta['decision_sha256'],
                'Prior local decision changed')
        local = next(a for a in pool if a['action_id']==saved['decision']['action_id'])
        require(local==saved['audit']['action'] and local['reference_id']==incumbent.experiment_id,
                'Expected the previous incumbent refinement')
        alternative,reason = other_action(pool,parent,local,history)
        configs = {
            'refine':decode_config(saved['config'],registry),
            'switch':decode_config({**alternative['config'],'dataset':incumbent.config.dataset,'seed':case['seed'],
                                    'experiment_id':f"comparison_{t['prefix']}_switch"},registry),
        }
        seen = {effective_key(r.config,data['metadata']) for r in history}
        for config in configs.values():
            require(effective_key(config,data['metadata']) not in seen and
                    validate_config(config,registry,min(len(tr) for tr,_ in data['folds'])).is_valid,
                    'Candidate is invalid or already tried')
        require(configs['refine'].model_id==incumbent.config.model_id and
                configs['switch'].model_id==parent.config.model_id!=incumbent.config.model_id,
                'Candidates must belong to distinct families')
        comparisons.append({'id':cid,'task':t,'direction':facts,'incumbent':incumbent.to_dict(),
                            'proposals':{k:v.to_dict() for k,v in configs.items()},
                            'actions':{'refine':local,'switch':alternative},'switch_edit_rule':reason})
        evidence[str((folder/'decision.json').relative_to(ROOT))] = sha(folder/'decision.json')
    contract = {'date':'2026-11-29','cases':old['cases'],'comparisons':comparisons,
                'rule':'use switch when historical consider_switch is true; otherwise retain refine',
                'audit_cv_seeds':old['audit_cv_seeds'],'inputs_sha256':evidence,'max_api_calls':0,
                'scope':'retrospective single-decision development comparison; no independent holdout'}
    write_json_atomic(contract_path,contract)
    print('Frozen',len(comparisons),'pairs before measuring the chosen alternatives',flush=True)


def measure(contract):
    results = []
    registry = get_registry()
    for pair in contract['comparisons']:
        task = pair['task']
        case = next(c for c in contract['cases'] if c['case_id']==task['case_id'])
        data = runner.bundle(case['data_id'],case['seed'])
        require(data['data']==case['data'] and data['split']==case['split'],'Dataset or split changed')
        incumbent = ExperimentResult.from_dict(pair['incumbent'])
        refine_path = previous.BASE/'tasks'/task['id']/'result.json'
        meta = next(r for r in read(previous.BASE/'results.json')['tasks'] if r['id']==task['id'])
        require(sha(refine_path)==meta['result_sha256'],'Local CV receipt changed')
        refine = ExperimentResult.from_dict(read(refine_path))
        require(refine.config==decode_config(pair['proposals']['refine'],registry),'Local config changed')
        cfg = decode_config(pair['proposals']['switch'],registry)
        switch_task = {**task,'id':pair['id']+'/switch'}
        work = BASE/'tasks'/switch_task['id']
        decision_path = work/'decision.json'
        expected = {'status':'accepted','config':cfg.to_dict()}
        if decision_path.exists():
            require(read(decision_path)==expected,'Staged candidate changed')
        else:
            write_json_atomic(decision_path, expected)
        with patch.multiple(runner,BASE=BASE,PARENT=previous.BASE):
            runner.measure(switch_task,contract,data)
        switch = ExperimentResult.from_dict(read(work/'result.json'))
        require(switch.config==cfg,'Alternative config changed')
        result = {'id':pair['id'],'case_id':task['case_id'],'prefix':task['prefix'],
                  'pick':'switch' if pair['direction']['consider_switch'] else 'refine',
                  'proposals':{'incumbent':incumbent.to_dict(),'refine':refine.to_dict(),'switch':switch.to_dict()},
                  'search_repeat_delta':{name:direction.delta_by_repeat(trial,incumbent)
                                         if trial.status=='success' else None for name,trial in [('refine',refine),('switch',switch)]}}
        results.append(result)
    return results


def evaluate():
    contract = read(BASE/'contract.json')
    verify_hashes(ROOT,contract['inputs_sha256'])
    results = measure(contract)
    selections = []
    for row in results:
        for method,candidate in row['proposals'].items():
            if candidate['status']!='success':
                continue
            selections.append({'session':{'case_id':row['case_id'],'id':row['id']+'/'+method,
                                          'method':method,'repeat':row['prefix']},
                               'selected_config':candidate['config'],'search_repeated_cv':candidate['mean_cv_macro_f1']})
    lock = BASE/'audit_lock.json'
    if lock.exists():
        require(read(lock)['selections']==selections,'Audit selection changed')
    else:
        write_json_atomic(lock,{'selections':selections,'contract_sha256':sha(BASE/'contract.json')})
    with patch.object(audit,'BASE',BASE):
        measurements = [r for case in contract['cases'] for r in audit.audit_case(case,selections,contract['audit_cv_seeds'])]
    for row in results:
        scores = {r['method']:r['audit_cv'] for r in measurements if r['case_id']==row['case_id'] and r['repeat']==row['prefix']}
        require(scores.get('incumbent') is not None,'Missing incumbent audit score')
        ranks = row['proposals']
        retained = {}
        for method in ('refine','switch'):
            improved = ranks[method]['status']=='success' and ranks[method]['mean_cv_macro_f1']>ranks['incumbent']['mean_cv_macro_f1']+direction.EPSILON
            retained[method] = scores.get(method) if improved else scores['incumbent']
        row['audit'] = scores
        row['retained_audit'] = {**retained,'rule':retained[row['pick']]}
    complete = all(all(v is not None for v in row['retained_audit'].values()) for row in results)
    summary = {'complete':complete,'rows':results,'measurements':measurements,
               'contract_sha256':sha(BASE/'contract.json'),'audit_lock_sha256':sha(lock),'api_calls':0,
               'mean_rule_delta':mean(row['retained_audit']['rule']-row['retained_audit']['refine'] for row in results)
               if complete else None}
    write_json_atomic(BASE/'comparison.json',summary)
    for row in results:
        print(row['id'],row['pick'],row['search_repeat_delta'],row['retained_audit'],flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage',choices=['prepare','evaluate'])
    if parser.parse_args().stage=='prepare':
        prepare()
    else:
        evaluate()
