import sys; sys.path.insert(0,'.')
exec(open('stats3.py').read().split("# margin sensitivity")[0].replace("print(a,b","pass #"))
from scipy import stats
import numpy as np, json
def tostp(est,se,m,df=None):
    cdf=(lambda z: stats.t.cdf(z,df)) if df else stats.norm.cdf
    return max(1-cdf((est+m)/se),1-cdf((m-est)/se))
out={}
for r in res:
    a,b=r['a'],r['b']; d=np.array(r['ps'])
    sb=r['se_boot']; est=r['est']
    sp=np.std(d,ddof=1)/np.sqrt(3)          # paired by seed
    s_pool=np.sqrt(2*pooled**2/3)
    va,vb=sds[a]**2/3,sds[b]**2/3; welch_df=(va+vb)**2/(va**2/2+vb**2/2); sw=np.sqrt(va+vb)
    cd=lambda se_seed,dfs: (np.hypot(sb,se_seed), (np.hypot(sb,se_seed)**4)/(se_seed**4/dfs))
    est_list={'bootstrap only':(sb,None),'normal, separate variances (reported)':(np.hypot(sb,sw),None),'Welch-Satterthwaite t':cd(sw,welch_df),'normal, pooled variance':(np.hypot(sb,s_pool),None),'t, pooled variance (8 df)':cd(s_pool,8),'paired by seed, t (2 df)':cd(sp,2),'two-stage bootstrap SD':(r['twostage_sd'],None)}
    for k,(se,df) in est_list.items():
        crit=stats.t.ppf(.95,df) if df else 1.645
        out.setdefault(k,[]).append(dict(pair=f'{a}-{b}',est=est,se=se,df=df,p2=tostp(est,se,2.0,df),ext=abs(est)+crit*se))
print(f"{'estimator':40s} min margin | TOST p at +-2 (5 contrasts) | #<.05 | #Holm<.05")
res_tab={}
for k,v in out.items():
    ps=[x['p2'] for x in v]; mm=max(x['ext'] for x in v)
    order=np.argsort(ps); hp=np.zeros(5); mx=0
    for rank,i in enumerate(order): mx=max(mx,min(1,(5-rank)*ps[i])); hp[i]=mx
    res_tab[k]=dict(min_margin=mm,p=ps,n_raw=int(sum(p<.05 for p in ps)),n_holm=int(sum(p<.05 for p in hp)))
    print(f"{k:40s} {mm:.2f} | {[round(p,3) for p in ps]} | {sum(p<.05 for p in ps)} | {int((hp<.05).sum())}")
json.dump(res_tab,open('est_tab.json','w'),indent=1)
print('paired seed diffs',[ (r['a'],r['b'],[round(x,2) for x in r['ps']]) for r in res])

print('\nmargin sweep: n contrasts equivalent (raw p<.05 / Holm<.05) by estimator')
sweep={}
for k in out:
    row=[]
    for m in (1.5,1.75,2.0,2.5,3.0):
        ps=[]
        for x in out[k]:
            ps.append(tostp(x['est'],x['se'],m,x['df']) if k not in ('bootstrap only','normal, separate variances (reported)','normal, pooled variance','two-stage bootstrap SD') else tostp(x['est'],x['se'],m,None))
        order=np.argsort(ps); hp=np.zeros(5); mx=0
        for rank,i in enumerate(order): mx=max(mx,min(1,(5-rank)*ps[i])); hp[i]=mx
        row.append((int(sum(p<.05 for p in ps)),int((hp<.05).sum())))
    sweep[k]=row; print(f'{k:40s}',row)
json.dump(sweep,open('sweep.json','w'))
