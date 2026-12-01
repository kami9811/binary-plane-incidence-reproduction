"""Quotient augmentation with maximal parent invariants and the projected pencil condition."""
import argparse,concurrent.futures,json,subprocess,time
from pathlib import Path
from leave_codes import graph_key,HERE
def worker(arg):
    d,i,t,delta,mode=arg;tmp=HERE/f'leave{delta}_{mode}cases';p=tmp/f'{d}_{i}'
    p.with_suffix('.in').write_text(' '.join(map(str,t))+'\n')
    subprocess.run([HERE/('leave_children_all' if mode=='nocanon' else 'leave_children_projected' if mode=='maxproj' else 'leave_children'),p.with_suffix('.in'),p.with_suffix('.out'),str(d-1)],check=True)
    keys={}
    for v in p.with_suffix('.out').read_text().splitlines():
        r=tuple(map(int,v.split()));h=graph_key(r)
        if h not in keys:keys[h]=r
    # Canonical forms are recomputed by the parent only on the smaller local orbit lists.
    return list(keys.values())
def main(delta,dim,workers,mode):
    n=7*delta;rows=[(n,)];out=HERE/f'leave{delta}_{mode}cases';out.mkdir(exist_ok=True);report={};st=time.monotonic()
    previous=out/'levels.json'
    levels=json.loads(previous.read_text()) if previous.exists() else {}
    for d in range(1,dim+1):
        if str(d) in levels:
            rows=levels[str(d)];report[d]=[r for r in rows if r[0]==0 and max(r)<=delta];continue
        hist={};seen=set();source=[(d,i,t,delta,mode) for i,t in enumerate(rows)]
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
            for i,part in enumerate(pool.map(worker,source)):
                for r in part:
                    if r not in seen:
                        seen.add(r);h=graph_key(r)
                        if h not in hist:hist[h]=r
                if i and i%100==0:print('level',d,'parents',i,'of',len(rows),'orbits',len(hist),'seconds',round(time.monotonic()-st,1),flush=True)
        rows=sorted(hist.values());fin=[r for r in rows if r[0]==0 and max(r)<=delta];report[d]=fin
        (HERE/f'leave{delta}_{mode}.json').write_text(json.dumps(report))
        levels[d]=rows;previous.write_text(json.dumps(levels))
        print('completed',d,'orbits',len(rows),'final candidates',len(fin),'seconds',round(time.monotonic()-st,1),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('delta',type=int);p.add_argument('--dim',type=int,default=7);p.add_argument('--workers',type=int,default=2);p.add_argument('--mode',default='fast');v=p.parse_args();main(v.delta,v.dim,v.workers,v.mode)
