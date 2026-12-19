import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import lab
if len(sys.argv)<2:raise SystemExit('Usage: dock/check.py JOB_ID [--run]  (JOB_ID = results folder name)')
d=dict(task='vina',id=sys.argv[1])
r=lab.run(d,print) if '--run' in sys.argv else lab.analyse(lab.job(d))
for row in r['table']:print(*row,sep='\t')
