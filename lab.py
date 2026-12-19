from pathlib import Path
import os,sys,json,csv,io,subprocess as sp,base64,math,uuid,datetime,shutil,re
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
raw=ROOT/'raw'
results=ROOT/'results'
results.mkdir(exist_ok=True)
def files(ext):return sorted(p.name for p in raw.iterdir() if p.is_file() and p.suffix.lower()==ext)
def get(name,ext):
    if name not in files(ext):raise ValueError('请在 raw 目录选择有效的 '+ext+' 文件')
    return raw/name
def csvout(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(rows)
def newdir():
    p=results/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:6]);p.mkdir();return p
def read(p):return p.read_text(encoding='utf8',errors='replace')
def drugfile(d):return get(d.get('drug','drug.sdf'),'.sdf')
def molecule(path):
    from rdkit import Chem
    with path.open('rb') as f:m=next(Chem.ForwardSDMolSupplier(f),None)
    if m is None or not m.GetNumHeavyAtoms():raise ValueError('无法解析 SDF 首个分子')
    return Chem.RemoveHs(m)
def drug(d):
    from rdkit import Chem
    from rdkit.Chem import rdMolDescriptors as desc,Draw
    p=drugfile(d);m=molecule(p)
    name=m.GetProp('_Name').strip() if m.HasProp('_Name') else ''
    m.RemoveAllConformers()
    pic=io.BytesIO();Draw.MolToImage(m,size=(860,480)).save(pic,format='PNG')
    return dict(name=name or p.stem,formula=desc.CalcMolFormula(m),heavy=m.GetNumHeavyAtoms(),charge=Chem.GetFormalCharge(m),key=Chem.MolToInchiKey(m),smiles=Chem.MolToSmiles(m),image=base64.b64encode(pic.getvalue()).decode())
def rank(d):
    from predict.rank import reference,rank as score,F
    m=molecule(drugfile(d));r=int(d['radius']);b=int(d['bits'])
    if not 1<=r<=5 or b not in (512,1024,2048,4096):raise ValueError('指纹参数无效')
    gen=F.GetMorganGenerator(radius=r,fpSize=b) if d['fp']=='morgan' else F.GetRDKitFPGenerator(fpSize=b)
    ref,excluded=reference(m);scores=score(ref,m,gen)
    out=[['排名','靶点','最高相似度','最近邻分子','参考数']]
    last=None
    for i,(s,t,n) in enumerate(sorted([(v[0][0],k,v[0][1]) for k,v in scores.items()],key=lambda x:(-x[0],x[1])),1):
        if s!=last:place=i
        last=s;out.append([place,t,round(s,6),n,len(scores[t])])
    p=newdir();csvout(p/'targets.csv',out);save(p,d)
    return dict(table=out,count=len(ref),id=p.name)
def disease(d):
    from predict.rank import rows
    t={x.strip().upper() for x in re.split('[,，| ]+',d['targets']) if x.strip()}
    if not t:raise ValueError('请输入靶点标签')
    q=d.get('term','').casefold().strip()
    hits={};terms=Counter()
    for r in rows('drugs.txt'):
        common=t&set(r['target'].upper().split('|'))
        if common and r['clinical_phase']=='Launched' and q in r['indication'].casefold():
            hits[r['pert_iname']]=[r['pert_iname'],', '.join(sorted(common)),r['indication']]
    for _,_,s in hits.values():terms.update(sorted(set(s.split('|'))-{''}))
    return dict(table=[['上市药物','命中标签','适应证']]+list(hits.values()),terms=[['适应证','药物数']]+[list(x) for x in terms.most_common()])
def coords(l):return [float(l[i:i+8]) for i in (30,38,46)]
def pdb(d):
    p=get(d['pdb'],'.pdb');chains=set();groups=defaultdict(list);lines=[];seen=set()
    for l in read(p).splitlines():
        if l.startswith('ENDMDL'):break
        if not l.startswith(('ATOM  ','HETATM')) or l[16] not in ' A':continue
        if l[12:16]+l[17:27] in seen:continue
        seen.add(l[12:16]+l[17:27])
        ch=l[21].strip() or '_'
        if l.startswith('ATOM'):chains.add(ch)
        elif l[17:20].strip() not in ('HOH','WAT','DOD') and l[76:78].strip() not in ('H','D'):
            groups[het(l)].append(coords(l))
        lines.append(l)
    if not chains:raise ValueError('PDB 第一模型中未找到蛋白 ATOM 记录')
    sites={k:[round(sum(a)/len(a),3) for a in zip(*v)] for k,v in groups.items()}
    return dict(chains=sorted(chains),sites=sites,lines=lines)
def het(l):return ':'.join([l[17:20].strip(),l[21].strip() or '_',l[22:27].strip()])
def save(p,d):(p/'settings.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
def job(d):
    name=d['id']
    if not re.fullmatch(r'\d{8}-\d{6}-[a-f0-9]{6}',name):raise ValueError('任务编号无效')
    p=results/name
    if not (p/'vina.txt').exists():raise ValueError('请先制备文件')
    return p
def prep(d):
    from rdkit import Chem
    from rdkit.Chem import AllChem
    from meeko import MoleculePreparation,PDBQTWriterLegacy
    import numpy as np
    p=newdir();m=molecule(drugfile(d));seed=int(d.get('seed',2026))
    if len(Chem.GetMolFrags(m))!=1:raise ValueError('检测到多个片段，请先准备单一配体，确认盐型及电荷。')
    if d.get('deprot'):
        matches=m.GetSubstructMatches(Chem.MolFromSmarts('[NH2]-S(=O)=O'))
        if len(matches)!=1:raise ValueError('仅可对单一匹配的一级磺酰胺去质子化')
        a=m.GetAtomWithIdx(matches[0][0]);a.SetNoImplicit(True);a.SetNumExplicitHs(1);a.SetFormalCharge(-1);Chem.SanitizeMol(m)
    m=Chem.AddHs(m);cfg=AllChem.ETKDGv3();cfg.randomSeed=seed
    if AllChem.EmbedMolecule(m,cfg)!=0:raise ValueError('无法生成三维构象')
    if AllChem.MMFFHasAllMoleculeParams(m):ff='MMFF94';status=AllChem.MMFFOptimizeMolecule(m,maxIters=1000)
    elif AllChem.UFFHasAllMoleculeParams(m):ff='UFF';status=AllChem.UFFOptimizeMolecule(m,maxIters=1000)
    else:raise ValueError('力场缺少该分子的参数')
    if status!=0:raise ValueError('能量优化未收敛，请检查输入结构')
    setups=MoleculePreparation().prepare(m)
    if len(setups)!=1:raise ValueError('配体存在多个制备方案，请单独处理')
    txt,ok,err=PDBQTWriterLegacy.write_string(setups[0],add_index_map=True)
    if not ok:raise ValueError(err)
    (p/'ligand.pdbqt').write_text(txt,encoding='ascii')
    Chem.MolToMolFile(m,str(p/'ligand.sdf'))
    if d.get('qt'):
        shutil.copyfile(get(d['qt'],'.pdbqt'),p/'receptor.pdbqt')
        if d.get('site'):raise ValueError('自备受体请手填同坐标系的中心')
    else:
        info=pdb(d);chains=d.get('chains') or info['chains']
        if not set(chains)<=set(info['chains']):raise ValueError('请选择有效蛋白链')
        keep=set(d.get('keep',[]))
        if d.get('site') in keep:raise ValueError('定位配体必须移出受体')
        if not keep<=info['sites'].keys():raise ValueError('保留组分无效')
        lines=[l for l in info['lines'] if (l.startswith('ATOM') and (l[21].strip() or '_') in chains) or (l.startswith('HETATM') and het(l) in keep)]
        (p/'input.pdb').write_text('\n'.join(lines)+'\n',encoding='ascii')
        cmd=[sys.executable,'-B','-X','utf8','-m','meeko.cli.mk_prepare_receptor','--read_pdb','input.pdb','-o','receptor','--default_altloc','A','-p']
        if d.get('omit'):cmd+=['-a']
        pr=sp.run(cmd,cwd=p,stdout=sp.PIPE,stderr=sp.STDOUT)
        (p/'prep.log').write_bytes(pr.stdout)
        if pr.returncode:raise ValueError('受体制备失败，请检查缺失残基或自备 PDBQT。详见 results/'+p.name+'/prep.log')
        if d.get('site'):d['center']=info['sites'][d['site']]
    rec=read(p/'receptor.pdbqt')
    if not any(l.startswith(('ATOM  ','HETATM')) for l in rec.splitlines()):raise ValueError('无效受体')
    if d.get('ref'):
        ref=molecule(get(d['ref'],'.sdf'))
        if not ref.GetConformer().Is3D() or Chem.MolToSmiles(ref)!=Chem.MolToSmiles(Chem.RemoveHs(m)):raise ValueError('参照须为相同配体、相同电荷和立体化学的实验三维 SDF')
        shutil.copyfile(get(d['ref'],'.sdf'),p/'reference.sdf')
    opt=['receptor = receptor.pdbqt','ligand = ligand.pdbqt','out = poses.pdbqt']
    for key in ('center','size'):
        v=d.get(key,[])
        if len(v)!=3:raise ValueError('请指定对接盒中心及边长')
        for axis,x in zip('xyz',v):
            x=float(x)
            if not math.isfinite(x) or (key=='size' and not 0<x<=100):raise ValueError('无效盒参数')
            opt.append(f'{key}_{axis} = {x:.3f}')
    for k,default,limit in [('exhaustiveness',16,128),('num_modes',9,50),('seed',2026,2147483647),('cpu',4,32)]:
        n=int(d.get(k,default))
        if not 1<=n<=limit:raise ValueError(k+' 超出范围')
        opt.append(f'{k} = {n}')
    save(p,d);(p/'vina.txt').write_text('\n'.join(opt)+'\n',encoding='ascii')
    return dict(id=p.name,config='\n'.join(opt),ff=ff,charge=Chem.GetFormalCharge(m))
def analyse(p):
    from rdkit import Chem
    from rdkit.Chem import rdMolAlign
    import numpy as np
    m=molecule(p/'ligand.sdf');ref=molecule(p/'reference.sdf') if (p/'reference.sdf').exists() else None
    receptor=[l for l in read(p/'receptor.pdbqt').splitlines() if l.startswith(('ATOM  ','HETATM')) and not l.split()[-1].startswith('H')]
    xyz=np.array([coords(l) for l in receptor])
    table=[['构象','Vina (kcal/mol)','实验 RMSD (Å)','最近残基','最近距离 (Å)']];poses=[]
    for block in read(p/'poses.pdbqt').split('ENDMDL'):
        if 'MODEL' not in block:continue
        ls=block.splitlines()
        score=float(next(l for l in ls if l.startswith('REMARK VINA RESULT')).split()[3])
        ix=[int(v) for l in ls if l.startswith('REMARK INDEX MAP') for v in l.split()[3:]]
        mapping=dict(zip(ix[::2],ix[1::2]))
        atom={int(l[6:11]):coords(l) for l in ls if l.startswith(('ATOM  ','HETATM'))}
        q=np.array([atom[mapping[i+1]] for i in range(m.GetNumAtoms())])
        for i,x in enumerate(q):m.GetConformer().SetAtomPosition(i,x.tolist())
        val=round(rdMolAlign.CalcRMS(m,ref,maxMatches=10000),3) if ref is not None else '—'
        ds=np.full(len(xyz),np.inf)
        for point in q:ds=np.minimum(ds,np.linalg.norm(xyz-point,axis=1))
        l=receptor[int(ds.argmin())]
        table.append([len(poses)+1,score,val,het(l),round(float(ds.min()),3)])
        pose=Chem.MolToMolBlock(m);poses.append(pose)
        (p/f'pose_{len(poses)}.sdf').write_text(pose+'$$$$\n',encoding='utf8')
    if not poses:raise ValueError('未找到有效对接构象')
    csvout(p/'scores.csv',table)
    return dict(id=p.name,poses=poses,table=table,receptor=read(p/'receptor.pdbqt'),ref=Chem.MolToMolBlock(ref) if ref is not None else '')
def run(d,send):
    k=d['task']
    if k=='files':return {ext:files('.'+ext) for ext in ['sdf','pdb','pdbqt']}
    if k=='pdb':
        a=pdb(d);a.pop('lines');return a
    if k=='vina':
        p=job(d)
        with sp.Popen([str(ROOT/'vina.exe'),'--config','vina.txt'],cwd=p,stdout=sp.PIPE,stderr=sp.STDOUT) as proc:
            buf=bytearray()
            while z:=proc.stdout.read1(4096):
                buf.extend(z)
                if b'*' in z:send(dict(progress=min(100,round(buf.count(b'*')*100/51))))
            (p/'vina.log').write_bytes(buf)
            if proc.wait():raise ValueError('对接失败，请查看该任务的 vina.log')
        return analyse(p)
    return {'drug':drug,'rank':rank,'disease':disease,'prep':prep}[k](d)

