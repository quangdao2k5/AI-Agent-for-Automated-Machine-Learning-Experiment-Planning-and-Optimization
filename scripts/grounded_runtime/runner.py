"""Grounded task sessions with target stopping and durable proposal checkpoints."""
import hashlib
import json
import sys
from dataclasses import dataclass,replace
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts import grounded_suite as suite
from scripts.grounded_groups import classify
from scripts.attainable_target_gate import verify_hashes,verified_score
from scripts.verify_published_targets import split_fingerprint
from scripts.policy_json_adapter import install,parse_wire
from scripts.run_budget_calibration import append,read_rows
from src.data_manager import create_splits
from src.llm.payload import build_compact_prompt
from src.llm.integrity import decode_config,require_initial_config,validate_decision_config
from src.proposers.llm_agent import LLMAgentProposer,make_dataset_summary
from src.proposer import ProposerFatalError,ProposerBudgetExhausted
from src.runner import run_experiment
from src.schemas import ExperimentResult
from src.storage import write_json_atomic,get_best_so_far
from src.registry import get_registry
from src.validator import validate_config,normalize_config,check_duplicate


@dataclass
class Bundle:
    case: dict
    X: object
    y: object
    folds: list
    columns: list
    baseline: ExperimentResult
    provenance: dict


def load_case(case_id):
    audit=suite.read(ROOT/'artifacts/week7/grounded_partition_v1/audit.json')
    rp=ROOT/'configs/grounded_requests_v2.json';pp=ROOT/'configs/grounded_partition_v1.json'
    if suite.sha(rp)!=audit['requests_sha256'] or suite.sha(pp)!=audit['partition_sha256']:
        raise ValueError('Frozen requests/partition changed')
    verify_hashes(ROOT,suite.read(suite.OUT/'contract.json')['files'])
    evidence=suite.read(suite.OUT/'evidence.json');verify_hashes(ROOT,evidence['result_sha256'])
    matches=[e for e in suite.read(rp)['cases'] if e['request']['request_id']==case_id]
    if len(matches)!=1:raise ValueError('Unknown/duplicate case')
    case=matches[0];r=case['request']
    if classify(r,case['metadata'],suite.read(pp))!=case['group']:raise ValueError('Group mismatch')
    did=int(r['dataset'].removeprefix('openml_'));seed=r['seed']
    X,y,groups,meta=suite.load_numeric_data(did);split=create_splits(X,y,groups,seed)
    folder=suite.OUT/f'cases/{did}/seed_{seed}'
    if split_fingerprint(split)!=split_fingerprint(suite.read(folder/'split.json')):raise ValueError('Split mismatch')
    dev=split['dev_indices'];X=X.iloc[dev].reset_index(drop=True);y=y.iloc[dev].reset_index(drop=True)
    actual={'n_samples':len(X),'n_features':len(X.columns),'has_categorical':False,
            'minority_fraction':float(y.value_counts(normalize=True).min()),'missing_fraction':float(X.isna().to_numpy().mean())}
    if actual!=case['metadata']:raise ValueError('Development metadata changed')
    raw=suite.read(folder/'baseline.json');suite.validate_result_context(raw,did,seed,split)
    if verified_score(raw)!=r['baseline_cv']:raise ValueError('Baseline differs from request')
    baseline=ExperimentResult.from_dict(raw);require_initial_config(baseline.config,get_registry())
    return Bundle(case,X,y,split['cv_folds'],list(X.columns),baseline,
                  {'data_sha256':meta['data_sha256'],'split_sha256':split_fingerprint(split),
                   'baseline_sha256':suite.sha(folder/'baseline.json'),'test_evaluated':False})


def validate_bound_decision(entry,config,registry,*,initial=False):
    if initial:
        return validate_decision_config(entry,config,registry,initial=True)
    if entry.get('source')!='llm' or entry.get('experiment_id')!=config.experiment_id:
        raise ValueError('Decision identity mismatch')
    expected=normalize_config(config,registry)
    if decode_config(entry.get('proposed_config'),registry)!=expected:
        raise ValueError('Decision execution configuration mismatch')
    raw=json.loads(entry.get('raw_response',''))
    if raw!=entry.get('decision'):
        raise ValueError('Original response changed')
    parsed=parse_wire(entry['raw_response'],config.dataset,config.seed,decision_version=2)
    if parsed.parse_error or parsed.config is None:
        raise ValueError('Invalid original response')
    canonical=replace(parsed.config,experiment_id=config.experiment_id)
    if normalize_config(canonical,registry)!=expected:
        raise ValueError('Original response differs from execution config')


def make_agent(bundle,client):
    install()  # Wire-only numeric enum canonicalization; frozen src files unchanged.
    import src.proposers.llm_agent as agent_module
    agent_module.validate_decision_config=validate_bound_decision
    r=bundle.case['request']
    agent=LLMAgentProposer(r['dataset'],r['seed'],llm_client=client,decision_version=2,payload_version=1,
           dataset_summary=make_dataset_summary(r['dataset'],bundle.X,bundle.y,bundle.columns,[]))
    prompt=build_compact_prompt(agent.registry)
    prompt=prompt.replace('Each metrics pair [i,value]\nmeans metric_keys[i]=value;', 'Metrics are explicit name-to-value dictionaries;')
    prompt=prompt.replace('tried_config_table.ids\nalign with its rows.', 'tried_configs lists the configurations already tried.')
    goal={k:r[k] for k in ('objective','metric','baseline_cv','target_cv') if k in r}
    agent._system_prompt=prompt+'\nFixed optimization request: '+json.dumps(goal)+(
        '\nThe runner stops immediately when the measured incumbent reaches target_cv.' if 'target_cv' in goal else
        '\nImprove the best measured score within the supplied experiment budget; no known optimum is provided.')
    return agent


def source_hashes():
    paths=[*sorted((ROOT/'scripts/grounded_runtime').glob('*.py')),ROOT/'scripts/run_grounded_probe.py',
           ROOT/'configs/grounded_probe_v1.json',ROOT/'configs/grounded_requests_v2.json',
           ROOT/'configs/grounded_partition_v1.json',ROOT/'scripts/policy_json_adapter.py',
           ROOT/'scripts/grounded_groups.py',ROOT/'scripts/grounded_suite.py',ROOT/'uv.lock',
           *sorted((ROOT/'src').rglob('*.py'))]
    return {str(p.relative_to(ROOT)):suite.sha(p) for p in paths}


def reached(request,history):
    best=get_best_so_far(history)
    return request['objective']=='reach_target' and best is not None and best.mean_cv_macro_f1>=request['target_cv']


def run_case(bundle,client,folder,config,*,resume=False,pause_after_slots=None,executor=run_experiment):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    agent=make_agent(bundle,client);request=bundle.case['request'];budget=config['max_ml_slots']
    manifest_path=folder/'session.json';checkpoint=folder/'checkpoint.json'
    contract={'case':bundle.case,'provenance':bundle.provenance,'settings':agent.session_metadata(),
              'budget':budget,'timeout':config['timeout_seconds'],'max_proposal_attempts':config['max_proposal_attempts'],
              'sources':source_hashes(),'backend':config['backend']}
    manifest={'contract':contract,'budget':budget,'status':'running','test_evaluated':False}
    if manifest_path.exists():
        if not resume:raise ValueError('Session exists; explicit resume required')
        previous=suite.read(manifest_path)
        if previous['contract']!=contract:raise ValueError('Resume contract mismatch')
        committed=suite.read(folder/'committed.json')
        if committed['sha256']!=suite.sha(folder/'results.jsonl'):raise ValueError('Committed result bytes changed')
        history=[ExperimentResult.from_dict(r) for r in read_rows(folder/'results.jsonl')]
        if len(history)>budget or len({r.experiment_id for r in history})!=len(history):raise ValueError('Corrupt result sequence')
        entries=read_rows(folder/'decisions.jsonl')
        if any(e.get('status') in ('requesting','interrupted_request','api_failed') and not e.get('raw_response') for e in entries):
            raise ProposerFatalError('Interrupted API request requires reconciliation; no automatic retry')
        for result in history:
            if result.config.dataset!=request['dataset'] or result.config.seed!=request['seed']:raise ValueError('Wrong result identity')
            suite.validate_result_context(result.to_dict(),int(request['dataset'].removeprefix('openml_')),request['seed'],{'cv_folds':bundle.folds})
        if not history or history[0].to_dict()!=bundle.baseline.to_dict():raise ValueError('Initial result changed')
        agent.on_session_resume(folder,history)
        if reached(request,history) or previous['status'] in ('target_met','completed','budget_exhausted','invalid_output_stop'):
            return summarize(folder,request,history,previous['status'])
    else:
        if resume:raise ValueError('Cannot resume a missing session')
        if (folder/'results.jsonl').exists():raise ValueError('Orphaned results')
        write_json_atomic(manifest_path,manifest);agent.on_session_start(folder)
        history=[bundle.baseline]
        commit(folder,history[-1]);agent.observe(history[-1])
    status='running'
    try:
        while len(history)<budget:
            if reached(request,history):status='target_met';break
            if pause_after_slots is not None and len(history)>=pause_after_slots:status='paused';break
            state=suite.read(checkpoint) if checkpoint.exists() else {'turn':len(history),'attempts':[],'config':None}
            if state['turn']<len(history):state={'turn':len(history),'attempts':[],'config':None}
            if state['turn']!=len(history):raise ValueError('Checkpoint ahead of results')
            # Resume an accepted response even when the process stopped before checkpoint write.
            if state['config'] is None and agent._pending_entry and agent._pending_entry.get('status')=='proposed':
                state['config']=agent._pending_entry['proposed_config']
                state['attempts']=[*state['attempts'][:-1],{'status':'accepted'}]
            proposed=decode_config(state['config'],agent.registry) if state['config'] else None
            for _ in range(len(state['attempts']),config['max_proposal_attempts']) if proposed is None else []:
                state['attempts'].append({'status':'requesting'});write_json_atomic(checkpoint,state)
                try:
                    candidate=agent.propose(history,budget-len(history))
                    v=validate_config(candidate,agent.registry,min(len(tr) for tr,_ in bundle.folds))
                    reason='; '.join(v.errors) if not v.is_valid else ''
                    if candidate.dataset!=request['dataset'] or candidate.seed!=request['seed']:reason='Wrong dataset/seed'
                    if check_duplicate(candidate,[r.config for r in history],agent.registry):reason='Duplicate configuration'
                    if reason:
                        agent.reject(candidate,reason);state['attempts'][-1]={'status':'rejected'}
                    else:
                        proposed=normalize_config(candidate,agent.registry);state['config']=proposed.to_dict()
                        state['attempts'][-1]={'status':'accepted'}
                except ProposerFatalError:raise
                except ValueError:state['attempts'][-1]={'status':'invalid_output'}
                write_json_atomic(checkpoint,state)
                if proposed is not None:break
            if proposed is None:status='invalid_output_stop';break
            if not agent._pending_entry or agent._pending_entry.get('status')!='proposed':
                raise ValueError('Missing pending decision binding')
            validate_bound_decision(agent._pending_entry,proposed,agent.registry)
            verdict=validate_config(proposed,agent.registry,min(len(tr) for tr,_ in bundle.folds))
            if (not verdict.is_valid or check_duplicate(proposed,[r.config for r in history],agent.registry)
                    or proposed.dataset!=request['dataset'] or proposed.seed!=request['seed']):
                raise ValueError('Invalid pending configuration')
            result=executor(proposed,bundle.X,bundle.y,bundle.folds,bundle.columns,[],timeout=config['timeout_seconds'])
            if result.config!=proposed or result.experiment_id!=proposed.experiment_id:raise ValueError('Executor identity mismatch')
            suite.validate_result_context(result.to_dict(),int(request['dataset'].removeprefix('openml_')),request['seed'],{'cv_folds':bundle.folds})
            commit(folder,result);history.append(result);agent.observe(result)
            checkpoint.unlink(missing_ok=True)
            print(json.dumps({'case':request['request_id'],'slot':len(history),'model':proposed.model_id,
                              'cv':result.mean_cv_macro_f1,'target_met':reached(request,history)}),flush=True)
        if reached(request,history):status='target_met'
        elif len(history)==budget:status='completed'
    except ProposerBudgetExhausted:
        status='budget_exhausted'
    except BaseException:
        manifest['status']='interrupted';write_json_atomic(manifest_path,manifest);agent.on_session_end();raise
    manifest['status']=status;manifest['completed_slots']=len(history);write_json_atomic(manifest_path,manifest)
    agent.on_session_end()
    return summarize(folder,request,history,status)


def commit(folder,result):
    append(folder/'results.jsonl',result.to_dict())
    write_json_atomic(folder/'committed.json',{'sha256':suite.sha(folder/'results.jsonl')})


def summarize(folder,request,history,status):
    best=get_best_so_far(history)
    row={'case_id':request['request_id'],'status':status,'ml_results':len(history),
         'best_cv':best.mean_cv_macro_f1 if best else None,'target_cv':request.get('target_cv'),
         'target_met':reached(request,history),'test_evaluated':False,
         'api_responses':sum(c['status']=='response' for c in read_rows(folder/'api_calls.jsonl'))}
    write_json_atomic(folder/'summary.json',row);return row
