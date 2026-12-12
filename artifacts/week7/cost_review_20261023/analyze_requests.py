"""Offline request anatomy and reversible payload experiments; no API calls.
Run with tiktoken 0.12.0 in an isolated target, without changing the frozen env:
PYTHONPATH=/tmp/project3-cost-audit-deps TIKTOKEN_CACHE_DIR=/tmp/project3-token-cache .venv/bin/python artifacts/week7/cost_review_20261023/analyze_requests.py
Local BPE counts are NOT billable component counts: API may render schema differently.
"""
import collections
import copy
import hashlib
import json
import statistics
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
import tiktoken
from src.audit import audit_session
from src.benchmark import estimate_cost
from src.storage import write_json_atomic
from src.versioning import verify_release

OUT=Path(__file__).resolve().parent
PROBE=ROOT/'artifacts/week7/cost_probe_20261023'
ENC=tiktoken.encoding_for_model('gpt-4o-mini-2024-07-18')


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'),allow_nan=False)


def tokens(value):
    return len(ENC.encode(value if isinstance(value,str) else dump(value)))


def pack(items):
    """Lossless tabular encoding: keep each original value, write field names once."""
    if not items: return {'columns': [], 'rows': []}
    columns=list(items[0])
    if any(set(x)!=set(columns) for x in items): raise ValueError('Different column sets')
    return {'columns':columns, 'rows':[[x[k] for k in columns] for x in items]}


def unpack(table):
    return [dict(zip(table['columns'],row)) for row in table['rows']]


def pack_configs(configs):
    flattened=[{k:copy.deepcopy(v) for k,v in x.items() if k!='preprocessing'} |
               {f'preprocessing.{k}':v for k,v in x['preprocessing'].items()} for x in configs]
    return pack(flattened)


def unpack_configs(table):
    configs=[]
    for row in unpack(table):
        pp={k.split('.',1)[1]:row.pop(k) for k in list(row) if k.startswith('preprocessing.')}
        configs.append({**row,'preprocessing':pp})
    return configs


def compact_memory(memory):
    """Pack repetitive keys only; round-trip checked, no measured facts removed."""
    compact=copy.deepcopy(memory)
    configs=compact.pop('tried_configs')
    compact['tried_config_table']={'ids':[x['experiment_id'] for x in configs],
                                    'configs':pack_configs([x['config'] for x in configs])}
    diagnostics=compact['diagnostics']
    metric_keys=list(dict.fromkeys(k for row in diagnostics for k in row['metrics']))
    compact['diagnostic_metric_keys']=metric_keys
    for row in diagnostics:
        # Pair indices preserve absent metrics rather than inventing zeros/nulls.
        row['metrics']=[[metric_keys.index(k),v] for k,v in row['metrics'].items()]
    return compact


def restore_memory(compact):
    memory=copy.deepcopy(compact)
    table=memory.pop('tried_config_table')
    memory['tried_configs']=[{'experiment_id':i,'config':c} for i,c in
                            zip(table['ids'],unpack_configs(table['configs']))]
    keys=memory.pop('diagnostic_metric_keys')
    for row in memory['diagnostics']:
        row['metrics']={keys[i]:value for i,value in row['metrics']}
    return memory


def factor_schema(node):
    """Share repeated schema nodes (including metric enums), preserving constraints."""
    occurrences=collections.Counter()
    def count(value):
        if isinstance(value,list):
            for item in value: count(item)
        elif isinstance(value,dict):
            if 'type' in value or 'anyOf' in value or 'enum' in value:
                occurrences[dump(value)]+=1
            for item in value.values(): count(item)
    count(node)
    schemas={}; definitions={}
    def walk(value, root=False):
        if isinstance(value,list): return [walk(x) for x in value]
        if not isinstance(value,dict): return value
        key=dump(value)
        if not root and occurrences[key]>1 and tokens(value)>30:
            if key not in schemas:
                name=f'shared_{len(schemas)}'; schemas[key]=name
                definitions[name]={k:walk(v) for k,v in value.items()}
            return {'$ref':f'#/$defs/{schemas[key]}'}
        return {k:walk(v) for k,v in value.items()}
    result=walk(node,True)
    result['$defs']=definitions
    return result


def expand_schema(schema):
    defs=schema['$defs']
    def walk(value):
        if isinstance(value,list): return [walk(v) for v in value]
        if not isinstance(value,dict): return value
        if set(value)=={'$ref'}: return walk(defs[value['$ref'].split('/')[-1]])
        return {k:walk(v) for k,v in value.items() if k!='$defs'}
    return walk(schema)


def main():
    release=verify_release(ROOT/'artifacts/week6/freeze_v1/manifest.json')
    pricing=json.loads((PROBE/'probe.json').read_text())['pricing']
    summary={}; details={}; audits={}; examples={}
    for method in ('llm_agent','llm_no_feedback'):
        folder=PROBE/'sessions/breast_cancer'/method/'seed_42'
        audits[method]=audit_session(folder)
        entries=[json.loads(s) for s in (folder/'decisions.jsonl').read_text().splitlines()]
        calls=[json.loads(s) for s in (folder/'api_calls.jsonl').read_text().splitlines()]
        decision_calls=collections.defaultdict(list)
        for call in calls: decision_calls[call['decision_id']].append(call)
        rows=[]; component_counts=collections.Counter(); memory_counts=collections.Counter(); field_counts=collections.Counter()
        claims=collections.Counter(); diagnostic_metric_counts=collections.Counter()
        candidates=collections.Counter(); retry_info=[]
        for e in entries:
            if e.get('source')!='llm':continue
            body=json.loads(e['messages'][1]['content'].split('\n',1)[1]) if method=='llm_agent' else json.loads(e['messages'][1]['content'])
            context=body.get('memory',body.get('observation'))
            schemas=e['response_schema']
            components={'system':tokens(e['messages'][0]['content']),
                        'dataset':tokens(body['dataset']), 'context':tokens(context),
                        'retry_messages':sum(tokens(m['content']) for m in e['messages'][2:]),
                        'schema_json':tokens(schemas)}
            component_counts.update(components)
            memory_counts.update({k:tokens({k:v}) for k,v in context.items()})
            field_counts.update({k:tokens({k:v}) for k,v in e['decision'].items()})
            for d in context.get('diagnostics',[]):
                diagnostic_metric_counts.update(d['metrics'].keys())
            claims.update(c['metric'] for c in e['decision'].get('evidence',[]))
            usage=decision_calls[e['decision_id']]
            row={'decision_id':e['decision_id'],'slot':21-e['budget_remaining'],'state':e['status'],
                 'actual_input_tokens':sum(c['prompt_tokens'] for c in usage),
                 'actual_output_tokens':sum(c['completion_tokens'] for c in usage),
                 'actual_cached_tokens':sum(c.get('cached_prompt_tokens',0) for c in usage),
                 'known_cost_usd':estimate_cost(usage,pricing),'local_component_tokens':components,
                 'schema_sha256':e['response_schema_sha256'],
                 'diagnostic_rows':len(context.get('diagnostics',[])),
                 'diagnostic_metric_values':sum(len(d['metrics']) for d in context.get('diagnostics',[])),
                 'raw_response_local_tokens':tokens(e['raw_response'])}
            if method=='llm_agent':
                compact=compact_memory(context)
                if restore_memory(compact)!=context:raise ValueError('Memory round trip failed')
                row['lossless_packed_context_local_tokens']=tokens(compact)
            else:
                compact=copy.deepcopy(context)
                compact['tried_configs']=pack_configs(context['tried_configs'])
                if unpack_configs(compact['tried_configs'])!=context['tried_configs']:raise ValueError('Config round trip failed')
                row['lossless_packed_context_local_tokens']=tokens(compact)
            factored=factor_schema(schemas)
            if expand_schema(factored)!=schemas:raise ValueError('Schema expansion differs')
            row['factored_schema_local_tokens']=tokens(factored)
            candidates.update({'context_before':components['context'],'context_packed':tokens(compact),
                               'schema_before':components['schema_json'],'schema_factored':tokens(factored)})
            if e['status']=='rejected':
                # Exact duplicated accepted experiment for evidence, not hypothetical.
                cfg=e['proposed_config']; sig={k:v for k,v in cfg.items() if k not in ('experiment_id','dataset','seed')}
                original=[]
                for old in entries:
                    if old.get('status')=='executed' and old.get('proposed_config'):
                        oldsig={k:v for k,v in old['proposed_config'].items() if k not in ('experiment_id','dataset','seed')}
                        if oldsig==sig:original.append(old['experiment_id'])
                retry_info.append({'decision_id':e['decision_id'],'slot':row['slot'],'reason':e.get('rejection_reason'),
                                   'known_cost_usd':row['known_cost_usd'],'duplicate_of':original,
                                   'supplied_retry_messages':e['messages'][2:]})
            rows.append(row)
        actual_input=sum(r['actual_input_tokens'] for r in rows);actual_output=sum(r['actual_output_tokens'] for r in rows)
        cached=sum(r['actual_cached_tokens'] for r in rows);cost=sum(r['known_cost_usd'] for r in rows)
        rejected_cost=sum(r['known_cost_usd'] for r in rows if r['state']=='rejected')
        summary[method]={'api_requests':len(rows),'actual_input_tokens':actual_input,'actual_output_tokens':actual_output,
            'actual_cached_tokens':cached,'input_token_share':actual_input/(actual_input+actual_output),
            'cached_input_share':cached/actual_input,'actual_usage_cost_usd':cost,
            'input_cost_usd':((actual_input-cached)*pricing['input_per_million_usd']+cached*pricing['cached_input_per_million_usd'])/1e6,
            'output_cost_usd':actual_output*pricing['output_per_million_usd']/1e6,
            'rejected_request_cost_usd':rejected_cost,'rejected_cost_share':rejected_cost/cost,
            'mean_input_tokens_per_request':actual_input/len(rows), 'mean_output_tokens_per_request':actual_output/len(rows),
            'first_request':rows[0],'last_request':rows[-1],
            'unique_schema_hashes':len({r['schema_sha256'] for r in rows}),
            'local_component_token_totals':dict(component_counts),
            'local_context_field_tokens':dict(memory_counts),'local_output_field_tokens':dict(field_counts),
            'metric_claims':dict(claims),'metric_values_supplied_count':sum(diagnostic_metric_counts.values()),
            'metrics_supplied_frequency':dict(diagnostic_metric_counts),
            'lossless_offline_candidates':dict(candidates),
            'candidates_roundtrip_verified':True, 'rejected_proposals':retry_info}
        details[method]=rows
        examples[method]={'note':'Offline candidate only; not a provider-ready request. Prompt must explain the table encoding.',
                          'decision_id':rows[-1]['decision_id'], 'packed_context':compact,
                          'factored_response_schema':factored}
    payload={'date':'2026-10-23','source_sha256':release['source_sha256'],
             'tokenizer':'tiktoken 0.12.0 / '+ENC.name,
             'local_token_counts_are_not_API_component_billing':True,
             'no_new_llm_calls':True,'production_prompt_schema_unchanged':True,
             'offline_candidates_not_validated_with_model':True,
             'verification':{'release_verified':True,'session_audits':audits,
                             'memory_roundtrips':sum(len(r) for r in details.values()),
                             'schema_expansion_equalities':sum(len(r) for r in details.values())},
             'methods':summary}
    write_json_atomic(OUT/'analysis.json',payload)
    write_json_atomic(OUT/'request_breakdown.json',details)
    write_json_atomic(OUT/'candidate_examples.json',examples)
    for method,row in summary.items():
        print(method,json.dumps(row,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
