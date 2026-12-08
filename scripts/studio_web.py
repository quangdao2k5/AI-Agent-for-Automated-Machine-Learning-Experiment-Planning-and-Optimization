"""Local ML experiment studio. Start with python -m scripts.studio_web."""
import argparse
import json
import re
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from sklearn.datasets import load_breast_cancer

from scripts.build_session_replay import OUTPUT as REPLAY
from scripts.studio_engine import ROOT, optimize, parse_csv, prepare
from src.storage import write_json_atomic

DATA = ROOT/'results/studio'
ASSETS = ROOT/'web/studio'
MAX = 12 * 1024 * 1024
RUN_LOCK = threading.Lock()


def read(path):
    state = json.loads(path.read_text())
    # Older sessions recorded a partial result as done. Project it accurately
    # when reading history and detail, keeping the saved evidence byte-identical.
    if state.get('status') == 'done' and 'stop_code' not in state:
        reason = state.get('stop', '')
        if reason.startswith('Dừng trước lần gọi vượt trần API'):
            state.update(status='budget_exhausted', activity=reason)
        elif reason.startswith(('Dừng gọi GPT (', 'Dừng khi đánh giá ')):
            state.update(status='error', activity=reason)
    return state


def work(prepared, folder, state):
    try:
        optimize(prepared,folder,state)
    except Exception as exc:
        state.update(status='error', stop_code='execution_error',
                     activity=f'Phiên gián đoạn ({type(exc).__name__}): {str(exc)[:220]}')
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
        if self.path=='/api/history':
            paths=sorted(DATA.glob('runs/*/state.json'),key=lambda p:p.stat().st_mtime,reverse=True)
            return self.reply([{k:s[k] for k in ('id','name','status','goal')} for s in map(read,paths)])
        match=re.fullmatch('/api/runs/([a-f0-9]{32})',self.path)
        if match and (p:=DATA/'runs'/match[1]/'state.json').is_file():
            return self.reply(read(p))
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
                frame=parse_csv(raw)
                uid=uuid.uuid4().hex
                binary={c:frame[c].unique().tolist() for c in frame if frame[c].nunique()==2 and frame[c].str.strip().ne('').all()}
                if not binary:
                    raise ValueError('CSV chưa có cột nhãn nhị phân hợp lệ.')
                (DATA/'uploads'/uid).write_bytes(raw)
                return self.reply(dict(id=uid,columns=list(frame),binary=binary,rows=len(frame)))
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
                prepared=prepare(parse_csv(path.read_bytes()),opts)
                uid=uuid.uuid4().hex
                folder=DATA/'runs'/uid
                state=dict(id=uid,name=str(opts.get('name','CSV'))[:180],status='running',activity='Đo Logistic Regression khởi tạo',
                           goal=prepared[-1],label=opts['label'],positive=opts['positive'],usage=0.,charged=0.,calls=0,
                           trials=[],decisions=[],rows=len(prepared[1]),features=prepared[0].shape[1])
                write_json_atomic(folder/'request.json',opts)
                write_json_atomic(folder/'state.json',state)
                threading.Thread(target=work,args=(prepared,folder,state),daemon=True).start()
            except BaseException:
                RUN_LOCK.release()
                raise
            self.reply({'id':uid},201)
        except (ValueError,KeyError,TypeError,OverflowError) as exc:
            self.reply({'error':str(exc)[:300]},400)


def main():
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
        s=read(p)
        if s['status']=='running':
            rows=read_rows(p.parent/'ledger.jsonl')
            s.update(status='error',stop_code='server_interrupted',activity='Phiên bị ngắt khi web đóng.',charged=float(spend(rows)),usage=float(spend(rows,False)),calls=len(rows))
            write_json_atomic(p,s)
    print(f'ML Studio · http://127.0.0.1:{port}',flush=True)
    server.serve_forever()


if __name__=='__main__':
    main()
