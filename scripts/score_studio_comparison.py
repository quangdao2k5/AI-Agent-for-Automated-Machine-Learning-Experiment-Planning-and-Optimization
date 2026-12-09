"""Score the sealed matrix, using the exact per-case evaluator in the frozen protocol."""
import fcntl
from statistics import mean

from scripts.attainable_target_gate import verify_hashes
from scripts.grounded_suite import read, require, sha
from scripts.studio_comparison_protocol import ARMS, OUT, frozen
from scripts.studio_five_methods import test_case
from src.storage import write_json_atomic


def score():
    with (OUT/'.work.lock').open('a') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        protocol = frozen()
        path = OUT/'selection_lock.json'
        lock = read(path)
        require(lock['protocol_sha']==sha(OUT/'protocol.json'), 'Protocol changed after selection')
        required = {f"cases/{c['id']}/{arm}/selection.json" for c in protocol['cases'] for arm in ARMS}
        require(len(required)==45 and required.issubset(lock['files']), 'Incomplete locked matrix')
        verify_hashes(OUT, lock['files'])
        rows = [test_case(case) for case in protocol['cases']]
        result = dict(lock_sha=sha(path), cases=rows,
                      mean_test={arm:mean(r['methods'][arm]['test'] for r in rows) for arm in ARMS})
        destination = OUT/'results.json'
        if destination.exists():
            require(read(destination)==result, 'Published scores differ from refit')
        else:
            write_json_atomic(destination,result)
        return result


if __name__=='__main__':
    print(score()['mean_test'])
