"""Check distribution integrity and compare regenerated outputs to reference values."""
from pathlib import Path
from hashlib import sha256
import argparse, csv, json, statistics, math, os
ROOT=Path(__file__).resolve().parent
DEFAULT=Path(r'E:\WI BC\Results') if os.name=='nt' else ROOT/'local'/'results'

def require(condition,why):
    if not condition:
        raise SystemExit('CHECK FAILED | '+why)

def files():
    lines=(ROOT/'SHA256SUMS').read_text(encoding='utf-8').splitlines()
    for line in lines:
        checksum,name=line.split('  ',1)
        p=ROOT/name
        require(p.is_file() and sha256(p.read_bytes()).hexdigest()==checksum,
                'Missing or changed file '+name)
    print('Verified',len(lines),'packaged files.')

def rows(path):
    require(path.is_file(),'Missing file '+str(path))
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def check(name,actual,expected,tol=.0005):
    v=float(actual)
    require(math.isfinite(v) and abs(v-expected)<=tol,
            f'{name} is {v}, expected {expected} within {tol}. Check versions, seeds and input receipts.')
    print(f'  {name}: {v:.6f}')

def wdbc(root,full):
    p=root/'03_MNDI_reproduction'
    n=root/'07_MNDI_nested_threshold'
    scores=rows(p/'held_out_MNDI.csv')
    tests=rows(n/'outer_decisions.csv')
    cuts=rows(n/'outer_thresholds.csv')
    require(len(scores)==len(tests)==5690 and len(cuts)==50,'WDBC record counts')
    def idx(r):
        return (r['id'],int(r['repeat']))
    index={idx(r):r for r in scores}
    thresholds={(int(r['repeat']),int(r['outer_fold'])):float(r['cutoff']) for r in cuts}
    pats={r['id'] for r in scores}
    require(len(pats)==569 and set(index)=={(i,j) for i in pats for j in range(1,11)}
            and {idx(t) for t in tests}==set(index),'Repeated patient coverage')
    require(set(thresholds)=={(i,j) for i in range(1,11) for j in range(1,6)},'Outer fold coverage')
    for t in tests:
        s=index[idx(t)]
        cutoff=thresholds[int(t['repeat']),int(t['outer_fold'])]
        require(t['diagnosis']==s['diagnosis'] and t['outer_fold']==s['fold']
                and abs(float(t['cutoff'])-cutoff)<1e-9 and abs(float(t['MNDI'])-float(s['MNDI']))<1e-9
                and t['prediction']==('M' if float(t['MNDI'])>=cutoff else 'B'),
                'A held-out decision does not agree with the original score or training cutoff.')
    print('WDBC | 569 cases, 5690 held-out scores, 50 fold-specific cutoffs')
    check('Median cutoff',statistics.median(thresholds.values()),1.8468)
    metrics={r['metric']:r for r in rows(n/'performance.csv')}
    for name,target in [('AUROC',.940674),('sensitivity',.84434),('specificity',.91905)]:
        check(name,metrics[name]['estimate'],target)
    if not full:
        return
    comp={r['method']:r for r in rows(root/'04_MNDI_comparison'/'comparison.csv')}
    require(len(comp)==9,'Missing comparison')
    check('Pairwise diagonal AUROC',comp['pair_diagonal']['patient_AUROC'],.940859)
    models={r['model']:r for r in rows(root/'06_MNDI_incremental_value'/'model_summary.csv') if r['design']=='primary'}
    for key,expected in zip(['original_10','network_5','original_plus_MNDI','original_plus_network'],
                            [.98374,.92833,.98249,.98101]):
        check(key+' mean fold AUROC',models[key]['AUROC_mean'],expected,.001)
    sens={r['set']:r for r in rows(root/'08_MNDI_feature_redundancy'/'sensitivity.csv')}
    check('Area as only size feature',sens['one_size__area']['patient_AUROC'],.93094)
    extra=root/'21_WDBC_supporting_analyses'
    pairs=rows(extra/'edge_effects.csv')
    require(len(pairs)==45 and pairs[0]['pair']=='area_mean__concave_points_mean','Leading pair')
    check('Leading pair effect',pairs[0]['r_malignant_minus_benign'],.918715)
    sub={r['percent']:r for r in rows(extra/'reference_summary.csv')}
    check('Reconstructed 25% AUROC',sub['25']['AUROC'],.938213)

def fnac(root):
    p=root/'16_FNAC_MNDI_evaluation'
    a={r['analysis']:r for r in rows(p/'sensitivity_analyses.csv')}
    require([a['Primary'][k] for k in ('patients','C2','C5')]==['256','168','88'],'FNAC composition')
    print('FNAC | C2 vs C5')
    check('Primary AUROC',a['Primary']['AUROC'],.691829)
    check('Held-out site AUROC',a['Site held out']['AUROC'],.686418)

def breakhis(root):
    p=root/'20_BreaKHis_MNDI_evaluation'
    runs=[f.parent for f in sorted(p.glob('*/run.json')) if json.loads(f.read_text(encoding='utf-8-sig')).get('status')=='complete']
    require(len(runs)>0,'Missing complete Step 20 report')
    print('BreaKHis |',runs[-1])
    a={r['minimum_objects']:r for r in rows(runs[-1]/'Table_S2.csv')}
    require([int(a[k]['images']) for k in ['5','10','20','30','50']]==[1772,1719,1464,1191,671],'Retention by cutoff')
    require([a['20'][k] for k in ('n','n_B','n_M')]==['81','24','57'],'BreaKHis case codes')
    check('Case AUROC',a['20']['AUROC'],.548977)
    if not (runs[-1]/'Figure_S4_review.png').is_file():
        print('Figure S4 absent. Review images are required to regenerate the illustration.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task',nargs='?',default='files',choices=['files','wdbc-core','wdbc','fnac','breakhis','all'])
    parser.add_argument('--results',type=Path,default=DEFAULT)
    a=parser.parse_args()
    files()
    if a.task in ['wdbc-core','wdbc','all']:
        wdbc(a.results,a.task!='wdbc-core')
    if a.task in ['fnac','all']:
        fnac(a.results)
    if a.task in ['breakhis','all']:
        breakhis(a.results)
    print('Selected checks passed.')
