"""Validate the classification by a labeled-coordinate mass identity at every dimension."""
import argparse, collections, itertools, json, math, subprocess
from pathlib import Path
import igraph as ig
HERE=Path(__file__).resolve().parent
def aut(t):
    P=[x for x,v in enumerate(t) if v];d=len(t).bit_length()-1
    W=[w for w in range(1,len(t))];n=sum(t);K=len(P)
    edges=[(i,K+j) for i,x in enumerate(P) for j,w in enumerate(W) if (x&w).bit_count()%2]
    G=ig.Graph(K+len(W),edges);colors=[t[x] for x in P]+[n+1]*len(W)
    h=G.count_automorphisms(color=colors,sh='flm')
    return math.prod(math.factorial(v) for v in t)*int(h)
def main(delta):
    rows={int(d):rr for d,rr in json.loads((HERE/f'leave{delta}_levels.json').read_text()).items()};n=delta*7;dim=max(rows)
    inp=HERE/f'leave{delta}_mass.in';out=HERE/f'leave{delta}_mass.out'
    with inp.open('w') as f:
        print(n,dim,file=f)
        for d in range(dim):
            print(d,len(rows[d]),file=f)
            for t in rows[d]:print(*t,file=f)
    subprocess.run(['c++','-std=c++17','-O3','leave_supercodes.cpp','-o','leave_supercodes'],cwd=HERE,check=True)
    subprocess.run([HERE/'leave_supercodes',inp,out],cwd=HERE,check=True)
    counts={(d,i):v for line in out.read_text().splitlines() for d,i,v in [map(int,line.split())]};N=math.factorial(n);mass={}
    for d,rr in rows.items():
        for i,t in enumerate(rr):
            a=aut(t);assert N%a==0;mass[d,i]=N//a
    for d in range(dim):
        lifts=sum(mass[d,i]*counts[d,i] for i in range(len(rows[d])))
        distinct=sum(mass[d+1,i] for i in range(len(rows[d+1])))
        assert lifts==(2**(d+1)-1)*distinct,(d,lifts,distinct)
        print(d+1,'labelled codes',distinct,'orbits',len(rows[d+1]),flush=True)
    print('PASS all mass identities',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('delta',type=int);a=p.parse_args();main(a.delta)
