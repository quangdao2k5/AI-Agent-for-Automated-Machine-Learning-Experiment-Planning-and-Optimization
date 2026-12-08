"""Additional numeric confirmation candidate; public pipeline checked before fit."""
from pathlib import Path
from scripts.budget_repair_v4 import references as base
from scripts.budget_repair_v4 import reference_extension as extension
from scripts.grounded_suite import read, sha
from src.storage import write_json_atomic

OUT=base.BASE/'parkinsons_reference'

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','measure'])
    a=p.parse_args()
    extension.PLAN={1488:{'role':'confirmation','runs':[1836571]}}
    base.BASE=OUT;base.PLAN=extension.PLAN;base.compile_reference=extension.compile_reference
    if a.stage=='prepare':
        base.prepare()
        path=OUT/'additional_reference_contract.json';c=read(path)
        for f in (Path(__file__),Path(extension.__file__)):
            c['files'][str(f.relative_to(base.ROOT))]=sha(f)
        c['reason']='Additional numeric coverage candidate before any agent outcomes; Haberman rejected because the public data contains a nominal feature requiring separately verified encoding'
        write_json_atomic(path,c)
    else:base.measure(1488)
