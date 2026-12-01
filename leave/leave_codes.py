"""Classify binary deficiency multisets by row-space extension and colored incidence isomorphism."""
import argparse, collections, itertools, json, math, time
from pathlib import Path
import igraph as ig
HERE=Path(__file__).resolve().parent
def subspace(gens):
    V=[0]
    for g in gens:V+=[v^g for v in V]
    return V
def echelon_add(P,v):
    while v:
        j=v.bit_length()-1
        if j not in P:P[j]=v;return True
        v^=P[j]
    return False
def graph_key(t):
    n=len(t);P=[x for x in range(n) if t[x]];base=len(P);edges=[];colors=[t[x] for x in P]+[32]*(n-1)
    for i,x in enumerate(P):
        for u in range(1,n):
            if (u&x).bit_count()%2:edges.append((i,base+u-1))
    g=ig.Graph(base+n-1,edges);perm=g.canonical_permutation(color=colors)
    # Graph structure and colors must receive the same permutation.
    # Carry the vertex colors along with a graph attribute to use the same convention.
    g.vs['shade']=colors
    reordered=g.permute_vertices(perm)
    return (tuple(reordered.vs['shade']),tuple(sorted(tuple(sorted(e)) for e in reordered.get_edgelist())))
def splits(t,d,delta):
    n=sum(t);N=len(t);bound=4*(n//6);weights=set(range(4,bound+1,4));active=[j for j,z in enumerate(t) if z]
    def valid(a):
        base=sum(a);old=[t[j]-2*a[j] for j in range(N)]
        return base in weights and all(base+sum(old[j] for j in active if (u&j).bit_count()%2) in weights for u in range(1,N))
    if math.prod(t[j]+1 for j in active)<2**(n-2*d):
        for v in itertools.product(*(range(t[j]+1) for j in active)):
            a=[0]*N
            for j,x in zip(active,v):a[j]=x
            if valid(a):yield tuple([s-x for s,x in zip(t,a)]+a)
        return
    coords=[j for j,m in enumerate(t) for _ in range(m)];g=[sum(1<<i for i,x in enumerate(coords) if x>>u&1) for u in range(d)]
    C=subspace(g);P={};dt={}
    for row in g:echelon_add(dt,row)
    for v in g:assert echelon_add(P,v)
    ext=[]
    for i in range(n):
        if i in dt:continue
        r=1<<i
        for q,row in sorted(dt.items()):
            if (row&r).bit_count()%2:r|=1<<q
        assert all((r&v).bit_count()%2==0 for v in g)
        if echelon_add(P,r):ext.append(r)
    assert len(ext)==n-2*d
    seen=set();masks=[sum(1<<i for i,x in enumerate(coords) if x==j) for j in range(N)]
    for r in subspace(ext)[1:]:
        if any((r^v).bit_count() not in weights for v in C):continue
        a=[(r&v).bit_count() for v in masks];o=tuple([s-x for s,x in zip(t,a)]+a)
        if o not in seen:seen.add(o);yield o
def main(delta,dim):
    n=7*delta;rows=[(n,)];st=time.monotonic();report={};alllevels={0:rows}
    for d in range(1,dim+1):
        hist={};ct=0;local=set()
        for t in rows:
            for v in splits(t,d-1,delta):
                if v in local:continue
                local.add(v);ct+=1;h=graph_key(v)
                if h not in hist:hist[h]=v
        rows=sorted(hist.values());fin=[t for t in rows if t[0]==0 and max(t)<=delta]
        print(d,'refinements',ct,'orbits',len(rows),'full length & multiplicity bound',len(fin),'seconds',round(time.monotonic()-st,2),flush=True)
        alllevels[d]=rows;(HERE/f'leave{delta}_levels.json').write_text(json.dumps(alllevels));report[d]=fin;(HERE/f'leave{delta}_codes.json').write_text(json.dumps(report))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('delta',type=int);p.add_argument('--dim',default=7,type=int);a=p.parse_args();main(a.delta,a.dim)
