import json, csv, numpy as np
from collections import Counter, defaultdict
B='/tmp/claude-0/-home-claude/8040b9e1-9655-5eba-9ae4-3c6fb823dc99/scratchpad/b/bundle2/'
M=json.load(open(B+'data/meta_test.json')); MT=json.load(open(B+'data/meta_train.json'))
pos=[i for i,m in enumerate(M) if m['vul']]; neg=[i for i,m in enumerate(M) if not m['vul']]
# per-sample
EX={}; PRED={}
for r in csv.DictReader(open(B+'results/per_sample.csv')):
    run=r['run']; i=int(r['test_row'])
    EX.setdefault(run,{})[i]=(r['exact'],r['pred_vulnerable'],r['bidir_similarity'],r['iou'])
runs=sorted(EX)
def exact(run): return np.array([float(EX[run][i][0]) for i in pos])
def predpos(run): return np.array([float(EX[run][i][1]) for i in range(len(M))])
def iou(run): return np.array([float(EX[run][i][3]) for i in pos])
conds=defaultdict(list)
for r in runs:
    c=r.rsplit('_s',1)[0] if '_s' in r else r; conds[c].append(r)
for c in conds: conds[c]=sorted(conds[c])
# clusters over the vulnerable functions
cl={}; cpos=[]
for k,i in enumerate(pos):
    c=M[i]['cve'] or f'__blank{k}'; cpos.append(cl.setdefault(c,len(cl)))
cpos=np.array(cpos); NCL=len(cl)
