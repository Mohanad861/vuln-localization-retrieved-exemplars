import sys; sys.path.insert(0,'.')
exec(open('audit1.py').read().split("Mp=[M[i]")[0].split("rng=np.random")[0])
exec("rng=np.random"+open('audit1.py').read().split("rng=np.random")[1].split("Mp=[M[i]")[0])
import csv,re
Mp=[M[i] for i in pos]
proj={r['CVE ID']:r['project'] for r in csv.DictReader(open('/tmp/claude-0/-home-claude/8040b9e1-9655-5eba-9ae4-3c6fb823dc99/scratchpad/b/sent/bigvul_cve_project.csv'))}
trproj=Counter(proj.get(m['cve']) for m in MT if m['cve'])
tp=[proj.get(m['cve']) for m in Mp]
print('vul test with project known',sum(p is not None for p in tp),'of',len(tp))
cnt=Counter(tp); print(cnt.most_common(8))
trset=set(p for p in trproj if p)
shared=np.array([p in trset for p in tp]); print('test projects also in train (known)',shared.sum(),'; project absent from train',(~shared&np.array([p is not None for p in tp])).sum())
known=np.array([p is not None for p in tp])
for name,mk in [('project shared with train',shared),('project NOT in train',known&~shared),('Chrome',np.array([p=='Chrome' for p in tp])),('non-Chrome',known&np.array([p!='Chrome' for p in tp]))]:
    if mk.sum()<20: print(name,mk.sum()); continue
    a=cdiff('retrieved','null',mk); b=cdiff('retrieved','random',mk); print(f'  {name:26s} n={mk.sum():3d} ret-null {a[0]:+.2f} [{a[1]:.2f},{a[2]:.2f}] ret-rand {b[0]:+.2f} [{b[1]:.2f},{b[2]:.2f}]')
yr=np.array([int(m['cve'].split('-')[1]) if m['cve'] else -1 for m in Mp]); tryr=[int(m['cve'].split('-')[1]) for m in MT if m['cve']]
print('train year range',min(tryr),max(tryr),'median',np.median(tryr),'| test median',np.median(yr[yr>0]),' test>=2016',(yr>=2016).sum(),' <=2015',((yr>0)&(yr<=2015)).sum())
for name,mk in [('CVE year <=2014',(yr>0)&(yr<=2014)),('CVE year 2015-2016',(yr>=2015)&(yr<=2016)),('CVE year >=2017',yr>=2017)]:
    a=cdiff('retrieved','null',mk); b=cdiff('retrieved','random',mk); print(f'  {name:20s} n={mk.sum():3d} ret-null {a[0]:+.2f} [{a[1]:.2f},{a[2]:.2f}] ret-rand {b[0]:+.2f} [{b[1]:.2f},{b[2]:.2f}]')
# later-than-train-median
med=np.median(tryr); mk=yr>med
a=cdiff('retrieved','null',mk); b=cdiff('retrieved','random',mk);print(f'  test CVE later than train median {med}: n={mk.sum()} ret-null {a[0]:+.2f} [{a[1]:.2f},{a[2]:.2f}] ret-rand {b[0]:+.2f} [{b[1]:.2f},{b[2]:.2f}]')
# gold lines beyond retained span: n_lines vs 50 exemplar window (query not truncated?) -> max gold_idx vs token limit unknown; report gold idx stats
mx=np.array([max(m['gold_idx']) if m['gold_idx'] else 0 for m in Mp]); nl=np.array([m['n_lines'] for m in Mp])
print('gold idx > 50:',(mx>50).sum(),'; functions >200 lines',(nl>200).sum(),'; max lines',nl.max())
# selection bound: comment-only excluded 50 test (any label?) and too long 2
# precision at prevalence with bootstrap over clusters (all 1910; negatives are singleton? use CVE cluster for negatives too)
def clusters_all():
    d={};c=[]
    for k,m in enumerate(M): c.append(d.setdefault(m['cve'] or f'__b{k}',len(d)))
    return np.array(c),len(d)
call,NA=clusters_all()
Wa=rng.multinomial(NA,np.ones(NA)/NA,size=BOOT).astype(np.float32)[:,call]
vul=np.array([m['vul'] for m in M],bool)
def tpr_fpr(cond):
    pp=np.mean([predpos(r) for r in conds[cond]],0)
    wv=Wa*vul; wn=Wa*(~vul)
    tpr=(wv@pp)/wv.sum(1); fpr=(wn@pp)/wn.sum(1)
    return pp[vul].mean(),pp[~vul].mean(),tpr,fpr
for cond in ('null','retrieved'):
    t0,f0,tpr,fpr=tpr_fpr(cond); print(cond,'TPR',round(t0*100,1),'FPR',round(f0*100,1))
    for p in (0.5,0.1,0.05,0.01):
        pr=lambda t,f: t*p/(t*p+f*(1-p)); pt=pr(t0,f0); b=pr(tpr,fpr)
        print(f'   prev {p:.2f}: precision {pt*100:.1f}% [{np.percentile(b,2.5)*100:.1f},{np.percentile(b,97.5)*100:.1f}]')
# worst-case selection bound: 50 comment-only+2 too-long test targets (all labels?) 
print('excluded test (vulnerable raw 1007 -> 955):',1007-955)
