import sys; sys.path.insert(0,'.')
from lib1 import *
from scipy import stats
import json
rng=np.random.default_rng(20261004)
BOOT=10000
W=rng.multinomial(NCL,np.ones(NCL)/NCL,size=BOOT).astype(np.float32); SW=W[:,cpos]
fam=['null','retrieved','random','unannotated']
pairs=[('retrieved','null'),('retrieved','random'),('retrieved','unannotated'),('random','null'),('unannotated','null')]
EXs={c:np.array([exact(r) for r in conds[c]]) for c in conds}
sds={c:np.std(EXs[c].mean(1)*100,ddof=1) for c in fam}
pooled=np.sqrt(np.mean([v**2 for v in sds.values()]))
res=[]
rng2=np.random.default_rng(7)
for a,b in pairs:
    d=EXs[a].mean(0)-EXs[b].mean(0); bd=(SW@d)/SW.sum(1)*100; est=d.mean()*100
    se_boot=bd.std(ddof=1); ci_boot=np.percentile(bd,[2.5,97.5])
    se_seed=np.sqrt(sds[a]**2/3+sds[b]**2/3); se_c=np.hypot(se_boot,se_seed)
    comb95=(est-1.96*se_c, est+1.96*se_c); comb90=(est-1.645*se_c, est+1.645*se_c)
    # two-stage bootstrap (clusters x seeds)
    bt=[]
    for k in range(4000):
        sa=rng2.integers(0,3,3); sb=rng2.integers(0,3,3)
        ya=EXs[a][sa].mean(0); yb=EXs[b][sb].mean(0)
        w=SW[k]; bt.append(((w@(ya-yb))/w.sum())*100)
    bt=np.array(bt); 
    # p for difference == 0 (bootstrap-only, two-sided) as in pipeline
    p_raw=min(1,2*min((bd<=0).mean(),(bd>=0).mean()))
    res.append(dict(a=a,b=b,est=est,se_boot=se_boot,ci_boot=ci_boot.tolist(),se_seed=se_seed,se_c=se_c,comb95=comb95,comb90=comb90,twostage_sd=bt.std(ddof=1),twostage_ci=np.percentile(bt,[2.5,97.5]).tolist(),p_raw=p_raw,
         ps=[(EXs[a][s].mean()-EXs[b][s].mean())*100 for s in range(3)]))
    print(a,b,f"est {est:+.2f} boot CI {ci_boot.round(2)} se_boot {se_boot:.3f} se_seed {se_seed:.3f} se_c {se_c:.3f} comb95 [{comb95[0]:.2f},{comb95[1]:.2f}] comb90 [{comb90[0]:.2f},{comb90[1]:.2f}] two-stage sd {bt.std(ddof=1):.3f} ci {np.percentile(bt,[2.5,97.5]).round(2)}")
# margin sensitivity: TOST p (normal, combined SE) per margin
margins=[1.0,1.25,1.5,1.75,2.0,2.5,3.0]
print('\nTOST p by margin (reported estimator)')
tab={}
for m in margins:
    ps=[]
    for r in res:
        z1=(r['est']+m)/r['se_c']; z2=(m-r['est'])/r['se_c']
        ps.append(max(1-stats.norm.cdf(z1),1-stats.norm.cdf(z2)))
    # Holm over the 5
    order=np.argsort(ps); hp=np.zeros(5); mx=0
    for rank,k in enumerate(order): mx=max(mx,min(1,(5-rank)*ps[k])); hp[k]=mx
    tab[m]=(ps,hp.tolist()); print(m,[round(x,3) for x in ps],'Holm',[round(x,3) for x in hp],'n eq (raw)',sum(p<.05 for p in ps),'n eq (Holm)',sum(p<.05 for p in hp))
# minimal margin supported (max over 5) under reported estimator
mm=max(max(abs(r['est'])+1.645*r['se_c'] for r in res),0); print('minimal margin',round(mm,3))
# break-even seed SD (common) such that minimal margin = 2.0 with normal; and = 2.5
def mm_for(sig):
    return max(abs(r['est'])+1.645*np.sqrt(r['se_boot']**2+2*sig**2/3) for r in res)
for target in (2.0,2.5,3.0):
    lo,hi=0.1,10
    for _ in range(60):
        mid=(lo+hi)/2
        if mm_for(mid)<target: lo=mid
        else: hi=mid
    print('break-even common seed SD for margin',target,':',round(lo,2))
# seeds needed (pooled sd 0.643) for margin 1.5 with se_boot fixed: se_seed^2 = 2 sig^2/n
sig=pooled
for target in (1.5,1.75):
    need=None
    for n in range(3,200):
        mmn=max(abs(r['est'])+1.645*np.sqrt(r['se_boot']**2+2*sig**2/n) for r in res)
        if mmn<target: need=n; break
    print('seeds needed for',target,need)
json.dump(dict(res=res,pooled=pooled,sds=sds,tab={str(k):v for k,v in tab.items()},mm=mm),open('stats3.json','w'),default=float,indent=1)
