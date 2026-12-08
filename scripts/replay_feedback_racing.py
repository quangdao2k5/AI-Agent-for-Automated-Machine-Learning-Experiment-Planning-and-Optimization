"""Compare promotion rules using archived fold measurements."""
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean

from scripts.grounded_suite import read,sha
from src.storage import write_json_atomic

BASE=Path(__file__).resolve().parents[1]/'artifacts/feedback_allocation'


def score(candidate,repeat):
    return mean(candidate['scores'][3*repeat:3*repeat+3])


def compare(bank,order,audit_repeat,finalists):
    early,confirm=[i for i in range(3) if i!=audit_repeat]
    initial,*others=bank
    Random(order).shuffle(others)
    offered=others[:23]
    ranked=sorted((x for x in offered if x['scores']),key=lambda x:-score(x,early))
    results=[]
    for selection in (ranked[:finalists-1],offered[:finalists-1]):
        promoted=[initial,*[x for x in selection if x['scores']]]
        best=max(promoted,key=lambda x:mean((score(x,early),score(x,confirm))))
        results.append({'winner':best['id'],'audit_score':score(best,audit_repeat)})
    return results[0]['audit_score']-results[1]['audit_score']


def main():
    source=BASE/'replay.json'
    replay=read(source)
    options=[]
    for finalists in (4,8,12):
        scores=defaultdict(list)
        for row in replay['rows']:
            for order in replay['orders']:
                for repeat in range(3):
                    scores[row['data_id']].append(compare(row['bank'],order,repeat,finalists))
        summary={str(i):mean(s) for i,s in scores.items()}
        options.append({'finalists':finalists,'mean_delta':mean(summary.values()),'by_dataset':summary,
                        'pairs':sum(map(len,scores.values()))})
    write_json_atomic(BASE/'racing_replay.json',{'source_sha256':sha(source),'api_calls':0,'options':options,
             'scope':'retrospective 3-fold proxy reserved per replay using measured banks; no original held-out test access'})
    print(options)


if __name__=='__main__':
    main()
