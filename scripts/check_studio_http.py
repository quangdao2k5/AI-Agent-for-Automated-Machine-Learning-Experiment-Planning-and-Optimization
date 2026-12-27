"""Exercise Studio upload, status and saved evidence via loopback, without paid calls."""
import json
from io import BytesIO
import os
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zipfile import ZipFile

from sklearn.datasets import load_iris

from scripts import studio_engine, studio_hypothesis, studio_web
from src.proposer import ProposerBudgetExhausted


class QuietHandler(studio_web.Handler):
    def log_message(self, *args):
        pass


def fixture_response(client, messages, temperature=None, response_schema=None):
    fields = response_schema['properties']
    if 'move' in fields:
        plan = dict(move=fields['move']['enum'][0], signal='accuracy',
                    previous_result=fields['previous_result']['enum'][0],
                    update='Kiểm tra lượt trước', mechanism='Đề xuất ngoại tuyến')
        return SimpleNamespace(text=json.dumps(plan))
    feedback = json.loads(messages[-1]['content'])['feedback']
    check = feedback['previous_check']
    plan = dict(choice=fields['choice']['enum'][0], evidence=fields['evidence']['enum'][0],
                reason='Offline transport fixture', expectation='Offline fixture',
                previous_result=check['status'] if check else 'no_prior_plan')
    if 'choice_role' in fields:
        plan.update(choice_role='leader' if plan['choice'] in feedback['leader_ids'] else 'alternative',
                    expected_min_score=.90)
    return SimpleNamespace(text=json.dumps(plan))


def check(url):
    def request(path, body=None):
        req = Request(url + path, data=body, headers={'X-Studio': 'local'})
        with urlopen(req, timeout=10) as response:
            return json.load(response)

    frame = load_iris(as_frame=True).frame.query('target > 0')
    uploaded = request('/api/upload', frame.to_csv(index=False).encode())
    try:
        request('/api/runs', json.dumps(dict(upload=uploaded['id'], strategy='unknown')).encode())
    except HTTPError as exc:
        assert exc.code == 400 and 'lập kế hoạch' in json.load(exc)['error']
    else:
        raise AssertionError('Unknown strategy accepted')
    cases = [
        ('target', 'target_met', 'done', 1, None),
        ('maximize', 'proposal_error', 'error', 8, RuntimeError('fixture')),
        ('maximize', 'budget_exhausted', 'budget_exhausted', 8, ProposerBudgetExhausted('case_usd_limit')),
        ('maximize', 'search_complete', 'done', 24, None),
    ]
    rows = []
    for strategy, mode, code, status, count, failure in [
            (strategy, *case) for strategy in (None, '079') for case in cases]:
        options = dict(upload=uploaded['id'], name='Binary Iris.csv', metric='accuracy', mode=mode,
                       target=.8, label='target', positive='2')
        if strategy:
            options['strategy'] = strategy
        expected = strategy or studio_hypothesis.VERSION
        full_calls = 3 if expected == '079' else 16
        with patch.object(studio_engine.RequestBudgetClient, 'chat', autospec=True,
                          side_effect=failure or fixture_response) as transport:
            uid = request('/api/runs', json.dumps(options).encode())['id']
            deadline = time.monotonic() + 240
            while time.monotonic() < deadline:
                state = request('/api/runs/' + uid)
                if state['status'] != 'running':
                    break
                time.sleep(.1)
            else:
                raise TimeoutError('Studio session still running')
            assert transport.call_count == {'target_met': 0, 'search_complete': full_calls}.get(code, 1)
        history = next(r for r in request('/api/history') if r['id'] == uid)
        saved = json.loads((studio_web.DATA/'runs'/uid/'request.json').read_text())
        assert history['strategy'] == state['strategy'] == saved['strategy'] == expected
        assert history['status'] == state['status'] == status and state['stop_code'] == code
        assert len(state['trials']) == count and state['charged'] == 0 and state['cv_rows'] == len(frame)
        assert history['evaluation'] == saved['evaluation'] == state['evaluation'] == 'full_cv'
        assert 'test' not in state and 'test_rows' not in state and 'test_score' not in history
        assert history['cv_score'] == state['selected']['values']['accuracy']
        for trial in state['trials']:
            assert len(trial['repeats']) == 3
            for rep in trial['repeats']:
                assert sum(rep[k] for k in ('TP','FP','TN','FN')) == len(frame)
        bundle = url + '/api/runs/' + uid + '/model.zip'
        if status == 'error':
            assert state['export'] == 'unavailable'
            try:
                urlopen(bundle, timeout=10).close()
            except HTTPError as exc:
                assert exc.code == 404
            else:
                raise AssertionError('Unexpected export from failed run')
        else:
            assert state['export'] == 'ready'
            with urlopen(bundle, timeout=10) as resp, ZipFile(BytesIO(resp.read())) as zipped:
                meta = json.loads(zipped.read('metadata.json'))
                assert meta['train_rows'] == meta['cv_rows'] == state['train_rows'] == len(frame)
                assert meta['cv_metrics'] == state['selected']['values']
                assert (meta['strategy'], meta['trials'], meta['stop_code']) == (expected, count, code)
                assert meta['winner'] == state['winner'] and meta['cutoff'] == state['selected']['cutoff']
        decisions = state['decisions']
        assert len(decisions) == (full_calls if count == 24 else 0)
        for event in decisions:
            if expected == studio_hypothesis.VERSION:
                context = event['context']
                assert event['plan']['move'] in context['menu']
                assert event['plan']['previous_result'] == context['previous_result']
                assert event['outcome']['signal'] == event['plan']['signal']
                continue
            assert event['plan']['choice'] in event['choices']
            assert event['measurements'][event['plan']['evidence']] == event['evidence']
            if event['stage'] == 'search':
                assert event['outcome']['status'] in ('met', 'missed')
        if decisions and expected == '079':
            assert decisions[1]['feedback']['previous_check'] == decisions[0]['outcome']
            assert decisions[2]['feedback']['previous_check'] == decisions[1]['outcome']
        elif decisions:
            for prev, current in zip(decisions, decisions[1:]):
                assert current['context']['previous_check'] == prev['outcome']
        rows.append(dict(strategy=expected, stop_code=code, status=status, history=history['status'], trials=count,
                         cv=state['selected']['values']['accuracy'], cv_rows=state['cv_rows'],
                         train_rows=state.get('train_rows'), api_usd=state['charged'],
                         fixture_decision_choices=[len(d['choices'] if expected == '079' else d['context']['menu'])
                                                   for d in decisions]))
    return rows


def main():
    studio_web.configure_live_model()
    with tempfile.TemporaryDirectory() as tmp, patch.object(studio_web, 'DATA', Path(tmp)), patch.dict(
        os.environ, OPENAI_API_KEY='offline', OPENAI_BASE_URL='http://127.0.0.1:1/v1'
    ), ThreadingHTTPServer(('127.0.0.1', 0), QuietHandler) as server:
        (studio_web.DATA / 'uploads').mkdir()
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            rows = check(f'http://127.0.0.1:{server.server_port}')
        finally:
            server.shutdown()
            worker.join()
        print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
