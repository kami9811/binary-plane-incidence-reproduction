"""Depth-first local-domain check for a maximal nonempty deficiency, using integer bit masks."""
import argparse,collections,concurrent.futures,itertools,json,time
from pathlib import Path
def trial(t):
    S={x for x in range(1,len(t)) if t[x]};L=sorted({tuple(sorted([x,y,x^y])) for x,y in itertools.combinations(S,2) if x^y in S})
    def mask(items):
        res=0
        for i in items:res|=1<<i
        return res
    allmask=(1<<len(L))-1;at={x:tuple(i for i,l in enumerate(L) if x in l) for x in S};dom={};use={}
    for p,vs in at.items():
        diff={i:min(x for x in L[i] if x!=p) for i in vs};need=3*t[p];vals=[]
        for q in itertools.combinations(vs,need):
            w=0
            for i in q:w^=diff[i]
            if w==0:vals.append(mask(q))
        if not vals:return False,0
        dom[p]=vals;use[p]=mask(vs)
    planes={mask(i for i,l in enumerate(L) if set(l)<=F) for a,b,c in itertools.combinations(S,3) if a^b!=c and (F:={a,b,c,a^b,a^c,b^c,a^b^c})<=S};assert all(w.bit_count()==7 for w in planes)
    nodes=0
    def search(Y,N,todo):
        nonlocal nodes
        nodes+=1
        while todo:
            choices={};before=(Y,N)
            for p in todo:
                must,forbid=Y&use[p],N&use[p]
                allowed=[v for v in dom[p] if v&must==must and not v&forbid]
                if not allowed:return False
                if len(allowed)==1:Y|=allowed[0];N|=use[p]^allowed[0]
                else:choices[p]=allowed
            if any(z&Y==z for z in planes):return False
            todo=list(choices)
            if (Y,N)==before:break
        if not todo:
            assert Y|N==allmask;return True
        p=min(todo,key=lambda y:len(choices[y]));others=[q for q in todo if p!=q]
        return any(search(Y|v,N|(use[p]^v),others) for v in choices[p])
    val=search(0,0,list(S));return val,nodes
def main():
    p=argparse.ArgumentParser();p.add_argument('file',type=Path);p.add_argument('--workers',type=int,default=2);a=p.parse_args()
    codes=json.loads(a.file.read_text());rows=[t for group in codes.values() for t in group];start=time.monotonic()
    with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers) as pool:
        counts=collections.Counter();maxnodes=0;total=0
        for i,(v,nodes) in enumerate(pool.map(trial,rows)):
            counts[v]+=1;maxnodes=max(maxnodes,nodes);total+=nodes
            if i%100==0 or v:print(i,counts,maxnodes,'seconds',round(time.monotonic()-start,1),flush=True)
    print('COMPLETE',len(rows),counts,'nodes',total,'largest',maxnodes,flush=True)
if __name__=='__main__':main()
