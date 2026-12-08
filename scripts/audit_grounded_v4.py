"""Reuse offline cost/memory reconstruction with the frozen v4 schema and validator."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.grounded_runtime_v4 import decision,runtime
import scripts.audit_grounded_v3 as audit


def main():
    audit.OUT=ROOT/'artifacts/week7/grounded_stage3_v4'
    audit.decision=decision
    audit.runtime=runtime
    audit.main()
    path=audit.OUT/'RESULTS.md'
    path.write_text(path.read_text().replace('giai đoạn 2','giai đoạn 3'))


if __name__=='__main__':main()
