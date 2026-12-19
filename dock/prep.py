import argparse,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import lab
cli=argparse.ArgumentParser(description='Choose receptor and pocket. All input files are in raw/.')
cli.add_argument('--drug',default='drug.sdf')
cli.add_argument('--pdb')
cli.add_argument('--qt')
cli.add_argument('--chains',nargs='+')
cli.add_argument('--site')
cli.add_argument('--keep',nargs='+',default=[])
cli.add_argument('--center',nargs=3,type=float)
cli.add_argument('--size',nargs=3,type=float,default=[24]*3)
cli.add_argument('--ref')
cli.add_argument('--omit',action='store_true')
cli.add_argument('--deprot',action='store_true')
cli.add_argument('--run',action='store_true')
cli.add_argument('--seed',type=int,default=2026)
cli.add_argument('--exhaustiveness',type=int,default=16)
cli.add_argument('--num_modes',type=int,default=9)
cli.add_argument('--cpu',type=int,default=4)
d=vars(cli.parse_args())
if not d['pdb'] and not d['qt']:
    print('raw:',lab.files('.pdb')+lab.files('.pdbqt'))
    f=input('受体文件名（含扩展名）: ').strip()
    d['qt' if f.lower().endswith('.pdbqt') else 'pdb']=f
    if d['pdb']:
        info=lab.pdb(d)
        print('链',info['chains'],'异源组分',info['sites'])
        d['chains']=input('链，空格分隔，回车选全部: ').split()
        d['keep']=input('保留的金属或辅因子标识，空格分隔，默认不保留: ').split()
        d['site']=input('定位配体标识，留空手动输入中心: ').strip()
        d['omit']=input('允许略去异常残基？[y/N] ').lower()=='y'
    if not d['site']:d['center']=input('盒中心 X Y Z: ').split()
if not d['center'] and not d['site']:cli.error('请输入 --site 或 --center X Y Z')
r=lab.prep(d);print(r['config'],'\nresults/'+r['id'])
if d['run']:print(lab.run(dict(task='vina',id=r['id']),print)['table'])
else:print('Run: .\\py\\python.exe dock\\check.py '+r['id']+' --run')
