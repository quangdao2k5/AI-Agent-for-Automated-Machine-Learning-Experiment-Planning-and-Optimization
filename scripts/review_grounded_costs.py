"""Reproduce historical usage costs and post-target spend; never contacts an API."""
import json,sys
from collections import defaultdict,Counter
from statistics import mean,median
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_budget_calibration import read_rows
from src.storage import write_json_atomic


def main():
    studies=[]
    for name in ('request_policy_v1','request_policy_v2'):
        folder=ROOT/'artifacts/week7'/name;rows=read_rows(folder/'ledger.jsonl');responses=[r for r in rows if r['status']=='response']
        sessions=defaultdict(list)
        for r in rows:sessions[r['session']].append(r)
        spec=json.loads((folder/'contract.json').read_text())['config']['model']
        totals=[sum(r.get('cost_usd',0) for r in rs) for rs in sessions.values()]
        tokens={k:sum(r.get(k,0) or 0 for r in responses) for k in ('prompt_tokens','completion_tokens','cached_tokens','reasoning_tokens')}
        hits=[]
        for sid,calls in sessions.items():
            p=folder/'sessions'/sid/'checkpoints.json'
            if not p.exists():continue
            checkpoints=json.loads(p.read_text());hit=next((r for r in checkpoints if r.get('met_goal') is True),None)
            if hit:
                known=sum(r.get('cost_usd',0) for r in calls)
                hits.append({'session':sid,'first_met_slot':hit['slot'],'final_slots':len(checkpoints),
                    'first_met_cost_usd':hit['cost_usd'],'known_final_cost_usd':known,
                    'known_post_target_usd':max(0,known-hit['cost_usd'])})
        count=Counter();cost=Counter();byid={r['response_id']:r for r in responses}
        for p in (folder/'sessions').rglob('decisions.jsonl'):
            for e in read_rows(p):
                if e.get('response_id') in byid:
                    count[e['status']]+=1;cost[e['status']]+=byid[e['response_id']]['cost_usd']
        studies.append({'study':name,'sessions_with_api_attempts':len(sessions),'attempts':len(rows),
             'responses':len(responses),'unknown_attempts':len(rows)-len(responses),'known_usd':sum(totals),
             'conservative_usd':sum(r['upper_cost_usd'] if r['status']=='response' else r['reserved_usd'] for r in rows),
             'mean_session_known_usd':mean(totals),'median_session_known_usd':median(totals),'max_session_known_usd':max(totals),
             'mean_response_usd':sum(r['cost_usd'] for r in responses)/len(responses),'tokens':tokens,
             'cost_parts':{'uncached_input':(tokens['prompt_tokens']-tokens['cached_tokens'])*spec['input']/1e6,
                           'cached_input':tokens['cached_tokens']*spec['cached']/1e6,
                           'output_including_reasoning':tokens['completion_tokens']*spec['output']/1e6,
                           'reasoning_subset':tokens['reasoning_tokens']*spec['output']/1e6},
             'target_hits':hits,'known_post_target_usd':sum(r['known_post_target_usd'] for r in hits),
             'decision_status_counts':dict(count),'decision_status_costs':dict(cost)})
    output={'studies':studies,'note':'Usage-derived estimates at stored prices, not invoice. Post-target spend is retrospective, not demonstrated live savings. Previous trajectories also served cap replay. Reasoning cost is a subset of output, not an added fee.'}
    write_json_atomic(ROOT/'artifacts/week7/grounded_runner_v1/historical_cost_review.json',output)
    print(json.dumps({'sessions':sum(r['sessions_with_api_attempts'] for r in studies),
        'attempts':sum(r['attempts'] for r in studies),'known_usd':sum(r['known_usd'] for r in studies)}))

if __name__=='__main__':main()
