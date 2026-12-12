"""Local ML experiment studio. Start with python -m scripts.studio_web."""
import argparse
import csv
import io
import json
import re
import shutil
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.datasets import load_breast_cancer

from scripts.build_session_replay import OUTPUT as REPLAY
from scripts import studio_engine
from scripts.studio_engine import ROOT, optimize, prepare
from scripts.studio_export import export_model
from src.storage import write_json_atomic

DATA = ROOT/'results/studio'
ASSETS = ROOT/'web/studio'
MAX = 12 * 1024 * 1024
RUN_LOCK = threading.Lock()


def configure_live_model():
    """Keep historical 079 studies immutable. Switch the web process only."""
    selection=json.loads((ROOT/'configs/selected_llm_v4.json').read_text())
    model,profile=selection['model'],selection['input_profile']
    if model['id'] != 'gpt-5.4-nano-2026-03-17' or profile['model']!=model['id']:
        raise ValueError('Cấu hình model và hồ sơ tính chi phí không khớp.')
    studio_engine.POLICY=dict(studio_engine.POLICY,model=model,input_profile=profile)


def upload_frame(raw):
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError as exc:
        raise ValueError('Hãy lưu CSV bằng mã hóa UTF-8 rồi tải lại.') from exc
    if '\x00' in text:
        raise ValueError('Tệp chứa ký tự không hợp lệ. Hãy xuất lại dưới dạng CSV UTF-8.')
    reader = csv.reader(io.StringIO(text, newline=''), strict=True)
    try:
        header = next((row for row in reader if row), [])
        if len(header) < 2 or any(not c.strip() for c in header) or len(set(header)) != len(header):
            raise ValueError('CSV cần ít nhất hai cột có tên riêng, phân cách bằng dấu phẩy.')
        records = []
        for row in reader:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f'Dòng {reader.line_num} có {len(row)} ô, tiêu đề có {len(header)} cột. '
                                 'Hãy kiểm tra dấu phẩy và ô trống ở cuối dòng.')
            records.append(row)
    except csv.Error as exc:
        raise ValueError(f'Không đọc được CSV ở dòng {reader.line_num}. Kiểm tra dấu ngoặc kép và độ dài ô.') from exc
    if not records:
        raise ValueError('Tệp chưa có hàng dữ liệu.')
    return pd.DataFrame(records, columns=header)


def upload_info(frame):
    binary = {}
    issues = {}
    for name, column in frame.items():
        values = column.unique()
        if len(values) == 2 and all(value.strip() for value in values):
            binary[name] = values.tolist()
        present = column[~column.isin(['', '?', 'NA', 'NaN', 'null'])]
        if present.empty:
            issues[name] = 'chỉ có giá trị thiếu'
        else:
            numeric = pd.to_numeric(present, errors='coerce')
            if numeric.isna().any():
                issues[name] = 'có giá trị ngoài dạng số'
            elif np.isinf(numeric).any():
                issues[name] = 'có giá trị vô cực'
    if not binary:
        raise ValueError('Cần một cột nhãn có đúng hai giá trị khác nhau, không có ô trống.')
    return dict(columns=list(frame), binary=binary, rows=len(frame), feature_issues=issues)


def read(path, *, startup=False):
    state = json.loads(path.read_text())
    if state.get('status') == 'done' and state.get('export') == 'pending':
        if startup:
            state['export'] = 'ready' if (path.parent/'model.zip').is_file() else 'failed'
            write_json_atomic(path, state)
        else:
            state.update(status='running', activity='Đang kiểm tra gói mô hình')
    if state.get('export') == 'ready' and not (path.parent/'model.zip').is_file():
        state['export'] = 'failed'
    # Older sessions recorded a partial result as done. Project it accurately
    # when reading history and detail, keeping the saved evidence byte-identical.
    if state.get('status') == 'done' and 'stop_code' not in state:
        reason = state.get('stop', '')
        if reason.startswith('Dừng trước lần gọi vượt trần API'):
            state.update(status='budget_exhausted', activity=reason)
        elif reason.startswith(('Dừng gọi GPT (', 'Dừng khi đánh giá ')):
            state.update(status='error', activity=reason)
    return state


def work(prepared, folder, state, negative):
    try:
        optimize(prepared,folder,state)
        if state['status'] == 'done':
            try:
                export_model(prepared, folder, state, negative)
                state['export'] = 'ready'
            except Exception as exc:
                state.update(export='failed', export_error=type(exc).__name__)
        else:
            state['export'] = 'unavailable'
        write_json_atomic(folder/'state.json', state)
    except Exception as exc:
        state.update(status='error', stop_code='execution_error', export='unavailable',
                     activity=f'Phiên gián đoạn ({type(exc).__name__}).')
        write_json_atomic(folder/'state.json',state)
    finally:
        RUN_LOCK.release()


class Handler(BaseHTTPRequestHandler):
    def send_data(self, status, body, mime):
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(body)

    def reply(self, data, status=200):
        self.send_data(status,json.dumps(data,ensure_ascii=False,allow_nan=False).encode(),'application/json; charset=utf-8')

    def local(self):
        host = self.headers.get('Host','')
        allowed = {f'{name}:{self.server.server_port}' for name in ('localhost','127.0.0.1')}
        return host in allowed and self.headers.get('Origin',f'http://{host}')==f'http://{host}'

    def do_GET(self):
        if not self.local():
            return self.reply({'error':'Chỉ truy cập từ localhost.'},403)
        assets = {'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript'),'/app.css':('app.css','text/css')}
        if self.path in assets:
            name,mime=assets[self.path]
            return self.send_data(200,(ASSETS/name).read_bytes(),mime)
        if self.path=='/sample.csv':
            dataset=load_breast_cancer(as_frame=True)
            frame=dataset.data.copy()
            frame['diagnosis']=dataset.target.map({0:'malignant',1:'benign'})
            return self.send_data(200,frame.to_csv(index=False).encode(),'text/csv')
        if self.path == '/api/demo':
            return self.reply(read(ROOT/'artifacts/studio_release/demo.json'))
        if self.path=='/api/history':
            paths=sorted(DATA.glob('runs/*/state.json'),key=lambda p:p.stat().st_mtime,reverse=True)
            items = []
            for path in paths:
                state = read(path)
                item = {k: state[k] for k in ('id','name','status','goal')}
                item.update(updated_at=path.stat().st_mtime, trials=len(state['trials']),
                            test_score=state.get('test', {}).get(state['goal']['metric']))
                items.append(item)
            return self.reply(items)
        match=re.fullmatch('/api/runs/([a-f0-9]{32})',self.path)
        if match and (p:=DATA/'runs'/match[1]/'state.json').is_file():
            return self.reply(read(p))
        download = re.fullmatch('/api/runs/([a-f0-9]{32})/model.zip', self.path)
        if download:
            folder = DATA/'runs'/download[1]
            if (folder/'state.json').is_file():
                state = read(folder/'state.json')
                if state['status'] == 'done' and state.get('export') == 'ready':
                    with (folder/'model.zip').open('rb') as stream:
                        self.send_response(200)
                        self.send_header('Content-Type', 'application/zip')
                        self.send_header('Content-Disposition', f'attachment; filename="ml-studio-{download[1]}.zip"')
                        self.send_header('Content-Length', str((folder/'model.zip').stat().st_size))
                        self.send_header('Cache-Control', 'no-store')
                        self.send_header('X-Content-Type-Options', 'nosniff')
                        self.end_headers()
                        return shutil.copyfileobj(stream, self.wfile)
            return self.reply({'error':'Phiên này chưa có gói mô hình.'},404)
        if self.path=='/artifacts/session_replay/maternal_42.html':
            return self.send_data(200,REPLAY.read_bytes(),'text/html; charset=utf-8')
        if self.path in {'/artifacts/feedback_full_session/results.json', *[
                '/artifacts/feedback_full_session/sessions/maternal_42/feedback/'+n+'.json'
                for n in ('search_after_8','search_after_16','search_lock','threshold','complete')]}:
            return self.send_data(200,(ROOT/self.path[1:]).read_bytes(),'application/json')
        self.reply({'error':'Không tìm thấy.'},404)

    def do_POST(self):
        if not self.local() or self.headers.get('X-Studio')!='local':
            return self.reply({'error':'Yêu cầu không hợp lệ.'},403)
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=MAX:
                return self.reply({'error':'Tệp trống hoặc vượt 12 MiB.'},413)
            raw=self.rfile.read(length)
            if self.path=='/api/upload':
                info = upload_info(upload_frame(raw))
                uid=uuid.uuid4().hex
                (DATA/'uploads'/uid).write_bytes(raw)
                return self.reply(dict(id=uid, **info))
            if self.path!='/api/runs':
                return self.reply({'error':'Không tìm thấy.'},404)
            opts=json.loads(raw)
            if not isinstance(opts,dict) or not re.fullmatch('[a-f0-9]{32}',opts.get('upload','')):
                raise ValueError('Cần tải lại tệp CSV.')
            path=DATA/'uploads'/opts['upload']
            if not path.exists():
                raise ValueError('Không tìm thấy dữ liệu đã tải.')
            if not RUN_LOCK.acquire(blocking=False):
                return self.reply({'error':'Đang có một phiên chạy. Xem tiến độ trong Lịch sử phiên.'},409)
            try:
                frame=upload_frame(path.read_bytes())
                prepared=prepare(frame,opts)
                negative=next(v for v in frame[opts['label']].unique() if v != opts['positive'])
                uid=uuid.uuid4().hex
                folder=DATA/'runs'/uid
                state=dict(id=uid,name=str(opts.get('name','CSV'))[:180],status='running',activity='Đo Logistic Regression khởi tạo',
                           agent_model=studio_engine.POLICY['model']['id'], export='pending',
                           goal=prepared[-1],label=opts['label'],positive=opts['positive'],usage=0.,charged=0.,calls=0,
                           trials=[],decisions=[],rows=len(prepared[1]),features=prepared[0].shape[1])
                write_json_atomic(folder/'request.json',opts)
                write_json_atomic(folder/'state.json',state)
                threading.Thread(target=work,args=(prepared,folder,state,negative),daemon=True).start()
            except BaseException:
                RUN_LOCK.release()
                raise
            self.reply({'id':uid},201)
        except (ValueError,KeyError,TypeError,OverflowError) as exc:
            self.reply({'error':str(exc)[:300]},400)


def main():
    configure_live_model()
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8765)
    port=parser.parse_args().port
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    (DATA/'uploads').mkdir(parents=True,exist_ok=True)
    import fcntl
    lock=(DATA/'server.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    from scripts.grounded_runtime.budget import spend
    from scripts.run_budget_calibration import read_rows
    for p in DATA.glob('runs/*/state.json'):
        s=read(p, startup=True)
        if s['status']=='running':
            rows=read_rows(p.parent/'ledger.jsonl')
            s.update(status='error',stop_code='server_interrupted',export='unavailable',activity='Phiên bị ngắt khi web đóng.',charged=float(spend(rows)),usage=float(spend(rows,False)),calls=len(rows))
            write_json_atomic(p,s)
    print(f'ML Studio · http://127.0.0.1:{port}',flush=True)
    server.serve_forever()


if __name__=='__main__':
    main()
