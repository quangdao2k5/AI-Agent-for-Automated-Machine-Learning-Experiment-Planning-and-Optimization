"""Versioned selection transport; omit reasoning_effort for non-reasoning models.
Other accounting and raw-response handling match grounded_runtime/client.py.
"""
import json
import time
from pathlib import Path
from scripts.run_budget_calibration import append,read_rows
from scripts.grounded_runtime.budget import admission
from src.llm.client import LLMClient,LLMResponse,LLMOutputError
from src.llm.payload import factor_schema
from src.proposer import ProposerFatalError
from src.storage import write_json_atomic


class SelectionClient(LLMClient):
    def __init__(self, root, config, ledger, session):
        self.root,self.config,self.ledger,self.session=root,config,Path(ledger),session
        spec=config['model']
        super().__init__(model=spec['id'],max_tokens=config['max_output_tokens'],
                         require_model_match=True,request_timeout=60.)

    def settings(self):
        return {'model':self.model,'runtime':'grounded-runtime-v1','max_completion_tokens':self.max_tokens,
                'reasoning_effort':self.config['model']['reasoning_effort'],'sdk_retries':0,
                'stage_cap_usd':self.config['stage_cap_usd'],'max_stage_api_attempts':self.config['max_stage_api_attempts']}

    def chat(self,messages,temperature=None,response_schema=None):
        rows=read_rows(self.ledger)
        reserve=admission(self.root,self.config,rows,self.session)
        row={'session':self.session,'model':self.model,'status':'unknown','reserved_usd':reserve}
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
                or not 0<=usage.completion_tokens<=self.max_tokens
                or usage.prompt_tokens>spec['context']):
            raise ProposerFatalError('Invalid usage; reservation retained')
        upper=(usage.prompt_tokens*spec['input']+usage.completion_tokens*spec['output'])/1e6
        cost=upper-cached*(spec['input']-spec['cached'])/1e6
        if upper>reserve+1e-12:raise ProposerFatalError('Reservation accounting violated')
        choice=response.choices[0] if response.choices else None
        row.update(status='response',prompt_tokens=usage.prompt_tokens,completion_tokens=usage.completion_tokens,
                   cached_tokens=cached,reasoning_tokens=getattr(getattr(usage,'completion_tokens_details',None),'reasoning_tokens',0),
                   upper_cost_usd=upper,cost_usd=cost,response_id=response.id,
                   finish_reason=choice.finish_reason if choice else 'missing')
        rows[-1]=row
        tmp=self.ledger.with_suffix('.tmp');tmp.write_text(''.join(json.dumps(r)+'\n' for r in rows));tmp.replace(self.ledger)
        result=LLMResponse(text=(choice.message.content or '') if choice else '',model=response.model,
                prompt_tokens=usage.prompt_tokens,completion_tokens=usage.completion_tokens,
                total_tokens=usage.total_tokens,cached_prompt_tokens=cached,response_id=response.id,
                latency_seconds=time.perf_counter()-start,finish_reason=choice.finish_reason if choice else 'missing')
        self.tracker.record(result)
        if self.audit_callback:self.audit_callback()
        if not choice or getattr(choice.message,'refusal',None) or result.finish_reason!='stop' or not result.text:
            raise LLMOutputError('Incomplete or refused output')
        return result
