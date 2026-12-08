"""Reuse independent request/action/ML auditor with final-stage paths only."""
from scripts.budget_repair_v4 import final_validation as final, audit_completed as audit
from scripts.grounded_suite import sha,require


def main():
    contract=final.contract()
    require(sha(final.BASE/'frozen_caps.json')==sha(final.BASE/'revised_caps.json'),'Audit cap alias differs')
    original_bundle=audit.study.bundle
    def bundle(did,seed):
        previous=final.source.SOURCES
        try:
            final.source.SOURCES=final.SOURCES
            return original_bundle(did,seed)
        finally:final.source.SOURCES=previous
    audit.cp.BASE=final.BASE
    audit.cp.contract=lambda:(contract,{'calibration_resumptions':[]})
    audit.cp.effective_folder=lambda case,a:final.BASE/'sessions'/case['id']
    audit.study.BASE=final.BASE
    audit.study.bundle=bundle
    audit.main('all')


if __name__=='__main__':main()
