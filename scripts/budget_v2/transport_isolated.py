"""Transport mitigation: do not reuse idle HTTP connections; keep retries disabled."""
import openai
import httpx
from scripts.budget_v2.client import RequestBudgetClient
from src.proposer import ProposerFatalError
from src.storage import write_json_atomic

class IsolatedConnectionClient(RequestBudgetClient):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._client=self._client.with_options(http_client=openai.DefaultHttpxClient(
            limits=httpx.Limits(max_keepalive_connections=0)),max_retries=0)
    def settings(self):
        return {**super().settings(),'http_keepalive_connections':0}
    def chat(self,*args,**kwargs):
        try:return super().chat(*args,**kwargs)
        except ProposerFatalError as exc:
            chain=[];item=exc
            while item is not None and len(chain)<8:
                chain.append(type(item).__name__);item=item.__cause__ or item.__context__
            write_json_atomic(self.ledger.parent/'transport_diagnostic.json',{'exception_types':chain})
            raise
