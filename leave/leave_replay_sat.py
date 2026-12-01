"""Independent CP-SAT check of all degree, puncture-parity, and maximality constraints."""
import argparse,collections,itertools,json
from pathlib import Path
from ortools.sat.python import cp_model
HERE=Path(__file__).resolve().parent
def check(t,delta):
    S={i for i in range(1,len(t)) if t[i]};lines=sorted({tuple(sorted((a,b,a^b))) for a,b in itertools.combinations(S,2) if (a^b) in S})
    K=cp_model.CpModel();b=[K.new_bool_var(str(i)) for i in range(len(lines))];true=K.new_constant(1)
    for p in S:
        at=[i for i,l in enumerate(lines) if p in l]
        K.add(sum(b[i] for i in at)==3*t[p])
        for u in range(len(t)):
            # Hyperplanes of the quotient use characters annihilating p.
            if (p&u).bit_count()%2:continue
            coupled=[b[i] for i in at if any((u&x).bit_count()%2 for x in lines[i])]
            if coupled:K.add_bool_xor([true,*coupled])
    complete={tuple(sorted({a,b,c,a^b,a^c,b^c,a^b^c})) for a,b,c in itertools.combinations(S,3) if a^b!=c}
    for q in complete:
        if all(x in S for x in q):
            ix=[i for i,l in enumerate(lines) if set(l)<=set(q)];assert len(ix)==7
            K.add(sum(b[i] for i in ix)<=6)
    sol=cp_model.CpSolver();sol.parameters.num_search_workers=1;status=sol.solve(K)
    return sol.status_name(status)
def main(delta):
    cnt=collections.Counter()
    for r,rows in json.loads((HERE/f'leave{delta}_codes.json').read_text()).items():
        for t in rows:
            res=check(t,delta);assert res=='INFEASIBLE',(r,t,res);cnt[int(r)]+=1
    print('PASS: no maximal deficient leave, independently tested',sum(cnt.values()),'codes by rank',sorted(cnt.items()),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('delta',type=int);a=p.parse_args();main(a.delta)
