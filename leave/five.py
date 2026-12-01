"""Reproduce the deficiency-five enumeration from empty rank in a new directory."""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--directory',type=Path)
    parser.add_argument('--workers',type=int,default=3)
    parser.add_argument('--compiler',default='c++')
    parser.add_argument('--simple-check',action='store_true',help='Also repeat the slower rank-seven verification without the stronger projected filters.')
    args=parser.parse_args()
    dst=(args.directory or Path(tempfile.mkdtemp(prefix='five-missing-planes-'))).resolve()
    dst.mkdir(exist_ok=True,parents=True)
    for name in ['leave_children_gauge.cpp','leave_batch.cpp','leave_frontier.py','leave_compact.py','leave_no_plane.py','leave_maximal.py','sharp.py']:
        source=HERE/name
        if source!=(dst/name):shutil.copyfile(source,dst/name)
    def run(*argv,log=None):
        print(' '.join(map(str,argv)),flush=True)
        if log:
            with (dst/log).open('w') as fh:subprocess.run(list(map(str,argv)),cwd=dst,check=True,stdout=fh)
        else:subprocess.run(list(map(str,argv)),cwd=dst,check=True)
    for label,defs in [('max',['-DPROJECTED_MAXIMAL']),('sat8',['-DPROJECTED_MAXIMAL','-DSATURATING8'])]:
        for suffix,extra in [('',[]),('_final',['-DFINAL_SPACE'])]:
            run(args.compiler,'-O3','-std=c++17',*defs,*extra,'leave_batch.cpp','-o','leave_batch_'+label+suffix)
    tests=[]
    for tag,dim,flags in [('seven',7,[]),('eight',8,['--saturation'])]:
        run(sys.executable,'leave_frontier.py',5,tag,'--dim',dim,'--maximal','--final-only','--workers',args.workers,*flags)
        data=json.loads((dst/f'leave5_{tag}/candidates.json').read_text())
        if dim==7:
            tests.extend(t for arr in data.values() for t in arr)
        else:tests.extend(data['8'])
    grouped={}
    for row in tests:grouped.setdefault(len(row).bit_length()-1,[]).append(row)
    assert {d:len(arr) for d,arr in grouped.items()}=={3:1,4:14,5:463,6:6242,7:19929}
    (dst/'verified-input.json').write_text(json.dumps(grouped,separators=(',',':')))
    run(sys.executable,'leave_no_plane.py','verified-input.json','--workers',args.workers,log='dfs.log')
    text=(dst/'dfs.log').read_text()
    assert f'COMPLETE {len(tests)} Counter({{False: {len(tests)}}})' in text
    run(sys.executable,'leave_maximal.py',5,'verified-input.json','cp.jsonl','--workers',args.workers,log='cp.log')
    cp=[json.loads(line) for line in (dst/'cp.jsonl').read_text().splitlines()]
    keys={(r['dim'],r['index']) for r in cp}
    assert len(cp)==len(tests)==len(keys) and all(r['status']=='INFEASIBLE' for r in cp)
    if args.simple_check:
        run(args.compiler,'-O3','-std=c++17','leave_batch.cpp','-o','leave_batch_simple')
        run(sys.executable,'leave_frontier.py',5,'simple_all','--dim',7,'--workers',args.workers)
        data=json.loads((dst/'leave5_simple_all/candidates.json').read_text())
        assert [len(data[str(i)]) for i in range(3,8)]==[1,14,477,9998,36000]
        run(sys.executable,'leave_no_plane.py','leave5_simple_all/candidates.json','--workers',args.workers,log='simple-dfs.log')
        assert 'COMPLETE 46490 Counter({False: 46490})' in (dst/'simple-dfs.log').read_text()
    run(sys.executable,'sharp.py')
    print('PASS every binary packing of deficiency five extends. Checked',len(tests),'multisets.',flush=True)
if __name__=='__main__':main()
