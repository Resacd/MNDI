"""Run selected analyses. No arguments prints instructions without downloading anything."""
import argparse
from pathlib import Path
import os, subprocess, sys, json
from datetime import datetime
CODE = Path(__file__).resolve().parent / 'Code'
WIN = os.name == 'nt'
DATA = Path(r"F:\WI BC") if WIN else CODE.parent/'local'/'data'
RESULTS = Path(r"E:\WI BC\Results") if WIN else CODE.parent/'local'/'results'

def script(n):
    files = list(CODE.glob(f'{n:02d}_*.py'))
    if len(files)!=1:
        raise SystemExit(f'Expected exactly one script for Step {n:02d} in {CODE}')
    return files[0]

def invoke(n,*args):
    print(f'\nRunning {script(n).name}',flush=True)
    env=dict(os.environ, PYTHONUTF8='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
             OMP_NUM_THREADS='1', MPLBACKEND='Agg')
    subprocess.run([sys.executable,'-u',str(script(n)),*map(str,args)],env=env,check=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('task',choices=['wdbc','wdbc-core','screen','fnac','breakhis','fnac-tables','breakhis-tables','additional'])
    p.add_argument('--data',type=Path,default=DATA,help='Parent of WDBC folder')
    p.add_argument('--results',type=Path,default=RESULTS,help='Results root')
    p.add_argument('--input-dir',type=Path,help='Use for fnac-tables or breakhis-tables')
    p.add_argument('--resume',action='store_true',help='Reuse verified random forest checkpoints in Step 06')
    if len(sys.argv)==1:
        p.print_help()
        return
    args=p.parse_args()
    data=args.data.resolve()
    res=args.results.resolve()
    if WIN and (data.drive.upper()!='F:' or res.drive.upper()!='E:'):
        p.error('This Windows workflow keeps data on F: and results on E:.')
    if args.task in ('fnac','breakhis'):
        if not WIN or data!=DATA or res!=RESULTS or args.input_dir:
            p.error('Full image processing uses the documented Windows F: and E: layout. See README for table-only use.')
        for n in ([10,11,12,13,14,15,16] if args.task=='fnac' else [9,17,18,19,20]):
            invoke(n)
        return
    if args.task in ('fnac-tables','breakhis-tables'):
        if not args.input_dir or not args.input_dir.is_dir():
            p.error('Specify the complete Step 15 or Step 19 report folder with --input-dir.')
        src=args.input_dir.resolve()
        if WIN and src.drive.upper()!='E:':
            p.error('On Windows the input report folder must be on E:.')
        if args.task=='fnac-tables':
            invoke(16,src,res/'16_FNAC_MNDI_evaluation')
        else:
            invoke(20,'--input-dir',src,'--output-dir',res/'20_BreaKHis_MNDI_evaluation'/datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
        return
    w=data/'WDBC'
    table=w/'processed'/'WDBC_10_mean.csv'
    if args.task=='screen':
        invoke(5,'--root',data,'--out',res/'05_Cohort_eligibility')
        return
    if args.task=='additional':
        invoke(21,'--table',table,'--results',res)
        return
    invoke(1,'--folder',w)
    invoke(2,'--data',w,'--results',res/'02_Preprocessing_QC')
    for n in ([3,7] if args.task=='wdbc-core' else [3,4,6,7,8,21]):
        special=['--recompute'] if n==4 else ['--resume'] if n==6 and args.resume else []
        invoke(n,'--table',table,'--results',res,*special)
if __name__=='__main__':
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(f'{Path(exc.cmd[2]).name} exited with status {exc.returncode}. Check the message above.')
