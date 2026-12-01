"""Exact compressed isomorphism keys via an intrinsic spanning family of words."""
import igraph as ig

def key(t):
    n=len(t);d=n.bit_length()-1
    pts=[j for j in range(n) if t[j]]
    if not d:return bytes(t)
    words=[]
    for i in range(1,n):
        mask=0;w=0
        for k,p in enumerate(pts):
            if (p&i).bit_count()&1:w+=t[p];mask|=1<<k
        words.append((w,i,mask))
    words.sort()
    basis={};cut=None;selected=[]
    for w,i,mask in words:
        if cut is not None and w>cut:break
        selected.append((w,mask))
        while i:
            j=i.bit_length()-1
            if j not in basis:
                basis[j]=i
                if len(basis)==d:cut=w
                break
            i^=basis[j]
    assert len(basis)==d
    edges=[];shades=[t[p] for p in pts];k=len(pts)
    for j,(w,mask) in enumerate(selected,k):
        shades.append(64+w)
        while mask:
            b=mask&-mask;edges.append((b.bit_length()-1,j));mask^=b
    g=ig.Graph(len(shades),edges);g.vs['c']=shades
    perm=g.canonical_permutation(color=shades);g=g.permute_vertices(perm)
    cs=g.vs['c'];cc=[i for i,x in enumerate(cs) if x<64];ids={x:i for i,x in enumerate(cc)}
    width=(k+7)//8;bits=bytearray(cs)
    for j,x in enumerate(cs):
        if x>=64:bits.extend(sum(1<<ids[a] for a in g.neighbors(j)).to_bytes(width,'little'))
    return (len(cs),bytes(bits))
