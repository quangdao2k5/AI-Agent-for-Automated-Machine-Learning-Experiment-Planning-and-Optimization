"""Bounded OpenAI calls with structured output, safe errors and per-attempt usage."""
from __future__ import annotations

import os
import math
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from src.proposer import ProposerFatalError, ProposerBudgetExhausted

MAX_RETRIES = 3  # Total API attempts per proposal; SDK retries are disabled.
RETRY_BASE_DELAY = 1.0

# Standard text-only pricing and context limit checked 2026-10-23.
# Conservative admission: no cache discount; reserve a full input context plus
# capped output BEFORE each attempt. This is a session guard, not an account cap.
COST_MODEL = 'gpt-4o-mini-2024-07-18'
COST_POLICY = {'model': COST_MODEL, 'context_tokens': 128000,
               'input_per_million_usd': 0.15, 'output_per_million_usd': 0.60,
               'checked_on': '2026-10-23', 'service_tier': 'default',
               'cache_discount_for_admission': False, 'unknown_usage': 'stop'}


@dataclass
class LLMResponse:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_seconds: float = 0.0
    model: str = ""
    cached_prompt_tokens: int = 0
    response_id: str = ""
    finish_reason: str = "stop"


@dataclass
class LLMUsageTracker:
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_calls: int = 0  # Successful HTTP responses, including refused/truncated outputs.
    total_latency: float = 0.0
    call_log: list[dict] = field(default_factory=list)
    total_cached_prompt_tokens: int = 0

    def record(self, resp: LLMResponse) -> None:
        self.total_prompt_tokens += resp.prompt_tokens
        self.total_completion_tokens += resp.completion_tokens
        self.total_cached_prompt_tokens += resp.cached_prompt_tokens
        self.total_calls += 1
        self.total_latency += resp.latency_seconds
        self.call_log.append({
            "status": "response", "timestamp": datetime.now(timezone.utc).isoformat(),
            "prompt_tokens": resp.prompt_tokens, "completion_tokens": resp.completion_tokens,
            "cached_prompt_tokens": resp.cached_prompt_tokens, "total_tokens": resp.total_tokens,
            "latency_seconds": resp.latency_seconds, "model": resp.model,
            "response_id": resp.response_id, "finish_reason": resp.finish_reason,
        })

    def record_error(self, model: str, seconds: float, kind: str, status_code=None) -> None:
        # Do not persist exception text/headers: API errors can contain credentials.
        self.total_latency += seconds
        self.call_log.append({"status": "error", "model": model, "error_type": kind,
                              "status_code": status_code, "latency_seconds": seconds,
                              "usage_known": False, "timestamp": datetime.now(timezone.utc).isoformat()})

    @property
    def total_tokens(self) -> int:
        return self.total_prompt_tokens + self.total_completion_tokens

    def to_dict(self) -> dict:
        return {
            "total_prompt_tokens": self.total_prompt_tokens,
            "total_completion_tokens": self.total_completion_tokens,
            "total_cached_prompt_tokens": self.total_cached_prompt_tokens,
            "total_tokens": self.total_tokens, "total_calls": self.total_calls,
            "total_attempts": len(self.call_log),
            "failed_attempts": sum(c["status"] == "error" for c in self.call_log),
            "unknown_usage_attempts": sum(c["status"] == "unknown" for c in self.call_log),
            "total_latency_seconds": self.total_latency,
            "cost_usd": None,
            "cost_note": "Use dated pricing for returned model and cached/uncached input; no invoice estimate assigned.",
        }


class LLMOutputError(ValueError):
    """A received response cannot be executed; retry under the session limit."""


class LLMClient:
    def __init__(self, model=None, api_key=None, temperature=0.3, max_tokens=2000,
                 request_timeout=60.0, max_session_attempts=None, max_session_tokens=None,
                 require_model_match=False, max_session_cost_usd=None):
        import openai
        load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=False)
        key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.model = model or os.environ.get("OPENAI_MODEL", "")
        if not key or not self.model:
            raise ValueError("Set OPENAI_API_KEY and OPENAI_MODEL in environment or local .env")
        if not 0 <= temperature <= 2 or type(max_tokens) is not int or max_tokens < 1:
            raise ValueError("Invalid temperature or output-token limit")
        self._client = openai.OpenAI(api_key=key, timeout=request_timeout, max_retries=0)
        self.temperature, self.max_tokens = temperature, max_tokens
        self.request_timeout = request_timeout
        self.tracker = LLMUsageTracker()
        self.audit_callback = None
        for cap in (max_session_attempts, max_session_tokens):
            if cap is not None and (type(cap) is not int or cap < 1):
                raise ValueError('Session resource limits must be positive integers')
        self.max_session_attempts = max_session_attempts
        self.max_session_tokens = max_session_tokens
        self.require_model_match = require_model_match
        if max_session_cost_usd is not None:
            if (type(max_session_cost_usd) not in (int, float) or not math.isfinite(max_session_cost_usd)
                    or max_session_cost_usd <= 0):
                raise ValueError('USD cap must be finite and positive')
            if self.model != COST_MODEL or not require_model_match or max_tokens > 16384:
                raise ValueError('USD guard requires the supported snapshot, model match and valid output cap')
        self.max_session_cost_usd = max_session_cost_usd

    def settings(self):
        return {**({'max_session_cost_usd': self.max_session_cost_usd, 'cost_policy': dict(COST_POLICY)}
                   if self.max_session_cost_usd is not None else {}),
                "model": self.model, "temperature": self.temperature,
                "max_completion_tokens": self.max_tokens, "request_timeout_seconds": self.request_timeout,
                "api_max_attempts_per_proposal": MAX_RETRIES, "sdk_retries": 0,
                "endpoint": "chat.completions", "response_format": "json_schema_strict",
                'max_session_attempts': self.max_session_attempts,
                'max_session_tokens': self.max_session_tokens,
                'require_model_match': self.require_model_match}

    def _check_budget(self):
        if self.max_session_attempts is not None and len(self.tracker.call_log) >= self.max_session_attempts:
            raise ProposerBudgetExhausted('API attempt cap reached')
        # This is a measured-usage stop threshold, not an invoice guarantee.
        # The response that reaches it is retained; no further request is sent.
        if self.max_session_tokens is not None and self.tracker.total_tokens >= self.max_session_tokens:
            raise ProposerBudgetExhausted('Observed token stop threshold reached')
        if self.max_session_cost_usd is not None:
            spent = 0.0
            for call in self.tracker.call_log:
                if call['status'] != 'response' or call.get('usage_known') is False:
                    raise ProposerBudgetExhausted('Unknown API usage; reconcile before any further paid request')
                if call['model'] != COST_MODEL:
                    raise ProposerBudgetExhausted('Unknown model pricing; paid requests stopped')
                spent += (call['prompt_tokens'] * 0.15 + call['completion_tokens'] * 0.60) / 1e6
            reserve = (128000 * 0.15 + self.max_tokens * 0.60) / 1e6
            if spent + reserve > self.max_session_cost_usd:
                raise ProposerBudgetExhausted('USD cap: insufficient funds for conservative next-request reservation')

    def _notify(self):
        if self.audit_callback:
            self.audit_callback()

    def chat(self, messages, temperature=None, response_schema=None) -> LLMResponse:
        import openai
        for attempt in range(MAX_RETRIES):
            self._check_budget()
            reserved = None
            if self.max_session_cost_usd is not None:
                reserved = {'status': 'unknown', 'model': self.model, 'usage_known': False,
                            'latency_seconds': 0.0, 'reason': 'Request reserved before network call',
                            'timestamp': datetime.now(timezone.utc).isoformat()}
                self.tracker.call_log.append(reserved)
                self._notify()  # Durable before dispatch; resume fails closed after interruption.
            start = time.perf_counter()
            try:
                kwargs = {"model": self.model, "messages": messages,
                          "temperature": self.temperature if temperature is None else temperature,
                          "max_completion_tokens": self.max_tokens, "store": False}
                if self.max_session_cost_usd is not None:
                    kwargs['service_tier'] = 'default'
                if response_schema is not None:
                    kwargs["response_format"] = {"type": "json_schema", "json_schema": {
                        "name": "experiment_decision", "strict": True, "schema": response_schema}}
                response = self._client.chat.completions.create(**kwargs)
            except openai.APIError as exc:
                if reserved is not None:
                    self.tracker.call_log.remove(reserved)
                self.tracker.record_error(self.model, time.perf_counter()-start,
                                          type(exc).__name__, getattr(exc, "status_code", None))
                self._notify()
                retryable = isinstance(exc, (openai.APIConnectionError, openai.APITimeoutError,
                                             openai.RateLimitError, openai.InternalServerError))
                quota = getattr(exc, "code", None) == "insufficient_quota"
                if not retryable or quota or attempt == MAX_RETRIES-1:
                    raise ProposerFatalError(f"OpenAI {type(exc).__name__}; session stopped, inspect safe api_calls.jsonl") from None
                time.sleep(RETRY_BASE_DELAY * 2**attempt)
                continue
            usage = response.usage
            if usage is None:
                if reserved is None:
                    self.tracker.call_log.append({'status': 'unknown', 'model': self.model,
                        'usage_known': False, 'latency_seconds': time.perf_counter()-start,
                        'reason': 'API response omitted usage'})
                self._notify()
                raise ProposerFatalError('API usage missing; paid requests stopped')
            choice = response.choices[0] if response.choices else None
            details = getattr(usage, "prompt_tokens_details", None)
            resp = LLMResponse(
                text=choice.message.content or "" if choice else "",
                prompt_tokens=usage.prompt_tokens if usage else 0,
                completion_tokens=usage.completion_tokens if usage else 0,
                total_tokens=usage.total_tokens if usage else 0,
                cached_prompt_tokens=getattr(details, "cached_tokens", 0) or 0,
                latency_seconds=time.perf_counter()-start, model=response.model or self.model,
                response_id=response.id, finish_reason=choice.finish_reason if choice else "missing_choice",
            )
            if reserved is not None:
                self.tracker.call_log.remove(reserved)
            self.tracker.record(resp)
            self._notify()
            if self.require_model_match and resp.model != self.model:
                raise ProposerFatalError('Returned model differs from frozen model snapshot')
            if choice is None or getattr(choice.message, "refusal", None):
                raise LLMOutputError("Model refused or returned no choice")
            if choice.finish_reason != "stop":
                raise LLMOutputError(f"Output incomplete: finish_reason={choice.finish_reason}")
            if not resp.text.strip():
                raise LLMOutputError("Empty model output")
            return resp
        raise AssertionError("Unreachable")


class MockLLMClient:
    """Deterministic test fixture; never presented as an API-backed experiment."""
    def __init__(self, responses=None):
        self._responses = list(responses or [])
        self._call_index = 0
        self.model = "mock-model"
        self.tracker = LLMUsageTracker()
        self.audit_callback = None
        self.messages = []

    def settings(self):
        return {"model": self.model, "mock": True}

    def add_response(self, text):
        self._responses.append(text)

    def chat(self, messages, temperature=None, response_schema=None):
        self.messages.append(messages)
        if self._call_index >= len(self._responses):
            raise RuntimeError("MockLLMClient: no more responses configured")
        text = self._responses[self._call_index]
        self._call_index += 1
        resp = LLMResponse(text=text, prompt_tokens=100, completion_tokens=50, total_tokens=150,
                           latency_seconds=0.1, model=self.model)
        self.tracker.record(resp)
        if self.audit_callback:
            self.audit_callback()
        return resp
