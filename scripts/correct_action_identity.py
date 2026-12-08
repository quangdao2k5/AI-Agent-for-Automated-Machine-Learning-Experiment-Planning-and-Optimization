"""Filter a frozen CPU diagnostic for numerical aliases; no new measurements."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import run_action_neighborhood_probe as old
from scripts.action_changes_v2 import build_actions,effective_key
from src.llm.integrity import decode_config
from src.registry import get_registry


def main():
    original=old.read(old.BASE/'contract.json');results=old.read(old.BASE/'results.json')
    probe=old.read(old.PARENT/'contract.json');kept=[];contexts=[];excluded=[];witnesses=[]
    for ctx in original['contexts']:
        task=next(t for t in probe['tasks'] if t['case_id']==ctx['case_id'] and t['prefix']==ctx['prefix'])
        source=ROOT/task['source'];assert old.sha(source)==original['input_sha256'][task['source']]
        h=[old.ExperimentResult.from_dict(r) for r in old.read(source)['results'][:ctx['prefix']]]
        case=next(x for x in original['cases'] if x['case_id']==ctx['case_id']);b=old.bundle(case['data_id'],case['seed'])
        revised=build_actions(h,b['metadata'],min(len(tr) for tr,_ in b['folds']))
        allowed={ctx['context_id']+'/'+a['action_id'] for a in revised['actions']}
        rows=[r for r in results['actions'] if r['id'] in allowed];assert len(rows)==len(allowed)
        kept.extend(rows);excluded.extend({'context_id':ctx['context_id'],**e} for e in revised['excluded_numeric_aliases'])
        good=[r for r in rows if r['status']=='success'];better=[r for r in good if r['delta']>1e-12]
        winner=max(good,key=lambda r:r['cv']) if good else None
        contexts.append({'context_id':ctx['context_id'],'incumbent_cv':ctx['incumbent_cv'],'candidates':len(rows),'improving':len(better),
                         'improving_single_setting':sum(r['kind']=='single_setting' for r in better),
                         'improving_family_switch':sum(r['kind']=='switch_family_default' for r in better),'best':winner})
        if winner and winner['delta']>1e-12:
            t=next(x for x in original['tasks'] if x['id']==winner['id'])
            witnesses.append({'context_id':ctx['context_id'],'incumbent':ctx['incumbent_config'],'candidate':t['config'],
                              'changes':t['changes'],'incumbent_cv':ctx['incumbent_cv'],'candidate_cv':winner['cv'],'delta':winner['delta'],
                              'measurement_path':str((old.BASE/'tasks'/t['id']/'result.json').relative_to(ROOT)),
                              'use':'diagnostic witness on search CV only; must not leak into blind LLM input or be called agent output'})
    out={'scope':'numeric-identity-corrected finite development diagnostic; preserves all original measurements',
         'original_actions':len(results['actions']),'retained_actions':len(kept),'excluded':excluded,
         'contexts_with_improvement':sum(c['improving']>0 for c in contexts),'contexts':contexts,'actions':kept,'witnesses':witnesses,
         'source_contract_sha256':old.sha(old.BASE/'contract.json'),'source_results_sha256':old.sha(old.BASE/'results.json'),
         'source_sha256':{str(p.relative_to(ROOT)):old.sha(p) for p in [Path(__file__),ROOT/'scripts/action_changes_v2.py']},
         'new_ml_fits':0,'api_calls':0}
    dest=ROOT/'artifacts/action_neighborhood_v2';dest.mkdir(exist_ok=True)
    if (dest/'results.json').exists():assert old.read(dest/'results.json')==out
    old.write_json_atomic(dest/'results.json',out)
    print('Retained',len(kept),'excluded',excluded)
    for c in contexts:print(c['context_id'],c['improving'],'/',c['candidates'],'improve; best',c['best']['cv'])


if __name__=='__main__':main()
