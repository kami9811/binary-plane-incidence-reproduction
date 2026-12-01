"""Rebuild the deficiency-three classification and its two independent checks."""
import argparse,json,shutil,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path);a=p.parse_args()
    out=(a.directory or Path(tempfile.mkdtemp(prefix='binary-leave-'))).resolve();out.mkdir(parents=True,exist_ok=True)
    for src in [*HERE.glob('*.py'),*HERE.glob('*.cpp')]:
        if src.resolve()!=(out/src.name).resolve():shutil.copyfile(src,out/src.name)
    for argv in [['leave_codes.py','3','--dim','10'],['leave_mass.py','3'],['leave_lines.py','3'],['leave_replay_sat.py','3']]:
        subprocess.run([sys.executable,*argv],cwd=out,check=True)
    rows=json.loads((out/'leave3_lines.json').read_text())
    assert sum(v.get('unique',0) for group in rows.values() for v in group)==15
    assert all(v['extend']==v['local'] for group in rows.values() for v in group)
    print('PASS unique completion of every admissible binary line packing of deficiency three',flush=True)
if __name__=='__main__':main()
