import sys; sys.path.insert(0,'.')
from lib1 import *
import csv, re, json
from scipy import stats
rng=np.random.default_rng(20261004); BOOT=10000
W=rng.multinomial(NCL,np.ones(NCL)/NCL,size=BOOT).astype(np.float32); SW=W[:,cpos]
EXs={c:np.array([exact(r) for r in conds[c]]) for c in conds}
mean_ex=lambda c: EXs[c].mean(0)
def cb(x,mask=None):
    m=np.ones(len(x),bool) if mask is None else mask
    w=SW*m[None,:]; den=w.sum(1); ok=den>0; b=(w@x)[ok]/den[ok]
    return x[m].mean()*100, np.percentile(b,2.5)*100, np.percentile(b,97.5)*100
def cdiff(a,b,mask=None):
    return cb(mean_ex(a)-mean_ex(b),mask)
Mp=[M[i] for i in pos]; Mn=[M[i] for i in neg]
sim=np.array([m['ex_sim'] for m in Mp]); evul=np.array([m['ex_vul'] for m in Mp],bool)
OUT={}
# ---- blank CVE
tr_blank=sum(1 for m in MT if not m['cve']); te_blank=sum(1 for m in M if not m['cve']); te_blank_pos=sum(1 for m in Mp if not m['cve'])
trid={m['id']:m for m in MT}
UNK=dict(cve='?',cwe='',vul=False,gold_text=[])
class D(dict):
    def __missing__(s,k): return UNK
trid=D(trid)
print('exemplars outside final train meta:',sum(1 for m in M if m['ex_id'] not in trid),'queries')
ex_blank=sum(1 for m in M if not m['cve'] and trid[m['ex_id']]['cve']=='' )
ex_blank_pos=sum(1 for m in Mp if not m['cve'] and trid[m['ex_id']]['cve']=='' )
print('train rows',len(MT),'blank',tr_blank, 'test blank',te_blank,'(vul)',te_blank_pos,'| blank test queries whose exemplar is a blank-CVE training function:',ex_blank,'of',te_blank,'; vulnerable',ex_blank_pos,'of',te_blank_pos)
bm=np.array([not m['cve'] for m in Mp])
for a,b in [('retrieved','null'),('random','null')]:
    print('  blank-CVE subset',a,b,[round(x,2) for x in cdiff(a,b,bm)],'n',bm.sum(),'| CVE-bearing',[round(x,2) for x in cdiff(a,b,~bm)],'n',(~bm).sum())
print('  EM null blank vs not',round(mean_ex('null')[bm].mean()*100,1),round(mean_ex('null')[~bm].mean()*100,1))
OUT['blank']=dict(train_blank=tr_blank,train_n=len(MT),test_blank=te_blank,test_blank_pos=te_blank_pos,ex_blank=ex_blank,ex_blank_pos=ex_blank_pos)
# ---- similarity thresholds
print('\nsimilarity sensitivity (vulnerable test functions): retrieved-null, retrieved-random')
for th in (1.01,0.95,0.90,0.85,0.80,0.75,0.70):
    mk=sim<th; a=cdiff('retrieved','null',mk); b=cdiff('retrieved','random',mk)
    print(f'  sim<{th}: n={mk.sum()}  ret-null {a[0]:+.2f} [{a[1]:.2f},{a[2]:.2f}]  ret-rand {b[0]:+.2f} [{b[1]:.2f},{b[2]:.2f}]')
# counts across all test (1910) of sim thresholds
simall=np.array([m['ex_sim'] for m in M]); print('all test: >=0.90',(simall>=.9).sum(),'>=.95',(simall>=.95).sum(),'>=.99',(simall>=.99).sum(),'; vulnerable >=0.9',(sim>=.9).sum())
# listing of high-sim pairs
hs=[(M[i]['id'],M[i]['vul'],M[i]['ex_id'],round(M[i]['ex_sim'],4),M[i]['ex_vul'],M[i]['cve'] or '(blank)',trid[M[i]['ex_id']]['cve'] or '(blank)') for i in range(len(M)) if M[i]['ex_sim']>=.9]
print('high-sim pairs',len(hs)); 
for h in sorted(hs,key=lambda x:-x[3]): print('  ',h)
OUT['hs']=hs
# ---- leakage listing
def lines_norm(l): return " ".join(l.split())
leak=[]
for k,i in enumerate(pos):
    m=M[i]; G=[lines_norm(x) for x in m['gold_text']]; ctx=set(m['ex_lines'])
    # exemplar's vulnerable lines list is in the context only if exemplar vulnerable; here 'ex_lines' are first 50 lines of the exemplar
    if G and all(g in ctx for g in G): leak.append((m['id'],m['ex_id'],round(m['ex_sim'],3),m['n_gold'],int(m['ex_vul']),[round(EXs[c][:,k].mean(),2) for c in ('null','retrieved')]))
print('\nleak (all gold lines within exemplar first 50 lines):',len(leak))
for l in leak: print('  ',l)
OUT['leak']=leak
# ---- exemplar content measures
def jacc(a,b): 
    a,b=set(a),set(b); return len(a&b)/len(a|b) if a|b else 0
cwe_same=[]; share=[]; jac=[]
for m in Mp:
    e=trid[m['ex_id']]
    cwe_same.append(bool(m['cwe']) and bool(e['cwe']) and m['cwe']==e['cwe'])
    G=[lines_norm(x) for x in m['gold_text']]; EG=[lines_norm(x) for x in e['gold_text']] if e['vul'] else []
    share.append(len(set(G)&set(EG))>0); jac.append(jacc(G,EG))
cwe_same=np.array(cwe_same); share=np.array(share); jac=np.array(jac)
print('\nexemplar content (vulnerable queries): same CWE',cwe_same.sum(),'; exemplar vulnerable',evul.sum(),'; vul&sameCWE',(evul&cwe_same).sum(),'; shares >=1 gold line (exemplar vulnerable lines)',share.sum(),'; mean jaccard among exemplar-vulnerable',jac[evul].mean().round(3))
for name,mk in [('exemplar vulnerable',evul),('exemplar clean',~evul),('same CWE (any label)',cwe_same),('same CWE & exemplar vulnerable',evul&cwe_same),('shares >=1 gold line',share),('top-quartile similarity',sim>=np.percentile(sim,75))]:
    a=cdiff('retrieved','null',mk); b=cdiff('retrieved','random',mk); c=cdiff('unannotated','null',mk)
    print(f'  {name:32s} n={mk.sum():3d} ret-null {a[0]:+.2f} [{a[1]:.2f},{a[2]:.2f}] ret-rand {b[0]:+.2f} [{b[1]:.2f},{b[2]:.2f}]  EM null {mean_ex("null")[mk].mean()*100:.1f}')
# CWE agreement among all 1910 test queries
cwe_all=[bool(m['cwe']) and bool(trid[m['ex_id']]['cwe']) and m['cwe']==trid[m['ex_id']]['cwe'] for m in M]
print('  same CWE share across all 1910:',np.mean(cwe_all).round(3),'; both CWE known',np.mean([bool(m['cwe']) and bool(trid[m['ex_id']]['cwe']) for m in M]).round(3))
cwe_pos=[bool(m['cwe']) for m in Mp]; print('  vulnerable queries with a CWE label',np.mean(cwe_pos).round(3))
OUT['content']=dict(same_cwe=int(cwe_same.sum()),vul_same=int((evul&cwe_same).sum()),share=int(share.sum()))
json.dump(OUT,open('audit1.json','w'),default=float)
