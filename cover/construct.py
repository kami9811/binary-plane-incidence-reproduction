"""Construct the 393-plane cover in F2^7 using binary coordinates over GF(16)."""
import itertools,json
from pathlib import Path
from verify import verify

HERE=Path(__file__).resolve().parent

def mul(a,b):
    value=0
    while b:
        if b&1:value^=a
        b>>=1
        a<<=1
        if a&16:a^=0b10011
    return value

def value(code,x):
    return mul(code>>4,x)^mul(code&15,mul(x,x))

def graph(code):
    return tuple((p<<4)|value(code,p) for p in range(1,8))

def flat(p,direction,shift):
    return tuple(sorted([*direction,*[(p<<4)|(shift^u) for u in (0,*direction)]]))

def create():
    spreads=json.loads((HERE/'switches.json').read_text())['pres']
    blocks={graph(code) for code in range(256)}
    for p,spread in enumerate(spreads,1):
        assert sorted(v for l in spread for v in l)==list(range(1,16))
        for line in spread:
            assert line[0]^line[1]==line[2]
            blocks.update(flat(p,line,c) for c in range(16))
    assert len({tuple(l) for spread in spreads for l in spread})==35
    assert len(blocks)==396
    quotient_lines=sorted({tuple(sorted((a,b,a^b))) for a,b in itertools.combinations(range(1,8),2)})
    for scale,offset in [(1,0x00),(1,0x8a),(7,0x08)]:
        def coefficient(u):
            return (mul(scale,mul(u,u))<<4)|mul(scale,u)
        codes={offset^coefficient(u) for u in range(8)}
        remove={graph(f) for f in codes}
        for p in range(1,8):
            four=sorted({value(f,p) for f in codes})
            assert len(four)==4
            direction=sorted(x^four[0] for x in four[1:])
            remove.add(flat(p,direction,four[0]))
        insert=set()
        for line in quotient_lines:
            for f in codes:
                group={f^coefficient(x) for x in (0,*line)}
                six={(p<<4)|value(g,p) for p in line for g in group}
                assert len(six)==6
                a,b=next((a,b) for a,b in itertools.combinations(six,2) if a>>4==b>>4)
                insert.add(tuple(sorted(six|{a^b})))
        assert len(remove)==15 and len(insert)==14 and remove<=blocks and not blocks&insert
        blocks.difference_update(remove)
        blocks.update(insert)
    return sorted(blocks)

if __name__=='__main__':
    blocks=create()
    assert len(blocks)==393
    assert blocks==sorted(map(tuple,json.loads((HERE/'construction393.json').read_text())))
    verify(blocks)
