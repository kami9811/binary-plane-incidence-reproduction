"""Batch row augmentation with compressed canonical keys and restartable level files."""
import argparse,collections,concurrent.futures,itertools,json,subprocess,time
from pathlib import Path
from leave_compact import key
HERE=Path(__file__).resolve().parent

def children(job):
    d,binary,group=job
    text=''.join(' '.join(map(str,(i,*t)))+'\n' for i,t in group)
    process=subprocess.run([binary,str(d-1)],input=text,capture_output=True,text=True,check=True)
    out={};seen=set()
    for s in process.stdout.splitlines():
        row=tuple(map(int,s.split()[1:]))
        if row in seen:continue
        seen.add(row);h=key(row)
        if h not in out:out[h]=row
    return out

def main():
    ap=argparse.ArgumentParser();ap.add_argument('delta',type=int);ap.add_argument('label');ap.add_argument('--dim',type=int,default=7);ap.add_argument('--workers',type=int,default=3);ap.add_argument('--seeds',type=Path);ap.add_argument('--maximal',action='store_true');ap.add_argument('--final-only',action='store_true');ap.add_argument('--rank-dir',type=Path);ap.add_argument('--saturation',action='store_true');ap.add_argument('--binary');a=ap.parse_args()
    st=time.monotonic();folder=HERE/f'leave{a.delta}_{a.label}';folder.mkdir(exist_ok=True)
    if a.seeds:
        seed=json.loads(a.seeds.read_text())
    else:seed={}
    binary=HERE/(a.binary or ('leave_batch_sat8' if a.saturation else 'leave_batch_max' if a.maximal else 'leave_batch_simple'))
    rows=[(7*a.delta,)];report={}
    for d in range(1,a.dim+1):
        file=folder/f'rank{d}.json'
        if file.is_file():rows=json.loads(file.read_text())
        elif a.rank_dir and (a.rank_dir/file.name).is_file():rows=json.loads((a.rank_dir/file.name).read_text())
        elif str(d) in seed:
            rows=seed[str(d)];file.write_text(json.dumps(rows,separators=(',',':')))
        else:
            kept=[(j,t) for j,t in enumerate(rows) if t[0] and (len(t)==1 or 2*t[0]>=max(t[1:]))]
            group=8 if len(kept)>2000 else 2
            isfinal=a.final_only and d==a.dim
            if isfinal:kept=[(i,t) for i,t in kept if t[0]<=a.delta]
            selected_binary=HERE/(binary.name+"_final") if isfinal else binary
            todo=[(d,selected_binary,kept[i:i+group]) for i in range(0,len(kept),group)];seen={};last=0
            with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers) as pool:
                for n,part in enumerate(pool.map(children,todo)):
                    seen.update(part)
                    if time.monotonic()-last>=40:
                        print('rank',d,'batches',n,'/',len(todo),'types',len(seen),'s',round(time.monotonic()-st),flush=True);last=time.monotonic()
            rows=sorted(seen.values());tmp=file.with_suffix('.tmp');tmp.write_text(json.dumps(rows,separators=(',',':')));tmp.replace(file)
        report[d]=[t for t in rows if t[0]==0 and max(t)<=a.delta]
        print('finished',d,len(rows),'eligible',len(report[d]),'s',round(time.monotonic()-st),flush=True)
        dst=folder/'candidates.json';tmp=dst.with_suffix('.tmp');tmp.write_text(json.dumps(report,separators=(',',':')));tmp.replace(dst)
if __name__=='__main__':main()
