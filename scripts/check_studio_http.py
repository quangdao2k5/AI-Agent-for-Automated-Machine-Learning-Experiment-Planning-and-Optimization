"""Exercise Studio upload, status and saved evidence via loopback, without paid calls."""
import json
import os
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.request import Request, urlopen

from sklearn.datasets import load_iris

from scripts import studio_engine, studio_web
from src.proposer import ProposerBudgetExhausted


class QuietHandler(studio_web.Handler):
    def log_message(self, *args):
        pass


def fixture_response(client, messages, temperature=None, response_schema=None):
    fields = response_schema['properties']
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
    cases = [
        ('target', 'target_met', 'done', 1, None),
        ('maximize', 'proposal_error', 'error', 8, RuntimeError('fixture')),
        ('maximize', 'budget_exhausted', 'budget_exhausted', 8, ProposerBudgetExhausted('case_usd_limit')),
        ('maximize', 'search_complete', 'done', 24, None),
    ]
    rows = []
    for mode, code, status, count, failure in cases:
        options = dict(upload=uploaded['id'], name='Binary Iris.csv', metric='accuracy', mode=mode,
                       target=.8, label='target', positive='2')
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
            assert transport.call_count == {'target_met': 0, 'search_complete': 3}.get(code, 1)
        history = next(r for r in request('/api/history') if r['id'] == uid)
        assert history['status'] == state['status'] == status and state['stop_code'] == code
        assert len(state['trials']) == count and state['charged'] == 0 and state['test_rows'] == 20
        decisions = state['decisions']
        assert len(decisions) == (3 if count == 24 else 0)
        for event in decisions:
            assert event['plan']['choice'] in event['choices']
            assert event['measurements'][event['plan']['evidence']] == event['evidence']
            if event['stage'] == 'search':
                assert event['outcome']['status'] in ('met', 'missed')
        if decisions:
            assert decisions[1]['feedback']['previous_check'] == decisions[0]['outcome']
            assert decisions[2]['feedback']['previous_check'] == decisions[1]['outcome']
        rows.append(dict(stop_code=code, status=status, history=history['status'], trials=count,
                         cv=state['selected']['values']['accuracy'], test=state['test']['accuracy'],
                         test_rows=state['test_rows'], api_usd=state['charged'],
                         fixture_decision_choices=[len(d['choices']) for d in decisions]))
    return rows


def main():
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
