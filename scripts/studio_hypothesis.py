"""Opt-in sequential search. Never modify the code frozen for the 079 benchmark."""
from dataclasses import replace
import json
import re

from scripts import studio_engine as engine
from scripts.action_changes_v2 import effective_key
from scripts.grounded_runtime.budget import spend
from scripts.planning_v6.decision import neighbours
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.client import RequestBudgetClient
from scripts.studio_feedback import ranking
from src.llm.integrity import decode_config
from src.proposer import ProposerBudgetExhausted
from src.registry import get_registry
from src.storage import write_json_atomic
from src.validator import validate_config

VERSION = 'hypothesis-v1'
MAX_TRIALS = 24
WARMUP = 8
INSTRUCTIONS = """Bạn chọn đúng một thử nghiệm ML trong menu. Mỗi mã gắn với lượt gốc, tham số và giá trị mới.
Mục tiêu là tăng điểm CV chính, ưu tiên đạt điều kiện phụ. Chọn thay đổi có thể kiểm chứng,
xem cả hai loại lỗi, độ dao động, kết quả thử trước và phương án cạnh tranh. Nếu đã thử thất bại,
dùng thông tin đó để chọn hướng khác. Không nhất thiết bám mô hình đứng đầu.
signal là chỉ số bạn dự báo sẽ TĂNG so với lượt gốc tại CÙNG ngưỡng. Sau phép thử,
hệ thống sẽ chọn ngưỡng riêng để xếp hạng. previous_result phải khớp trạng thái đã cho.
Trả lời bằng tiếng Việt ngắn. update: kết quả gần nhất gợi ý giữ hay bỏ hướng nào và vì sao.
mechanism: việc đổi tham số đã chọn có thể khắc phục loại lỗi nào, bằng cơ chế nào và rủi ro gì?
Mỗi câu tối đa 35 từ. Chỉ nêu giả thuyết. Không chép số, mã lượt, tên cấu hình, thứ hạng hay
so sánh số đo trong văn bản, hệ thống sẽ tự điền. Không khẳng định nguyên nhân khi chưa kiểm chứng."""


def best(rows, goal):
    return max(rows, key=lambda t: ranking(t['values'], goal))


def setting(config, name):
    return config.class_weight if name == 'class_weight' else config.hyperparameters[name]


def menu(trials, goal, meta, min_train):
    """Offer individual edits of each family's best observed point, up to four families."""
    registry = get_registry()
    decoded = {t['id']: decode_config(t['config'], registry) for t in trials}
    seen = {effective_key(c, meta) for c in decoded.values()}
    families, moves = set(), {}
    for t in sorted(trials, key=lambda t: ranking(t['values'], goal), reverse=True):
        parent = decoded[t['id']]
        if parent.model_id in families:
            continue
        spec = registry.get_model_spec(parent.model_id)
        # Include the whole finite axis, so equivalent adjacent values (sqrt/log2)
        # cannot hide a different feature count. Keep preprocessing fixed.
        edits = [(c, k) for c, k in neighbours(parent, registry)
                 if k == 'class_weight' or k in spec.parameters and spec.parameters[k].choices is None]
        for name, domain in spec.parameters.items():
            for value in domain.choices or ():
                edits.append((replace(parent, hyperparameters={**parent.hyperparameters, name:value}), name))
        for child, name in edits:
            if not validate_config(child, registry, min_train).is_valid:
                continue
            identity = effective_key(child, meta)
            if identity in seen:
                continue
            seen.add(identity)
            families.add(parent.model_id)
            aid = f'{parent.model_id}_step_{len(trials)+1}'
            moves[f'm{len(moves)+1}'] = dict(
                parent=t['id'], parameter=name, old=setting(parent, name), new=setting(child, name),
                action=dict(id=aid, family=parent.model_id, config=replace(child, experiment_id=aid).to_dict()))
        if len(families) == 4:
            break
    return moves


def evidence(trial):
    """Counts are means of out-of-fold counts across the three development partitions."""
    repeats = trial['repeats']
    return dict(id=trial['id'], cutoff=trial['cutoff'],
                **{k:round(v, 6) for k,v in trial['values'].items()},
                **{k: round(sum(r[k] for r in repeats)/len(repeats), 1) for k in ('FP','FN')})


def request(trials, decisions, goal, moves, n_features):
    by_id = {t['id']:t for t in trials}
    parents = list(dict.fromkeys(a['parent'] for a in moves.values()))
    anchors = {}
    for key in parents:
        row = by_id[key]
        anchors[key] = dict(**evidence(row), params=row['config']['hyperparameters'],
                            class_weight=row['config']['class_weight'],
                            cv_repeats=[round(p[goal['metric']],5) for p in row['repeats']])
    past = [dict(model=d['family'], parameter=d['parameter'], value=d['new'],
                 signal=d['signal'], status=d['outcome']['status'],
                 primary_delta=round(d['outcome']['primary_delta'],5)) for d in decisions]
    last = decisions[-1] if decisions else None
    status = last['outcome']['status'] if last else 'no_prior_plan'
    context = dict(goal=goal, n_features=n_features, through=len(trials),
                   leader=evidence(best(trials,goal)), last=evidence(trials[-1]),
                   previous_result=status, previous_check=last['outcome'] if last else None,
                   recent_changes=past[-5:], anchors=anchors,
                   menu={k:[m['parent'],m['parameter'],m['new']] for k,m in moves.items()})
    fields = dict(move={'type':'string','enum':list(moves)},
                  signal={'type':'string','enum':list(engine.METRICS)},
                  previous_result={'type':'string','enum':[status]},
                  update={'type':'string'}, mechanism={'type':'string'})
    schema = dict(type='object', properties=fields, required=list(fields), additionalProperties=False)
    messages = [dict(role='system',content=INSTRUCTIONS),
                dict(role='user',content=json.dumps(context,ensure_ascii=False,separators=(',',':'),allow_nan=False))]
    return messages, schema


def check_response(raw, schema):
    fields = schema['properties']
    if type(raw) is not dict or raw.keys() != fields.keys():
        raise ValueError('Unexpected plan structure')
    for key, spec in fields.items():
        value = raw[key]
        if not isinstance(value,str) or not value.strip() or ('enum' in spec and value not in spec['enum']):
            raise ValueError(f'Invalid {key}')


def text_warnings(event, *, numeric_warning='Đã ẩn nhận định có số liệu chưa xác minh. Xem số đo CV bên dưới.'):
    """Screen the displayed commentary, without rewriting the proposal or CV history."""
    warnings = {}
    # Only exempt the recorded edit. Accept "max_features 1.0" as well as
    # "max_features=1.0", but never a prefix, a percentage or an unrelated score.
    name = re.escape(event['parameter'].lower())
    value = re.escape(str(event['new']).lower())
    if isinstance(event['new'], float):
        value = value.replace(r'\.', '[.,]')
    edit = re.compile(rf'\b{name}(?:\s*=\s*|\s+){value}(?!\w|[.,]\d|\s*%)')
    for field in ('update', 'mechanism'):
        original = event['plan'][field].lower()
        text = edit.sub(' ', original)
        text = re.sub(r'(?<![a-z0-9])(?:f1|l2|log2)(?![a-z0-9])', '', text)
        if re.search(r'[\d<>≤≥=]', text):
            warnings[field] = numeric_warning
        if event['parameter'] == 'max_depth' and event['old'] is None and event['new'] is not None:
            if re.search(r'tăng (?:độ sâu|max_depth)|(?<!giảm )max_depth tăng|sâu hơn', original):
                warnings[field] = ('GPT mô tả sai chiều thay đổi. Cây ban đầu không giới hạn độ sâu. '
                                   'Lượt này đặt giới hạn, thu hẹp độ sâu cho phép.')
    return warnings


def ask(folder, state, messages, schema):
    cap, policy = state['cap'], engine.POLICY
    config = dict(model=policy['model'], max_output_tokens=600, stage_cap_usd=cap, shared_cap_usd=cap,
                  max_stage_api_attempts=MAX_TRIALS-WARMUP, prior_ledgers=[], api_timeout_seconds=60)
    ledger = folder/'ledger.jsonl'
    client = RequestBudgetClient(engine.ROOT, config, ledger, folder.name, profile=policy['input_profile'], case_cap=cap)
    try:
        return json.loads(client.chat(messages,response_schema=schema).text)
    finally:
        rows = read_rows(ledger)
        state.update(usage=float(spend(rows,False)), charged=float(spend(rows)), calls=len(rows))


def compare(parent, trial, points, signal, goal):
    fixed = next(p for p in points if p['cutoff']==parent['cutoff'])
    result = fixed['values'][signal] - parent['values'][signal]
    primary = goal['metric']
    paired = [b[signal]-a[signal] for a,b in zip(parent['repeats'],fixed['repeats'],strict=True)]
    return dict(status='met' if result>0 else 'tied' if result==0 else 'missed',
                signal=signal, delta=result, paired=paired, fixed_cutoff=parent['cutoff'],
                before=parent['values'], after=fixed['values'],
                primary_delta=fixed['values'][primary]-parent['values'][primary],
                tuned_delta=trial['values'][primary]-parent['values'][primary],
                feasible=bool(ranking(trial['values'], goal)[0]))


def optimize(prepared, folder, state, *, planner=ask):
    X, y, split, folds, goal = prepared
    dev = split['dev_indices']
    train, labels = X.iloc[dev].reset_index(drop=True), y.iloc[dev].reset_index(drop=True)
    meta = engine.base.make_dataset_summary('upload', train, labels, list(train.columns), [])
    profile = engine.data_profile(dict(n_features=train.shape[1],minority_fraction=float(labels.value_counts(normalize=True).min()),
                                       missing_fraction=float(train.isna().to_numpy().mean()),has_categorical=False))
    min_train = min(len(tr) for repeat in folds for tr,_ in repeat)
    warm = [a for a in engine.base.catalogue('upload', engine.SEED, meta)
            if a['config']['hyperparameters'].get('n_neighbors',1)<=min_train][:WARMUP]
    trials, decisions = state['trials'], state['decisions']
    state['strategy'] = VERSION

    def save():
        write_json_atomic(folder/'state.json', state)

    def hit(point):
        return (goal['mode']=='target' and ranking(point['values'],goal)[0]
                and point['values'][goal['metric']]>=goal['target'])

    code = 'search_complete' if goal['mode']=='maximize' else 'target_unmet'
    for i in range(MAX_TRIALS):
        event = None
        if i < WARMUP:
            action = warm[i]
        else:
            moves = menu(trials,goal,meta,min_train)
            if not moves:
                code='no_candidates'
                break
            messages, schema = request(trials,decisions,goal,moves,train.shape[1])
            state['activity'] = f'GPT chọn giả thuyết cho lượt {i+1}'
            save()
            try:
                plan = planner(folder,state,messages,schema)
                check_response(plan,schema)
            except ProposerBudgetExhausted:
                code='budget_exhausted'
                break
            except Exception as exc:
                state['proposal_error'] = type(exc).__name__
                code='proposal_error'
                break
            move = moves[plan['move']]
            action = move['action']
            parent = next(t for t in trials if t['id']==move['parent'])
            event = dict(after=i, stage='hypothesis', plan=plan, signal=plan['signal'],
                         parent=parent['id'], family=action['family'], parameter=move['parameter'],
                         old=move['old'], new=move['new'], planned_ids=[action['id']],
                         context=json.loads(messages[-1]['content']))
            decisions.append(event)
        state['activity']=f"Đo cấu hình {i+1} · {action['id']}"
        save()  # plan committed before any measurement, including failed evaluations
        try:
            points=engine.curve(action,train,labels,folds)
        except ValueError:
            if not trials:
                raise
            code='evaluation_error'
            break
        point=engine.choose_point(points,goal)
        if not trials:
            default=next(p for p in points if p['cutoff']==.5)
            group=engine.group_key(profile,goal,default['values'][goal['metric']])
            state.update(group=group,cap=engine.POLICY['groups'][group]['cap_usd'],baseline=default['values'])
            if hit(default):
                point=default
        trial=dict(id=action['id'],config=action['config'],**point)
        if event:
            event['outcome']=compare(parent,trial,points,plan['signal'],goal)
            event['outcome']['new_leader']=ranking(point['values'],goal)>ranking(best(trials,goal)['values'],goal)
        trials.append(trial)
        save()
        if hit(point):
            code='target_met'
            break
    winner=best(trials,goal)
    stops=dict(search_complete='Đã đo đủ 24 cấu hình.', target_met='Đạt mục tiêu và các điều kiện trên CV.',
               target_unmet='Đã đo đủ 24 cấu hình, chưa đạt mục tiêu CV.',
               no_candidates='Không còn thay đổi hợp lệ.', budget_exhausted='Dừng trước lần gọi vượt trần API.',
               evaluation_error='Dừng do lỗi đo cấu hình.', proposal_error='Dừng do lỗi đề xuất hoặc kết nối GPT.')
    chosen={k:winner[k] for k in ('cutoff','values','repeats')}
    state.update(winner=winner['id'],selected=chosen,feasible=bool(ranking(chosen['values'],goal)[0]),
                 stop_code=code,stop=stops[code],activity='Khóa lựa chọn và đánh giá test')
    save()
    test=split['test_indices']
    prediction=engine.fit(decode_config(winner['config'],get_registry()), X,y,dev,test,scores=True)
    status='budget_exhausted' if code=='budget_exhausted' else 'error' if code.endswith('_error') else 'done'
    state.update(test=engine.metrics(y.iloc[test],prediction,chosen['cutoff']),test_rows=len(test),status=status,
                 activity='Đã hoàn tất' if status=='done' else state['stop'])
    save()
