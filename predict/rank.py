from pathlib import Path
import csv,sys,argparse
from collections import defaultdict
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'libs'))
import rdkit
from rdkit import Chem,DataStructs,RDLogger
from rdkit.Chem import rdFingerprintGenerator as F
RDLogger.DisableLog('rdApp.*')
def load_drug(name='drug'):
    folder=here.parent/'raw'
    if str(name).lower()=='drug':
        path=folder/'drug.sdf'
        if not path.is_file():
            files=sorted(folder.glob('*.sdf'))
            if len(files)!=1:
                raise SystemExit('Place the intended molecule in raw/drug.sdf or specify its SDF path.')
            path=files[0]
    else:
        path=Path(name)
    if not path.is_file():
        raise SystemExit(f'SDF not found: {path}')
    with path.open('rb') as f:
        mol=next(Chem.ForwardSDMolSupplier(f),None)
    if mol is None or mol.GetNumAtoms()==0:
        raise SystemExit(f'Invalid first molecule in {path}')
    label=path.resolve()
    if label.is_relative_to(here.parent):
        label=label.relative_to(here.parent)
    return mol,label.as_posix()

def rows(name):
    with open(here/name,encoding='utf-8',newline='') as f:
        yield from csv.DictReader((s for s in f if not s.startswith('!')),delimiter='\t')
def reference(query):
    drug={r['pert_iname']:r for r in rows('drugs.txt') if r['target']}
    exclude=Chem.MolToInchiKey(query)[:14]
    ref={}
    blocked=set()
    for r in rows('samples.txt'):
        name=r['pert_iname'];key=r['InChIKey'].split('-')[0]
        if not key or not r['smiles'] or name not in drug:continue
        if key==exclude:
            blocked.add(name);continue
        if key not in ref:
            m=Chem.MolFromSmiles(r['smiles'])
            if m is None:continue
            if m.GetNumAtoms()==query.GetNumAtoms() and Chem.MolToInchiKey(m)[:14]==exclude:
                blocked.add(name);continue
            ref[key]=[name,m,set()]
        ref[key][2].update(drug[name]['target'].split('|'))
    return ref,blocked
def rank(ref,mol,generator):
    q=generator.GetFingerprint(mol)
    score=defaultdict(list)
    for name,m,targets in ref.values():
        s=DataStructs.TanimotoSimilarity(q,generator.GetFingerprint(m))
        for target in targets:score[target].append((s,name))
    for t in score:score[t].sort(reverse=True)
    return score

def main():
    cli=argparse.ArgumentParser(description='Broad Drug Repurposing Hub 2020-03-24 | max Tanimoto')
    cli.add_argument('sdf',nargs='?',default='drug')
    cli.add_argument('--fp',choices=('morgan','path'),default='morgan')
    cli.add_argument('--radius',type=int,default=2)
    cli.add_argument('--bits',type=int,default=2048)
    args=cli.parse_args()
    query,path=load_drug(args.sdf)
    print('Input SDF:',path,flush=True)
    smi=Chem.MolToSmiles(query)
    print('RDKit',rdkit.__version__,' |  Drug Repurposing Hub  2020-03-24')
    print('Query  ',smi,flush=True)
    if args.fp=='morgan':
        gen=F.GetMorganGenerator(radius=args.radius,fpSize=args.bits)
        method=f'Morgan r={args.radius}'
    else:
        gen=F.GetRDKitFPGenerator(fpSize=args.bits)
        method='RDKit path'
    print(f'{method}  |  {args.bits} bits  |  max Tanimoto per target',flush=True)
    ref,blocked=reference(query)
    print('Excluded duplicate query:',', '.join(sorted(blocked)) or 'none',flush=True)
    score=rank(ref,query,gen)
    ranked=sorted(((v[0][0],t,v[0][1]) for t,v in score.items()),key=lambda x:(-x[0],x[1]))
    print(f'{len(ref)} reference structures  |  {len(ranked)} target labels',flush=True)
    from datetime import datetime
    out=here/('targets_'+Path(path).stem+'_'+args.fp+'_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.csv')
    print(f'\nRank  Target      Score   Closest annotated compound')
    print('-'*57)
    last=None
    with out.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['rank','target','score','closest_compound','references'])
        for i,(s,t,n) in enumerate(ranked,1):
            if s!=last: place=i
            last=s
            w.writerow([place,t,s,n,len(score[t])])
            if i<=12:
                print(f'{place:>3}   {t:<11} {s:.3f}   {n}')
    print(f'\nSaved  predict/{out.name}')

if __name__=='__main__':main()
