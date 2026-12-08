"""Read-only progress across original and explicit recovery segments."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.quality_study_v1.repeated import BASE
from scripts.grounded_suite import read
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend

def status():
    c=read(BASE/'contract.json');recovery=ROOT/'artifacts/quality_study_recovery_v1';states=[];missing=[];selected=llm=cpu=0
    for i,s in enumerate(c['sessions']):
        a=BASE/'sessions'/s['id'];b=recovery/'sessions'/s['id'];folder=b if (b/'state.json').exists() else a
        if (folder/'selection.json').exists():
            selected+=1;llm+=bool(s['cap_usd']);cpu+=not bool(s['cap_usd'])
        else:missing.append({'index':i,'session':s['id']})
        if (folder/'state.json').exists():
            st=read(folder/'state.json');states.append({'session':s['id'],'trials':len(st['results']),'status':st['status'],'phase':st.get('phase','normal')})
    rows=[r for root in (BASE,recovery) for p in (root/'sessions').rglob('ledger.jsonl') for r in read_rows(p)]
    ids={x['session']['id'] for x in c['imported']};new=[r for r in rows if r['session'] not in ids]
    return {'selected':selected,'llm_selected':llm,'cpu_selected':cpu,'known_usage_usd':float(spend(rows,False)),
        'new_usage_excluding_import_usd':float(spend(new,False)),'budget_including_unknown_usd':float(spend(rows)),
        'unknown_requests':sum(r['status']=='unknown' for r in rows),'missing':missing,'states':states}
if __name__=='__main__':
    s=status();s['unfinished_logged_states']=[x for x in s.pop('states') if x['status']=='running'];print(json.dumps(s,indent=2))
