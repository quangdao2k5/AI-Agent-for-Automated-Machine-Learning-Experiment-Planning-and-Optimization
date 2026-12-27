"""Offline replay of the Phoneme pilot. No network, GPT calls or saved models."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import studio_engine as engine, studio_hypothesis as h, studio_web
from scripts.selection_v2.guard import serialized_request


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def summary(state):
    trials = state['trials']
    win = next(i for i, t in enumerate(trials, 1) if t['id'] == state['winner'])
    return dict(trials_sha256=digest(trials), trial_count=len(trials), winning_trial=win,
                config=trials[win-1]['config'], cv=state['selected']['values'],
                cutoff=state['selected']['cutoff'], test=state['test'], test_rows=state['test_rows'],
                cv_trajectory=[t['values']['macro_f1'] for t in trials])


def checks(state):
    return [dict(trial=d['after']+1, parent=d['parent'], parameter=d['parameter'],
                 old=d['old'], new=d['new'], plan=d['plan'], outcome=d['outcome'],
                 warnings=h.text_warnings(d)) for d in state['decisions']]


def verify(prepared, branch, observed, warmup):
    state = dict(trials=[], decisions=[], goal=prepared[-1], status='running')
    requests = []

    def replay(folder, state, messages, schema, *feedback):
        if branch == 'first_valid':
            context = json.loads(messages[-1]['content'])
            return dict(move=next(iter(context['menu'])), signal='macro_f1',
                        previous_result=context['previous_result'], update='Luật', mechanism='Chọn đầu tiên')
        requests.append(sha256(serialized_request(messages, schema).encode()).hexdigest())
        raw = observed['plans'][len(requests)-1]
        return engine.validate_plan(raw, schema, feedback[0]) if feedback else raw

    with TemporaryDirectory() as tmp, patch.object(engine.RequestBudgetClient, 'chat',
                                                    side_effect=RuntimeError('Offline only')):
        if branch == '079':
            with patch.object(engine, 'advise', replay):
                engine.optimize(prepared, Path(tmp), state)
        else:
            h.optimize(prepared, Path(tmp), state, planner=replay)
    if state['status'] != 'done' or len(state['trials']) != 24 or digest(state['trials'][:8]) != warmup:
        raise ValueError(f'{branch}: unexpected trajectory or warmup')
    if requests != observed['request_sha256'] or summary(state) != observed['result']:
        raise ValueError(f'{branch}: request, CV or test mismatch')
    if branch == h.VERSION and checks(state) != observed['checks']:
        raise ValueError('Hypothesis checks disagree')
    print(branch, 'matched', len(requests), 'requests, 24 trials, test', state['test']['macro_f1'], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    args = parser.parse_args()
    data = args.csv.read_bytes()
    evidence = json.loads((engine.ROOT/'reports/evidence/092-phoneme.json').read_text())
    if sha256(data).hexdigest() != evidence['csv_sha256']:
        raise ValueError('Different CSV bytes')
    prepared = engine.prepare(studio_web.upload_frame(data), evidence['options'])
    for name in ('079', h.VERSION, 'first_valid'):
        verify(prepared, name, evidence['runs'][name], evidence['warmup_sha256'])


if __name__ == '__main__':
    main()
