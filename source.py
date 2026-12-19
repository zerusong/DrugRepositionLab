import sys,json,urllib.parse
from lab import drug,pdb,disease,files
a=sys.argv[1:]
if not a:raise SystemExit('source.py drug [file.sdf] | pdb [file.pdb] | terms TARGET | disease TARGET [keyword] | paper QUERY')
if a[0]=='drug':
    d=drug({'drug':a[1] if len(a)>1 else 'drug.sdf'});d.pop('image')
    print(json.dumps(d,ensure_ascii=False,indent=2))
elif a[0]=='pdb':
    for f in a[1:] or files('.pdb'):
        d=pdb({'pdb':f});d.pop('lines');print(f,json.dumps(d,ensure_ascii=False,indent=2))
elif a[0] in ('terms','disease'):
    if len(a)<2:raise SystemExit('请输入靶点，可用逗号分隔')
    d=disease(dict(targets=a[1],term=' '.join(a[2:])))
    for row in d['terms' if a[0]=='terms' else 'table']:print(*row,sep='\t')
elif a[0]=='paper':
    print('https://pubmed.ncbi.nlm.nih.gov/?term='+urllib.parse.quote(' '.join(a[1:])))
else:raise SystemExit('Unknown command')
