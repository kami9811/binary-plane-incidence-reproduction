"""Search the locally necessary hole sets of maximal binary plane packings at fixed deficiency."""
import argparse,collections,concurrent.futures,itertools,json,time
from pathlib import Path
from ortools.sat.python import cp_model
HERE=Path(__file__).resolve().parent

def solve(args):
    d,k,t,delta,codim,timeout=args;S={i for i in range(1,len(t)) if t[i]};L=sorted({tuple(sorted((a,b,a^b))) for a,b in itertools.combinations(S,2) if a^b in S})
    model=cp_model.CpModel();v=[model.new_bool_var(str(i)) for i in range(len(L))];true=model.new_constant(1)
    for x in S:
        local=[i for i,l in enumerate(L) if x in l]
        model.add(sum(v[i] for i in local)==3*t[x])
        # Inspect a basis of the annihilator instead of adding all redundant XORs.
        piv={};basis=[]
        for u in range(1,len(t)):
            if (u&x).bit_count()%2:continue
            w=u
            while w and w.bit_length()-1 in piv:w^=piv[w.bit_length()-1]
            if w:piv[w.bit_length()-1]=w;basis.append(u)
        for u in basis:
            terms=[v[i] for i in local if any((u&a).bit_count()%2 for a in L[i])]
            if terms:model.add_bool_xor([*terms,true])
    planes={tuple(sorted({a,b,c,a^b,a^c,b^c,a^b^c})) for a,b,c in itertools.combinations(S,3) if a^b!=c and {a^b,a^c,b^c,a^b^c}<=S}
    for q in planes:
        idx=[i for i,l in enumerate(L) if set(l)<=set(q)];assert len(idx)==7
        model.add(sum(v[i] for i in idx)<=6)
    if codim:
        assert d<=7
        seen=set()
        for u,w in itertools.combinations(range(1,128),2):
            if w>u^w:continue
            f=frozenset(p for p in S if not ((u&p).bit_count()%2 or (w&p).bit_count()%2))
            if f in seen:continue
            seen.add(f);multiplicity=sum(t[p] for p in f);indices=[i for i,l in enumerate(L) if set(l)<=f]
            possible=[q for q in range(len(indices)+1) if (40-delta+multiplicity-2*q)%8==0 and 0<=40-delta+multiplicity-2*q<=72]
            if not possible:model.add_bool_or([]);break
            if len(possible)==1:model.add(sum(v[i] for i in indices)==possible[0])
            else:model.add_linear_expression_in_domain(sum(v[i] for i in indices),cp_model.Domain.from_values(possible))
    sol=cp_model.CpSolver();sol.parameters.num_search_workers=1;sol.parameters.max_time_in_seconds=timeout
    status=sol.solve(model);s=sol.status_name(status)
    return dict(dim=d,index=k,status=s,source_planes=len(planes),conflicts=sol.num_conflicts,leave=[l for i,l in enumerate(L) if sol.value(v[i])] if s in ('OPTIMAL','FEASIBLE') else [])
def main(a):
    data=json.loads(a.source.read_text());tasks=[(int(d),k,t,a.delta,a.codim,a.seconds) for d,rows in data.items() for k,t in enumerate(rows)]
    counts=collections.Counter();start=time.monotonic()
    with a.out.open('w') as f,concurrent.futures.ProcessPoolExecutor(max_workers=a.workers) as pool:
        for i,r in enumerate(pool.map(solve,tasks)):
            print(json.dumps(r),file=f,flush=True);counts[r['status']]+=1
            if i%50==0 or r['leave']:print(i,r['dim'],r['index'],counts,'seconds',round(time.monotonic()-start,2),flush=True)
    print('complete',len(tasks),counts,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('delta',type=int);p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('--codim',action='store_true');p.add_argument('--seconds',type=float,default=60);p.add_argument('--workers',type=int,default=2);main(p.parse_args())
