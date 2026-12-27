"""095. Compare a new planner against frozen 093 with no billing on replay."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from unittest.mock import patch

from threadpoolctl import threadpool_limits
from scripts import studio_adaptive as v2
from scripts.check_studio_hypothesis import digest, summary
from scripts.selection_v2.guard import serialized_request
from src.llm.client import LLMOutputError
from scripts.studio_hypothesis_study import (dataset, protocol, require, engine, web, h, read_rows,
                                             spend, EVIDENCE, write_json_atomic)

HOME = web.DATA/'assessment095'
OLD = EVIDENCE/'093-three-datasets.json'
REPORT = EVIDENCE/'095-adaptive.json'
CASES = ('pumpkin','pc4','bankruptcy')


def read(p):
    return json.loads(p.read_text())


def freeze():
    old = read(OLD)
    require(protocol() == old['protocol'], '093 protocol changed')
    return dict(reference=sha256(OLD.read_bytes()).hexdigest(), strategy=v2.VERSION,
                method=sha256(Path(v2.__file__).read_bytes()).hexdigest(),
                model=engine.POLICY['model']['id'], seed=engine.SEED,
                datasets={k: old['protocol']['cases'][k] for k in CASES},
                primary='unweighted mean test macro-F1 at 24 trials against hypothesis-v1 in 093',
                secondary='fixed-cutoff primary improvements and error prediction checks',
                gate='higher mean, no dataset loss, at least 8 fixed primary gains, all sessions within cap',
                scope='development comparison on reused datasets, not a fresh holdout')


def fallback(messages):
    """First permitted change on a truncated response. Never count as a GPT prediction."""
    ctx = json.loads(messages[-1]['content'])
    key = next(iter(ctx['menu']))
    parent = ctx['anchors'][str(ctx['menu'][key][0])]
    return dict(move=key, basis='leader', reduce='FP' if parent['FP'] >= parent['FN'] else 'FN',
                mechanism='Python lấy thay đổi hợp lệ đầu tiên vì phản hồi bị cắt. Không có dự báo của GPT.')


def extended_request(path, s, messages, schema):
    cap, policy = s['cap'], engine.POLICY
    config = dict(model=policy['model'], max_output_tokens=1200, stage_cap_usd=cap, shared_cap_usd=cap,
                  max_stage_api_attempts=16, prior_ledgers=[], api_timeout_seconds=60)
    ledger = path/'ledger.jsonl'
    client = h.RequestBudgetClient(engine.ROOT, config, ledger, path.name, profile=policy['input_profile'], case_cap=cap)
    try:
        return json.loads(client.chat(messages, response_schema=schema).text)
    except LLMOutputError:
        rows = read_rows(ledger)
        if rows[-1].get('finish_reason') != 'length' or rows[-1].get('budget_anomaly'):
            raise
        s['fallback_trials'].append(len(s['trials'])+1)
        return fallback(messages)
    finally:
        rows = read_rows(ledger)
        s.update(calls=len(rows), charged=float(spend(rows)), usage=float(spend(rows,False)))


def run(name, resume=False):
    web.configure_live_model()
    meta, prepared, _, _ = dataset(name)
    original = HOME/name
    folder = HOME/'resumed'/name if resume else original
    folder.mkdir(parents=True, exist_ok=False)
    state = dict(name=name, id=name, strategy=v2.VERSION, agent_model=engine.POLICY['model']['id'],
                 goal=prepared[-1], rows=meta['rows'], features=meta['features'], label=meta['options']['label'],
                 positive=meta['options']['positive'], trials=[], decisions=[], usage=0., charged=0., calls=0,
                 status='running', export='unavailable')
    warmup = read(OLD)['warmup_sha256'][name]
    if resume:
        old = read(original/'state.json')
        receipts = read_rows(original/'ledger.jsonl')
        require(old['status']=='error' and old['proposal_error']=='LLMOutputError'
                and len(receipts)==old['calls']==len(old['decisions'])+1
                and receipts[-1]['finish_reason']=='length'
                and all(r['status']=='response' and r['session']==name and not r['budget_anomaly']
                        and r['model']==state['agent_model'] for r in receipts)
                and all(r['finish_reason']=='stop' for r in receipts[:-1]), 'Not a verified length stop')
        require(not (original/'STOP').exists(), 'Stop requested')
        (folder/'ledger.jsonl').write_bytes((original/'ledger.jsonl').read_bytes())
        state.update(fallback_trials=[len(old['trials'])+1], calls=len(receipts),
                     charged=float(spend(receipts)), usage=float(spend(receipts,False)))

    def guarded(path, s, messages, schema):
        require(s['cap'] == meta['cap'] and digest(s['trials'][:8]) == warmup, 'Guard or warmup mismatch')
        i = len(s['decisions'])
        if resume and i < len(receipts):
            require(sha256(serialized_request(messages,schema).encode()).hexdigest()
                    ==receipts[i]['request_quote']['request_sha256'], 'Different prefix')
            if i < len(old['decisions']):
                return old['decisions'][i]['plan']
            require(s['trials']==old['trials'] and s['decisions']==old['decisions'], 'Replayed prefix differs')
            print(name, 'verified prefix, first valid move on trial', i+9, flush=True)
            return fallback(messages)
        require(s['calls'] < 16 and len(s['decisions']) == s['calls'], 'Unexpected attempts')
        print(name, len(s['trials'])+1, 'request', round(s['charged'], 7), flush=True)
        return (extended_request if resume else h.ask)(path, s, messages, schema)

    with threadpool_limits(limits=1):
        v2.optimize(prepared, folder, state, planner=guarded)
    print(name, state['stop_code'], len(state['trials']), state['calls'], state['charged'],
          state.get('proposal_error',''), flush=True)
    require(state['status']=='done' and state['calls']==16, 'Incomplete case')


def audit(name):
    folder = HOME/'resumed'/name if (HOME/'resumed'/name).exists() else HOME/name
    s = read(folder/'state.json')
    rows = read_rows(folder/'ledger.jsonl')
    if folder != HOME/name:
        prefix = read_rows(HOME/name/'ledger.jsonl')
        require(rows[:len(prefix)] == prefix, 'Original charges changed')
    require(len(rows)==s['calls']==len(s['decisions'])==16 and len(s['trials'])==24, 'Missing trials')
    require(s['status']=='done' and s['stop_code']=='search_complete', 'Missing results')
    require(all(r['status']=='response' and r['model']==s['agent_model'] and r['session']==name
                and r['finish_reason']==('length' if i in s.get('fallback_trials',[]) else 'stop')
                and not r['budget_anomaly'] for i,r in enumerate(rows,9)), 'Check ledger')
    require(float(spend(rows,False))==s['usage'] and float(spend(rows))==s['charged']<=s['cap'], 'Check charges')
    require(digest(s['trials'][:8]) == read(OLD)['warmup_sha256'][name], 'Warmup mismatch')
    return dict(result=summary(s), strategy=s['strategy'], usage=s['usage'], charged=s['charged'], cap=s['cap'],
                decisions=[{k:d[k] for k in ('after','parent','family','parameter','old','new','plan','outcome')}
                           | {'resting':d['context']['resting'],'source':'rule' if d['after']+1 in s.get('fallback_trials',[]) else 'gpt'}
                           for d in s['decisions']],
                requests=[dict(sha256=r['request_quote']['request_sha256'], cost=r['upper_cost_usd'],
                               finish=r['finish_reason'], completion=r['completion_tokens'], usage=r['cost_usd']) for r in rows])


def replay(name):
    web.configure_live_model()
    expected = read(REPORT)['runs'][name]
    meta, prepared, _, _ = dataset(name)
    require(expected['cap']==meta['cap'], 'Cap mismatch')
    def saved(_, state, messages, schema):
        i = len(state['decisions'])
        require(sha256(serialized_request(messages,schema).encode()).hexdigest()==expected['requests'][i]['sha256'],
                'Replay context mismatch')
        if expected['requests'][i]['finish']=='length':
            return fallback(messages)
        return expected['decisions'][i]['plan']
    state = dict(trials=[],decisions=[])
    with TemporaryDirectory() as tmp, threadpool_limits(limits=1), patch.object(h, 'ask', side_effect=AssertionError):
        v2.optimize(prepared,Path(tmp),state,planner=saved)
    require(summary(state)==expected['result'], 'Score or trial mismatch')
    for d,e in zip(state['decisions'],expected['decisions'],strict=True):
        require(all((d['context']['resting'] if k=='resting' else d[k])==v for k,v in e.items() if k!='source'), 'Event mismatch')
    print(name, 'verified',len(state['trials']),len(state['decisions']),flush=True)


def compare(runs):
    old = read(OLD)['runs']
    changes = {k:r['result']['test']['macro_f1']-old[k][h.VERSION]['result']['test']['macro_f1'] for k,r in runs.items()}
    events = [d for r in runs.values() for d in r['decisions']]
    gpt = [d for d in events if d['source']=='gpt']
    gains = sum(d['outcome']['primary_delta']>0 for d in gpt)
    return dict(test_deltas=changes, mean_delta=mean(changes.values()), fixed_gains=gains,
                gpt_turns=len(gpt), error_bets_met=sum(d['outcome']['errors']['status']=='met' for d in gpt),
                joint_gains=sum(d['outcome']['errors']['status']=='met' and d['outcome']['primary_delta']>0 for d in gpt),
                new_leaders=sum(d['outcome']['new_leader'] for d in events),
                rested=sum(d['resting'] is not None for d in events),
                charged=sum(r['charged'] for r in runs.values()), usage=sum(r['usage'] for r in runs.values()),
                passed=mean(changes.values())>0 and min(changes.values())>=0 and gains>=8
                       and all(r['charged']<=r['cap'] for r in runs.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('freeze','live','resume','collect','verify'))
    args = parser.parse_args()
    spec = freeze()
    path = HOME/'protocol.json'
    if args.mode=='freeze':
        HOME.mkdir(exist_ok=False)
        write_json_atomic(path,spec)
        print(spec['gate'], 'max USD', sum(m['cap'] for m in spec['datasets'].values()))
    elif args.mode=='verify':
        report = read(REPORT)
        require(spec==report['protocol'] and compare(report['runs'])==report['comparison'], 'Invalid report')
        with ProcessPoolExecutor(3) as pool:
            list(pool.map(replay, CASES))
    else:
        require(read(path)==spec, 'Inputs changed')
        if args.mode=='live':
            require(all(not (HOME/k).exists() for k in CASES), 'Run already exists')
            with ProcessPoolExecutor(3) as pool:
                list(pool.map(run, CASES))
        elif args.mode=='resume':
            targets=[k for k in CASES if read(HOME/k/'state.json')['status']=='error'
                     and not (HOME/'resumed'/k).exists()]
            require(targets, 'Nothing to resume')
            with ProcessPoolExecutor(2) as pool:
                list(pool.map(run,targets,[True]*len(targets)))
        else:
            runs = {k:audit(k) for k in CASES}
            write_json_atomic(REPORT,dict(protocol=spec,runs=runs,comparison=compare(runs)))
            print(compare(runs))


if __name__ == '__main__':
    main()
