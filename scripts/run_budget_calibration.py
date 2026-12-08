"""Bounded multi-model development experiment. No main-benchmark data or test scores."""
import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import time
import fcntl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from sklearn.datasets import make_classification, make_moons
from sklearn.model_selection import StratifiedKFold, train_test_split
from src.data_manager import load_dataset, get_or_create_splits
from src.llm.client import LLMClient, LLMResponse, LLMOutputError
from src.llm.payload import build_compact_prompt, factor_schema
from src.proposer import ProposerBudgetExhausted, ProposerFatalError
from src.proposers.llm_agent import LLMAgentProposer, make_dataset_summary
from src.runner import run_experiment
from src.schemas import ExperimentResult
from src.storage import write_json_atomic, get_best_so_far
from src.validator import validate_config, check_duplicate, normalize_config


def append(path, row):
    with Path(path).open('a') as f:
        f.write(json.dumps(row, ensure_ascii=False, allow_nan=False)+'\n')
        f.flush()
        import os
        os.fsync(f.fileno())


def read_rows(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines()] if Path(path).exists() else []


def costs(rows, session=None, conservative=False):
    total = 0.
    for r in rows:
        if session is not None and r['session'] != session: continue
        if r['status'] != 'response':
            raise ProposerFatalError('Unreconciled API attempt; stop entire calibration')
        total += r['upper_cost_usd' if conservative else 'cost_usd']
    return total


class CalibrationClient(LLMClient):
    """Each call reserves a full model context, durable globally; no automatic HTTP retry."""
    def __init__(self, model_spec, config, ledger, session):
        super().__init__(model=model_spec['id'], max_tokens=config['max_output_tokens'], require_model_match=True)
        self.spec, self.config, self.ledger, self.session = model_spec, config, Path(ledger), session

    def settings(self):
        return {**super().settings(), 'calibration_policy': self.config['version'], 'price': self.spec}

    def chat(self, messages, temperature=None, response_schema=None):
        rows = read_rows(self.ledger)
        if sum(r['session'] == self.session for r in rows) >= self.config['max_api_attempts']:
            raise ProposerBudgetExhausted('API attempt limit')
        reserve = (self.spec['context']*self.spec['input'] + self.max_tokens*self.spec['output'])/1e6
        if costs(rows, conservative=True)+reserve > self.config['total_cap_usd']:
            raise ProposerBudgetExhausted('Global USD reservation limit')
        if costs(rows, self.session, conservative=True)+reserve > self.config['session_cap_usd']:
            raise ProposerBudgetExhausted('Session USD reservation limit')
        row = {'session': self.session, 'model': self.model, 'status': 'unknown', 'reserved_usd': reserve}
        rows.append(row)
        append(self.ledger, row)
        start = time.perf_counter()
        kwargs = dict(model=self.model, messages=messages, max_completion_tokens=self.max_tokens,
                      store=False, service_tier='default', response_format={'type':'json_schema',
                      'json_schema':{'name':'experiment_decision','strict':True,'schema':factor_schema(response_schema)}})
        if 'reasoning_effort' in self.spec: kwargs['reasoning_effort'] = self.spec['reasoning_effort']
        else: kwargs['temperature'] = .3
        try:
            response = self._client.chat.completions.create(**kwargs)
        except Exception as e:
            write_json_atomic(self.ledger.parent/'last_api_error.json', {'type':type(e).__name__, 'status_code':getattr(e,'status_code',None), 'code':getattr(e,'code',None), 'model':self.model})
            # Preserve unknown reservation; do not print credential-bearing exception text.
            raise ProposerFatalError('API failed: '+type(e).__name__) from None
        u = response.usage
        if u is None or response.model != self.model:
            raise ProposerFatalError('Missing usage or unexpected model; reservation retained')
        cached = getattr(u.prompt_tokens_details,'cached_tokens',0) or 0
        upper = (u.prompt_tokens*self.spec['input']+u.completion_tokens*self.spec['output'])/1e6
        actual = upper-cached*(self.spec['input']-self.spec['cached'])/1e6
        choice = response.choices[0] if response.choices else None
        row.update(status='response', prompt_tokens=u.prompt_tokens, completion_tokens=u.completion_tokens,
                   cached_tokens=cached, cost_usd=actual, upper_cost_usd=upper,
                   reasoning_tokens=getattr(getattr(u,'completion_tokens_details',None),'reasoning_tokens',0),
                   finish_reason=choice.finish_reason if choice else 'missing', response_id=response.id)
        rows[-1] = row
        temp = self.ledger.with_suffix('.tmp')
        temp.write_text(''.join(json.dumps(r)+'\n' for r in rows)); temp.replace(self.ledger)
        if upper > reserve: raise ProposerFatalError('Reservation accounting violated')
        out = LLMResponse(text=choice.message.content or '' if choice else '', model=response.model,
                          prompt_tokens=u.prompt_tokens, completion_tokens=u.completion_tokens,
                          cached_prompt_tokens=cached, total_tokens=u.total_tokens,
                          response_id=response.id, latency_seconds=time.perf_counter()-start,
                          finish_reason=choice.finish_reason if choice else 'missing')
        self.tracker.record(out)
        if self.audit_callback: self.audit_callback()
        if not choice or getattr(choice.message,'refusal',None) or choice.finish_reason != 'stop' or not out.text:
            raise LLMOutputError('Incomplete/refused output')
        return out


def dataset(profile, seed):
    cats = []
    if profile == 'breast_cancer':
        loaded = load_dataset(profile)
        splits = get_or_create_splits(profile, seed, loaded_data=loaded)
        X,y = loaded[:2]
        ids = splits['dev_indices']
        X,y = X.iloc[ids].reset_index(drop=True), y.iloc[ids].reset_index(drop=True)
        folds = splits['cv_folds']
        return X,y,folds,list(X.columns),cats
    if profile == 'moons':
        x,y = make_moons(n_samples=1000, noise=.22, random_state=seed)
    else:
        n = 80 if profile == 'high_dim' else 16
        x,y = make_classification(n_samples=1000,n_features=n,n_informative=8,n_redundant=2,
            weights=[.90,.10] if profile=='imbalanced' else [.5,.5],
            flip_y=.25 if profile=='noisy' else .02,
            class_sep=1.8 if profile=='linear' else 1.0,random_state=seed)
    X = pd.DataFrame(x,columns=[f'x{i}' for i in range(x.shape[1])]); y=pd.Series(y)
    if profile == 'mixed':
        rng=np.random.default_rng(seed)
        for c in ['x0','x1','x2']:
            X[c]=pd.cut(X[c],[-np.inf,-.5,.5,np.inf],labels=['low','mid','high']).astype(object)
            cats.append(c)
        X=X.mask(rng.random(X.shape)<.08)
    dev,_=train_test_split(np.arange(len(y)),test_size=.2,stratify=y,random_state=seed)
    X,y=X.iloc[dev].reset_index(drop=True),y.iloc[dev].reset_index(drop=True)
    folds=list(StratifiedKFold(3,shuffle=True,random_state=seed).split(X,y))
    return X,y,folds,[c for c in X if c not in cats],cats


def achieved(case, score, initial, valid_count):
    if score is None: return False
    if case['goal']=='valid': return valid_count>=2
    if case['goal']=='target': return score>=case['target']
    if case['goal']=='improve': return score>=initial+case['delta']
    return None  # Open-ended search has no known optimum or invented success threshold.


def run_one(case, seed, spec, config, output):
    sid=f"{case['id']}/seed_{seed}/{spec['id']}"
    folder=output/'sessions'/sid
    if (folder/'summary.json').exists(): return json.loads((folder/'summary.json').read_text())
    if (folder/'decisions.jsonl').exists(): raise ValueError('Partial session requires explicit reconciliation, not automatic rerun')
    folder.mkdir(parents=True,exist_ok=True)
    X,y,folds,nums,cats=dataset(case['profile'],seed)
    summary=make_dataset_summary(case['profile'],X,y,nums,cats)
    write_json_atomic(folder/'data_manifest.json',{'summary':summary,
        'data_sha256':hashlib.sha256(X.to_csv(index=False).encode()+y.to_csv(index=False).encode()).hexdigest(),
        'folds':[{'train':a.tolist(),'val':b.tolist()} for a,b in folds], 'test_evaluated':False})
    client=CalibrationClient(spec,config,output/'ledger.jsonl',sid)
    agent=LLMAgentProposer(case['profile'],seed,llm_client=client,dataset_summary=summary,payload_version=1)
    # New calibration prompt: concise prose, full named metrics, no index encoding.
    prompt=build_compact_prompt(agent.registry)
    prompt=prompt.replace('Each metrics pair [i,value]\nmeans metric_keys[i]=value;', 'Metrics are explicit name-to-value dictionaries;')
    prompt=prompt.replace('tried_config_table.ids\nalign with its rows.', 'tried_configs lists the configurations already tried.')
    agent._system_prompt=prompt+'\nOptimization request (fixed before run):\n'+json.dumps(case)
    agent.on_session_start(folder)
    history=[]; status='completed'; checkpoints=[]; initial=None
    for slot in range(case['slots']):
        proposal=None
        try:
            for attempt in range(3):
                try:
                    proposal=agent.propose(history,case['slots']-slot)
                    v=validate_config(proposal,agent.registry,min(len(a) for a,b in folds))
                    reason='; '.join(v.errors) if not v.is_valid else ('Duplicate configuration' if check_duplicate(proposal,[r.config for r in history if r.config],agent.registry) else '')
                    if reason:
                        agent.reject(proposal,reason); proposal=None; continue
                    break
                except ValueError: proposal=None
        except ProposerBudgetExhausted as e:
            status=str(e); break
        if proposal is None:
            result=ExperimentResult(experiment_id=f'failed_{slot}',config=None,status='error',failure_stage='proposal',error_message='Three invalid proposals')
        else:
            result=run_experiment(proposal,X,y,folds,nums,cats,timeout=config['timeout_seconds'])
        history.append(result); agent.observe(result)
        append(folder/'results.jsonl',result.to_dict())
        if slot==0:
            if result.status!='success': raise RuntimeError('Initial ML failed')
            initial=result.mean_cv_macro_f1
        best=get_best_so_far(history)
        checkpoints.append({'slot':slot+1,'cost_usd':costs(read_rows(output/'ledger.jsonl'),sid),
            'best_cv':best.mean_cv_macro_f1 if best else None,
            'met_goal':achieved(case,best.mean_cv_macro_f1 if best else None,initial,sum(r.status=='success' for r in history))})
        write_json_atomic(folder/'checkpoints.json',checkpoints)
    agent.on_session_end()
    entries=read_rows(folder/'decisions.jsonl'); calls=[r for r in read_rows(output/'ledger.jsonl') if r['session']==sid]
    best=get_best_so_far(history)
    report={'session':sid,'case':case['id'],'seed':seed,'model':spec['id'],'status':status,
        'slots':len(history),'successful_ml':sum(r.status=='success' for r in history),
        'initial_cv':initial,'best_cv':best.mean_cv_macro_f1 if best else None,
        'gain':best.mean_cv_macro_f1-initial if best else None,'cost_usd':costs(calls),
        'api_calls':len(calls),'invalid_outputs':sum(e.get('status')=='invalid_output' for e in entries),
        'duplicates':sum(e.get('status')=='rejected' for e in entries),
        'claims_checked':sum(e.get('evidence_validation',{}).get('claims_checked',0) for e in entries if e.get('status')=='executed'),
        'met_goal':checkpoints[-1]['met_goal'] if checkpoints else False,'test_evaluated':False,
        'checkpoints':checkpoints}
    write_json_atomic(folder/'summary.json',report)
    print(json.dumps({k:v for k,v in report.items() if k!='checkpoints'}),flush=True)
    return report


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--prepare',action='store_true');args=p.parse_args()
    config=json.loads((ROOT/'configs/budget_calibration.json').read_text())
    output=args.output;output.mkdir(parents=True,exist_ok=True)
    paths=[*sorted((ROOT/'src').rglob('*.py')),Path(__file__),ROOT/'configs/experiment_space.json',ROOT/'configs/budget_calibration.json',ROOT/'uv.lock']
    contract={'config':config,'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    if (output/'contract.json').exists():
        if json.loads((output/'contract.json').read_text())!=contract: raise ValueError('Source/config changed since frozen contract')
    else: write_json_atomic(output/'contract.json',contract)
    if args.prepare:
        for case in config['cases']:
            for seed in config['seeds']:
                X,y,folds,nums,cats=dataset(case['profile'],seed)
                print(case['id'],seed,len(X),len(nums),len(cats))
        return
    with (output/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        costs(read_rows(output/'ledger.jsonl'))
        reports=[]
        for seed in config['seeds']:
            for case in config['cases']:
                for spec in config['models']:
                    reports.append(run_one(case,seed,spec,config,output))
                    write_json_atomic(output/'summary.json',reports)

if __name__=='__main__': main()
