"""Opt-in v2 transport, using calibrated request-specific input estimates.
Caller must hold an exclusive study ledger lock, as frozen runners do.
No automatic retry or default activation; historical v1 clients are unchanged.
"""
import json
import time
from pathlib import Path
from scripts.run_budget_calibration import append,read_rows
from scripts.selection_v2.guard import admission, quote
from src.llm.client import LLMClient,LLMResponse,LLMOutputError
from src.llm.payload import factor_schema
from src.proposer import ProposerFatalError
from src.storage import write_json_atomic


class RequestBudgetClient(LLMClient):
    def __init__(self, root, config, ledger, session, *, profile, case_cap):
        self.profile, self.case_cap = profile, case_cap
        self.root,self.config,self.ledger,self.session=root,config,Path(ledger),session
        spec=config['model']
        super().__init__(model=spec['id'],max_tokens=config['max_output_tokens'],
                         require_model_match=True,request_timeout=config.get('api_timeout_seconds',300.))
        import openai, httpx
        self._client=self._client.with_options(http_client=openai.DefaultHttpxClient(limits=httpx.Limits(max_keepalive_connections=0)),max_retries=0)

    def settings(self):
        return {'model':self.model,'runtime':'model-selection-budget-v2','max_completion_tokens':self.max_tokens,
                'reasoning_effort':self.config['model']['reasoning_effort'],'sdk_retries':0,'api_timeout_seconds':self.config.get('api_timeout_seconds',180.),
                'stage_cap_usd':self.config['stage_cap_usd'],'max_stage_api_attempts':self.config['max_stage_api_attempts'],
                'case_cap_usd':self.case_cap, 'input_profile':self.profile}

    def chat(self,messages,temperature=None,response_schema=None):
        if (self.ledger.parent/'STOP').exists():
            raise ProposerFatalError('Stage STOP exists; no API call')
        rows=read_rows(self.ledger)
        request_quote=quote(messages,response_schema,self.config,self.profile)
        reserve=admission(self.root,self.config,rows,self.session,self.case_cap,request_quote)
        row={'session':self.session,'model':self.model,'status':'unknown','reserved_usd':reserve, 'request_quote':request_quote}
        rows.append(row);append(self.ledger,row)
        start=time.perf_counter()
        try:
            response=self._client.chat.completions.create(model=self.model,messages=messages,
                max_completion_tokens=self.max_tokens,**({'reasoning_effort':self.config['model']['reasoning_effort']} if self.config['model']['reasoning_effort'] is not None else {}),
                store=False,service_tier='default',response_format={'type':'json_schema','json_schema':{
                    'name':'experiment_decision','strict':True,'schema':factor_schema(response_schema)}})
        except Exception as exc:
            write_json_atomic(self.ledger.parent/'last_api_error.json',{'type':type(exc).__name__,'model':self.model})
            raise ProposerFatalError('API failure; reservation retained, no retry') from None
        usage=response.usage
        if usage is None or response.model!=self.model:
            raise ProposerFatalError('Missing usage or model mismatch; reservation retained')
        cached=getattr(getattr(usage,'prompt_tokens_details',None),'cached_tokens',0) or 0
        spec=self.config['model']
        if (type(usage.prompt_tokens) is not int or type(usage.completion_tokens) is not int
                or type(cached) is not int or not 0<=cached<=usage.prompt_tokens
                or usage.completion_tokens<0 or usage.prompt_tokens<0):
            raise ProposerFatalError('Invalid usage; reservation retained')
        upper=(usage.prompt_tokens*spec['input']+usage.completion_tokens*spec['output'])/1e6
        cost=upper-cached*(spec['input']-spec['cached'])/1e6
        anomaly = (upper>reserve+1e-12 or usage.prompt_tokens>request_quote['input_tokens_reserved']
                   or usage.completion_tokens>self.max_tokens or usage.prompt_tokens>spec['context'])
        choice=response.choices[0] if response.choices else None
        row.update(status='response',budget_anomaly=anomaly,prompt_tokens=usage.prompt_tokens,completion_tokens=usage.completion_tokens,
                   cached_tokens=cached,reasoning_tokens=getattr(getattr(usage,'completion_tokens_details',None),'reasoning_tokens',0),
                   upper_cost_usd=upper,cost_usd=cost,response_id=response.id,
                   finish_reason=choice.finish_reason if choice else 'missing')
        rows[-1]=row
        tmp=self.ledger.with_suffix('.tmp');tmp.write_text(''.join(json.dumps(r)+'\n' for r in rows));tmp.replace(self.ledger)
        if anomaly:
            raise ProposerFatalError('Measured usage exceeded estimate; actual cost saved, further calls blocked')
        result=LLMResponse(text=(choice.message.content or '') if choice else '',model=response.model,
                prompt_tokens=usage.prompt_tokens,completion_tokens=usage.completion_tokens,
                total_tokens=usage.total_tokens,cached_prompt_tokens=cached,response_id=response.id,
                latency_seconds=time.perf_counter()-start,finish_reason=choice.finish_reason if choice else 'missing')
        self.tracker.record(result)
        if self.audit_callback:self.audit_callback()
        if not choice or getattr(choice.message,'refusal',None) or result.finish_reason!='stop' or not result.text:
            raise LLMOutputError('Incomplete or refused output')
        return result
