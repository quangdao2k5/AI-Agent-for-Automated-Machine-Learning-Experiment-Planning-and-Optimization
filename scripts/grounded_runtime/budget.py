"""Shared USD admission. Unknown requests consume their entire reservation."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from scripts.run_budget_calibration import read_rows
from src.proposer import ProposerBudgetExhausted, ProposerFatalError


def amount(value):
    if type(value) not in (int,float,str):raise ValueError('Invalid USD amount')
    d=Decimal(str(value))
    if not d.is_finite() or d<0:raise ValueError('Invalid USD amount')
    return d


def spend(rows, conservative=True):
    total=Decimal(0)
    for r in rows:
        if r['status']=='response':total+=amount(r['upper_cost_usd'] if conservative else r['cost_usd'])
        elif r['status']=='unknown':
            if conservative:total+=amount(r['reserved_usd'])
        else:raise ValueError('Unknown ledger status')
    return total


def prior_spend(root, config):
    total=Decimal(0)
    for item in config['prior_ledgers']:
        p=root/item['path']
        if hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:
            raise ProposerFatalError('Prior ledger changed; reconcile shared budget')
        total+=spend(read_rows(p))
    return total


def admission(root, config, rows, session):
    prior=prior_spend(root,config)
    if any(r['status']!='response' for r in rows):
        raise ProposerFatalError('Unreconciled new API attempt; no automatic retry')
    if len(rows)>=config['max_stage_api_attempts']:
        raise ProposerBudgetExhausted('stage_api_attempt_limit')
    spec=config['model']
    reserve=(amount(spec['context'])*amount(spec['input'])+
             amount(config['max_output_tokens'])*amount(spec['output']))/Decimal(1_000_000)
    upper=spend(rows)
    if upper+reserve>amount(config['stage_cap_usd']):
        raise ProposerBudgetExhausted('stage_usd_limit')
    if prior+upper+reserve>amount(config['shared_cap_usd']):
        raise ProposerBudgetExhausted('shared_usd_limit')
    return float(reserve)
