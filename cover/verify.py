"""Verify a complete binary line cover directly from the seven nonzero vectors per block."""
import argparse
import collections
import itertools
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent

def verify(blocks):
    sets=[frozenset(v) for v in blocks]
    assert len(sets)==len(set(sets))
    for block,points in zip(blocks,sets):
        assert len(block)==len(points)==7 and all(type(x)==int and 1<=x<128 for x in points)
        assert all(x^y in points for x,y in itertools.combinations(points,2))
    histogram=collections.Counter()
    for x,y in itertools.combinations(range(1,128),2):
        if y>=x^y:continue
        count=sum(x in points and y in points for points in sets)
        assert count>=1
        histogram[count]+=1
    assert sum(histogram.values())==2667
    assert sum(k*n for k,n in histogram.items())==7*len(sets)
    print('PASS',len(sets),'distinct planes cover all 2667 lines',dict(sorted(histogram.items())))
    return histogram

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('file',type=Path,nargs='?',default=HERE/'blocks.json')
    args=parser.parse_args()
    verify(json.loads(args.file.read_text()))
