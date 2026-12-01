"""A deficiency-six maximal binary packing from the published 13-dimensional design."""
from collections import Counter
from itertools import combinations, permutations
# Orbit representatives from Braun et al., arXiv:1304.1462v2, equation (4),
# doi:10.1017/fmp.2016.5. Store two generator exponents in addition to exponent 0.
SEEDS = [
 (1,1249),(7,1857),(9,1144),(11,209),(12,2181),(13,4821),(17,291),(20,1075),
 (21,2900),(27,1190),(30,141),(31,814),(37,258),(115,949),(119,490)
]
def lines(S):
    return {tuple(sorted((a,b,a^b))) for a,b in combinations(S,2)}
def main():
    prime=8191
    modulus=(1<<13)|(1<<12)|(1<<10)|(1<<9)|1
    power=[];x=1
    for _ in range(prime):
        power.append(x);x<<=1
        if x>>13:x^=modulus
    assert x==1 and len(set(power))==prime
    log={x:i for i,x in enumerate(power)}
    difference={}
    for a,b in SEEDS:
        A=power[a];B=power[b]
        points={1,A,B,1^A,1^B,A^B,1^A^B};assert 0 not in points and len(points)==7
        exps=[log[x] for x in points]
        for _ in range(13):
            for i,j in permutations(exps,2):
                h=(j-i)%prime
                if h in difference:raise ValueError(('orbit representatives overlap',a,b,h))
                difference[h]=(tuple(exps),i)
            exps=[2*j%prime for j in exps]
    assert len(difference)==prime-1
    external=set(range(1,8));removed=set()
    for a,b,_ in sorted(lines(external)):
        exps,i=difference[(log[b]-log[a])%prime];offset=log[a]-i
        plane=tuple(sorted(power[(e+offset)%prime] for e in exps))
        assert a in plane and b in plane;removed.add(plane)
    assert len(removed)==7 and tuple(sorted(external)) not in removed
    hole=set().union(*(lines(P) for P in removed))-lines(external)
    assert len(hole)==42
    support=set().union(*map(set,hole))
    for a,b,c in combinations(support,3):
        if a^b==c:continue
        P={a,b,c,a^b,a^c,b^c,a^b^c}
        assert not lines(P)<=hole
    degrees=Counter(p for line in hole for p in line)
    assert Counter(degrees.values())=={3:28,6:7}
    print('PASS: every nonzero exponent difference is covered once,',len(removed),'planes removed, one inserted,',len(hole),'uncovered lines and no further plane.')
if __name__=='__main__':main()
