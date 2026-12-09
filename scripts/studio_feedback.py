"""Development-only evidence shared by Studio, the decision validator and replays."""
import json


def ranking(values, goal):
    side = goal['secondary']
    if side and values[side] < goal['minimum']:
        return (0, values[side], values[goal['metric']])
    return (1, values[goal['metric']], values[side] if side else 0.)


def summarize_batch(trials, goal, previous):
    """Called at the end of a batch, before testing or starting the next batch."""
    def best(rows):
        return max(rows, key=lambda row: ranking(row['values'], goal), default=None)

    def observation(row):
        if row is None:
            return None
        return {'id': row['id'], 'family': row['config']['model_id'], 'values': row['values'],
                'meets_secondary': bool(ranking(row['values'], goal)[0])}

    winner = best(trials)
    best_rank = ranking(winner['values'], goal)
    latest = trials[previous['after']:] if previous else trials
    summary = dict(through_trial=len(trials), metric=goal['metric'], leader=observation(winner),
                   leader_ids=[r['id'] for r in trials if ranking(r['values'], goal) == best_rank],
                   batch_best=observation(best(latest)), previous_check=None)
    if previous is None:
        return summary

    plan = previous['plan']
    anchor = next(r for r in trials[:previous['after']] if r['id'] == plan['choice'])
    family = anchor['config']['model_id']
    planned = previous['planned_ids']
    if [r['id'] for r in latest] != planned[:len(latest)]:
        raise ValueError('Measured batch differs from the scheduled actions')
    variants = [r for r in latest if r['config']['model_id'] == family]
    strongest = best(variants)
    floor = plan.get('expected_min_score')
    # A legacy annotation may specify a strictly greater target. New Studio
    # forecasts always use an inclusive minimum, set before the batch runs.
    operator = plan.get('expected_operator', '>=')
    if operator not in ('>', '>='):
        raise ValueError('Unsupported expectation operator')
    status = 'not_evaluable'
    if floor is not None:
        if strongest and ranking(strongest['values'], goal)[0]:
            actual = strongest['values'][goal['metric']]
            reached = actual > floor if operator == '>' else actual >= floor
        else:
            reached = False
        if reached:
            status = 'met'
        elif len(latest) < len(planned):
            status = 'incomplete'
        elif variants:
            status = 'missed'

    summary['previous_check'] = dict(after_trial=previous['after'], anchor=anchor['id'],
        family=family, metric=goal['metric'], operator=operator, expected_min_score=floor,
        tested_variants=[r['id'] for r in variants], best_variant=observation(strongest),
        measured=len(latest), planned=len(planned), status=status)
    return summary


def decision_request(goal, stage, choices, facts, feedback, previous_plan, purpose):
    fields = {'choice': {'type':'string','enum':choices}, 'evidence': {'type':'string','enum':list(facts)},
              'reason': {'type':'string'}, 'expectation': {'type':'string'},
              'previous_result': {'type':'string','enum':['no_prior_plan','met','missed','incomplete','not_evaluable']}}
    instructions = ('Bạn điều phối thực nghiệm ML. Trả lời ngắn bằng tiếng Việt. '
        'Python xếp hạng cấu hình theo mục tiêu CV và điều kiện phụ. feedback.leader_ids gồm các cấu hình '
        'đồng hạng dẫn đầu trong toàn bộ lịch sử. batch_best là cấu hình tốt nhất trong nhóm vừa đo. '
        'previous_check chỉ xét biến thể mới của đúng họ đã chọn ở kế hoạch trước. '
        'Ghi previous_result theo previous_check.status, hoặc no_prior_plan nếu chưa có kế hoạch. '
        'Dẫn một bằng chứng hợp lệ. Nếu có kế hoạch trước, giải thích kết quả vừa đo làm bạn giữ hoặc đổi hướng ra sao. '
        'Chỉ nhận định từ dữ liệu đã cung cấp. Không suy ra điểm test.')
    if stage == 'search':
        fields.update(choice_role={'type':'string','enum':['leader','alternative']},
                      expected_min_score={'type':'number'})
        instructions += (' Chọn một cấu hình làm mốc để Python thử biến thể cùng họ. Nếu choice thuộc leader_ids, '
            'ghi choice_role=leader. Nếu chọn phương án khác, ghi alternative và giải thích vì sao đáng thử. '
            'Đặt expected_min_score từ 0 đến 1 cho chỉ số chính trên CV: kỳ vọng ít nhất một biến thể mới '
            'cùng họ trong nhóm kế tiếp đạt hoặc vượt điểm này và đạt điều kiện phụ. '
            'Viết cơ sở của kỳ vọng trong expectation. Không hứa một thay đổi tham số cụ thể.')
    elif stage != 'threshold':
        raise ValueError('Unknown Studio decision stage')
    else:
        instructions += ' Ở bước cuối, choice là ngưỡng phân loại của cấu hình đã khóa. Chỉ so ngưỡng bằng số đo CV.'
    context = dict(task=purpose, stage=stage, objective=goal, feedback=feedback,
                   measurements=facts, previous=previous_plan)
    schema = dict(type='object', properties=fields, required=list(fields), additionalProperties=False)
    return [{'role':'system','content':instructions},
            {'role':'user','content':json.dumps(context,ensure_ascii=False)}], schema


def validate_plan(plan, schema, feedback):
    fields = schema['properties']
    if not isinstance(plan, dict) or plan.keys() != fields.keys():
        raise ValueError('Decision fields differ from the schema')
    for key, spec in fields.items():
        value = plan[key]
        if spec['type'] == 'string' and (not isinstance(value, str) or not value.strip()):
            raise ValueError(f'Empty or invalid {key}')
        if 'enum' in spec and value not in spec['enum']:
            raise ValueError(f'Invalid {key}')
    check = feedback['previous_check']
    if plan['previous_result'] != (check['status'] if check else 'no_prior_plan'):
        raise ValueError('Claim about the previous forecast contradicts measured CV')
    if 'choice_role' in fields:
        role = 'leader' if plan['choice'] in feedback['leader_ids'] else 'alternative'
        if plan['choice_role'] != role:
            raise ValueError('Claim about the chosen anchor rank contradicts measured CV')
        floor = plan['expected_min_score']
        if type(floor) not in (int,float) or not 0 <= floor <= 1:
            raise ValueError('Expected CV score must be a finite fraction')
    return plan
