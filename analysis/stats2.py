import sys, time; sys.path.insert(0,'.')
from lib1 import *
import pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf, warnings; warnings.filterwarnings('ignore')
fam=['null','retrieved','random','unannotated']
rows=[]
for c in fam:
    for r in conds[c]:
        e=exact(r)
        for k in range(len(pos)): rows.append((c,r,k,int(cpos[k]),e[k]))
df=pd.DataFrame(rows,columns=['cond','run','func','cl','y']); print(df.shape)
df['one']=1
t0=time.time()
vc={'cl':'0+C(cl)','func':'0+C(func)','run':'0+C(run)'}
m=smf.mixedlm('y ~ C(cond, Treatment("null"))',df,groups=df['one'],vc_formula=vc)
r=m.fit(reml=True,method='lbfgs',maxiter=200)
print(time.time()-t0); print(r.summary())
import pickle; pickle.dump(r,open('lmm.pkl','wb'))
