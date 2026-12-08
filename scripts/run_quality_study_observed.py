"""Same frozen experiment; record safe HTTP error codes without secrets or bodies."""
import sys,re,functools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import scripts.run_quality_study as study
from scripts.grounded_suite import sha
from src.storage import write_json_atomic
OriginalClient=study.RequestBudgetClient

def safe_code(value):
    return value if isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_.:-]{1,100}',value) else None

class ObservedClient(OriginalClient):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        call=self._client.chat.completions.create
        @functools.wraps(call)
        def observed(*a,**kw):
            try:return call(*a,**kw)
            except Exception as exc:
                body=getattr(exc,'body',None)
                if isinstance(body,dict) and isinstance(body.get('error'),dict):body=body['error']
                body=body if isinstance(body,dict) else {}
                details={'exception':type(exc).__name__,'http_status':getattr(exc,'status_code',None),
                         'code':safe_code(body.get('code')),'error_type':safe_code(body.get('type')),
                         'observer_sha256':sha(Path(__file__)),'request_payload_changed':False}
                write_json_atomic(self.ledger.parent/'transport_error_details.json',details)
                print('API_ERROR',details,flush=True)
                raise
        self._client.chat.completions.create=observed

if __name__=='__main__':
    study.RequestBudgetClient=ObservedClient
    study.main()
