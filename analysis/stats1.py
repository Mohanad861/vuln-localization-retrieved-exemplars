import sys; sys.path.insert(0,'.')
from lib1 import *
from scipy import stats
rng=np.random.default_rng(20261004)
BOOT=10000
W=rng.multinomial(NCL,np.ones(NCL)/NCL,size=BOOT).astype(np.float32); SW=W[:,cpos]
def boot_diff(d):
    b=(SW@d)/SW.sum(1); return d.mean(), np.percentile(b,[2.5,97.5]), b.std(ddof=1)
fam=['null','retrieved','random','unannotated']
pairs=[('retrieved','null'),('retrieved','random'),('retrieved','unannotated'),('random','null'),('unannotated','null')]
EXs={c:np.array([exact(r) for r in conds[c]]) for c in conds}  # seeds x functions
res={}
# ---- pooled seed SD across the four retrieval-family conditions (8 df)
sds={c:np.std(EXs[c].mean(1)*100,ddof=1) for c in fam}
pooled=np.sqrt(np.mean([v**2 for v in sds.values()])); df_pool=4*(3-1)
print('seed SDs',{k:round(v,3) for k,v in sds.items()},'pooled',round(pooled,3),'df',df_pool)
out=[]
for a,b in pairs:
    d=(EXs[a].mean(0)-EXs[b].mean(0))
    est,ci,se_boot=boot_diff(d); est*=100; se_boot*=100; ci=ci*100
    # E1: reported (separate condition variances)
    se_seed=np.sqrt(sds[a]**2/3+sds[b]**2/3); se_c=np.sqrt(se_boot**2+se_seed**2)
    # per-seed index-paired contrasts
    ps=[(EXs[a][s].mean()-EXs[b][s].mean())*100 for s in range(3)]
    # Welch-Satterthwaite df for the seed part
    num=(sds[a]**2/3+sds[b]**2/3)**2; den=(sds[a]**4/9)/2+(sds[b]**4/9)/2; df_seed=num/den
    # E2: t with WS df for the combined SE
    df_c=se_c**4/((se_boot**4/(NCL-1))+(se_seed**4/df_seed))
    # E3: pooled seed SD with 8 df
    se_seed_p=pooled*np.sqrt(2/3); se_c3=np.sqrt(se_boot**2+se_seed_p**2); df3=se_c3**4/((se_boot**4/(NCL-1))+(se_seed_p**4/df_pool))
    # E5: crossed resampling: clusters AND seeds
    out.append(dict(a=a,b=b,est=est,se_boot=se_boot,se_seed=se_seed,se_c=se_c,ps=ps,df_seed=df_seed,df_c=df_c,se_c3=se_c3,df3=df3,ci_boot=ci))
    print(f'{a}-{b}: est {est:+.2f} se_boot {se_boot:.3f} se_seed {se_seed:.3f} se_c {se_c:.3f} | per-seed {[round(x,2) for x in ps]} | dfseed {df_seed:.2f} dfc {df_c:.2f} | pooled se_seed {se_seed_p:.3f} se_c3 {se_c3:.3f} df3 {df3:.1f}')
# margins each estimator supports
def sup(est,se,df,alpha=0.05):
    q=stats.t.ppf(1-alpha,df) if df is not None else stats.norm.ppf(1-alpha)
    return abs(est)+q*se
print('\nminimal margin supported (90% interval, upper |limit|):')
rows=[]
for o in out:
    n=sup(o['est'],o['se_c'],None); t_ws=sup(o['est'],o['se_c'],o['df_c']); n3=sup(o['est'],o['se_c3'],None); t3=sup(o['est'],o['se_c3'],o['df3'])
    # E4 per-seed paired t (df=2)
    ps=np.array(o['ps']); m=ps.mean(); se4=ps.std(ddof=1)/np.sqrt(3); t4=abs(m)+stats.t.ppf(.95,2)*se4
    # bootstrap only
    nb=abs(o['est'])+1.645*o['se_boot']
    rows.append((o['a'],o['b'],nb,n,t_ws,n3,t3,t4))
    print(f"{o['a']:>12}-{o['b']:<12} bootstrap-only {nb:.2f} | reported normal {n:.2f} | WS-t {t_ws:.2f} | pooled normal {n3:.2f} | pooled t(8df) {t3:.2f} | paired-by-seed t(2df) {t4:.2f}")
print('max over contrasts:', [round(max(r[k] for r in rows),2) for k in range(2,8)])
# TOST p at margin 2 under each estimator
print('\nTOST p at +-2:')
for o in out:
    d=abs(o['est']); 
    def p(se,df): 
        z=(2-d)/se; return 1-(stats.t.cdf(z,df) if df else stats.norm.cdf(z))
    print(o['a'],o['b'],'normal',round(p(o['se_c'],None),4),'WS-t',round(p(o['se_c'],o['df_c']),4),'pooled-t',round(p(o['se_c3'],o['df3']),4))
import pickle; pickle.dump(dict(out=out,sds=sds,pooled=pooled),open('stats1.pkl','wb'))
