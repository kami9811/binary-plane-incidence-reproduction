"""Rebuild the independent deficiency-four tests and compare canonical augmentations."""
import argparse,collections,json,shutil,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--directory',type=Path);ap.add_argument('--workers',type=int,default=2);ap.add_argument('--compiler',default='c++');a=ap.parse_args()
    root=(a.directory or Path(tempfile.mkdtemp(prefix='four-missing-planes-'))).resolve();root.mkdir(parents=True,exist_ok=True)
    for p in [*HERE.glob('*.py'),*HERE.glob('*.cpp')]:
        if p.resolve()!=(root/p.name).resolve():shutil.copyfile(p,root/p.name)
    def run(*args):
        print(' '.join(map(str,args)),flush=True);subprocess.run(list(map(str,args)),cwd=root,check=True)
    run(a.compiler,'-O3','-std=c++17','leave_children.cpp','-o','leave_children')
    run(sys.executable,'leave_fast.py',4,'--dim',14,'--workers',a.workers,'--mode','allranks')
    rows=json.loads((root/'leave4_allranks.json').read_text());assert sum(map(len,rows.values()))==692
    run(sys.executable,'leave_maximal.py',4,'leave4_allranks.json','out.jsonl','--workers',a.workers)
    result=[json.loads(r) for r in (root/'out.jsonl').read_text().splitlines()]
    assert len(result)==692 and all(r['status']=='INFEASIBLE' for r in result)
    proc=subprocess.run([sys.executable,'leave_no_plane.py','leave4_allranks.json','--workers',str(a.workers)],cwd=root,capture_output=True,text=True,check=True)
    print(proc.stdout,flush=True);assert 'COMPLETE 692 Counter({False: 692})' in proc.stdout
    print('PASS every admissible binary packing of deficiency four extends.',flush=True)
if __name__=='__main__':main()
