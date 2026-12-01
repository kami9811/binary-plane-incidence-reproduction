"""Classify distinct hole lines with the quotient-pencil parity condition."""
import argparse,collections,itertools,json,time
from functools import reduce
from operator import xor
from pathlib import Path
HERE=Path(__file__).resolve().parent
def enumerate_lines(t,delta):
    P=[x for x in range(1,len(t)) if t[x]];S=set(P);L=[(x,y,x^y) for x,y in itertools.combinations(P,2) if y<x^y and x^y in S]
    li={w:i for i,w in enumerate(L)};at={x:tuple(i for i,l in enumerate(L) if x in l) for x in P}
    allmask=(1<<len(L))-1
    def mask(items):return sum(1<<i for i in items)
    domain={};facets={};possible={}
    for p,ids in at.items():
        ds={i:min(q for q in L[i] if q!=p) for i in ids}
        domain[p]=[mask(c) for c in itertools.combinations(ids,3*t[p]) if reduce(xor,(ds[i] for i in c),0)==0]
        facets[p]=mask(ids)
        if not domain[p]:return dict(local=0,checked=0,extend=0,leaves=[])
    patterns=set()
    for a,b,c in itertools.combinations(P,3):
        if a^b==c:continue
        s={a,b,c,a^b,a^c,b^c,a^b^c}
        if s<=S:patterns.add(mask(i for i,l in enumerate(L) if set(l)<=s))
    ct=collections.Counter();left=[];samples=collections.Counter()
    def walk(y,n,todo):
        while todo:
            d={};changed=False
            for p in todo:
                fy=y&facets[p];fn=n&facets[p]
                opts=[v for v in domain[p] if v&fy==fy and not v&fn]
                if not opts:return
                if len(opts)==1:
                    y|=opts[0];n|=facets[p]^opts[0];changed=True
                else:d[p]=opts
            todo=list(d)
            if not changed:break
        if todo:
            p=min(todo,key=lambda v:len(d[v]));rem=[v for v in todo if v!=p]
            for v in d[p]:walk(y|v,n|(facets[p]^v),rem)
            return
        assert (y|n)==allmask and not (y&n) and y.bit_count()==7*delta
        ct['local']+=1
        parts=[m for m in patterns if (m&y)==m]
        if delta==3:
            assert len(parts)==3 and len(set(parts))==3
            assert (parts[0]|parts[1]|parts[2])==y
            assert all(not(a&b) for a,b in itertools.combinations(parts,2))
            ct['unique']+=1
        ct['checked']+=1
        e=sum((m&y)==m for m in patterns);samples[e]+=1
        if e:ct['extend']+=1
        else:left.append([list(L[i]) for i in range(len(L)) if y>>i&1])
    walk(0,0,P)
    return dict(local=ct['local'],checked=ct['checked'],extend=ct['extend'],leaves=left,histogram=samples,unique=ct['unique'])
def main(delta):
    p=HERE/f'leave{delta}_codes.json';states=json.loads(p.read_text());out={};st=time.monotonic()
    for dim,rows in states.items():
        outcomes=[]
        for i,t in enumerate(rows):
            r=enumerate_lines(t,delta);outcomes.append(r)
            if r['local']:print('span',dim,'multiset',i,'local',r['local'],'checked',r['checked'],'extendible',r['extend'],'left',len(r['leaves']),flush=True)
        out[dim]=outcomes
    (HERE/f'leave{delta}_lines.json').write_text(json.dumps(out))
    print('counts',[sum(r[k] for v in out.values() for r in v) for k in ('local','checked','extend')],'seconds',round(time.monotonic()-st,2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('delta',type=int);a=p.parse_args();main(a.delta)
