import sys, json; sys.path.insert(0,'../rev/an')
import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
sys.path.insert(0,'../b/code/study')
from common import is_vuln, lines_of, bidir
from lib1 import *
from collections import Counter
plt.rcParams.update({'font.family':'Liberation Serif','font.size':10,'axes.labelsize':10,'xtick.labelsize':10,'ytick.labelsize':10,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':400,'axes.linewidth':0.8})
BL,OR,GR='#0072B2','#D55E00','#7F7F7F'; W=3.3
rng=np.random.default_rng(20261004); BOOT=10000
W_=rng.multinomial(NCL,np.ones(NCL)/NCL,size=BOOT).astype(np.float32); SW=W_[:,cpos]
EXs={c:np.array([exact(r) for r in conds[c]]) for c in conds}   # seeds x 955
def cb(x,mask=None):
    m=np.ones(len(x),bool) if mask is None else mask; w=SW*m[None,:]; den=w.sum(1); ok=den>0; b=(w@x)[ok]/den[ok]
    return x[m].mean()*100,np.percentile(b,2.5)*100,np.percentile(b,97.5)*100
S=json.load(open('../rev/an/stats3.json')) if False else None
# ---------- Fig 1 workflow
def fig1():
    fig,ax=plt.subplots(figsize=(W,5.4)); ax.axis('off'); ax.set_xlim(0,10); ax.set_ylim(0,18.4)
    def box(x,y,w,h,t,c):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02,rounding_size=0.25',fc=c,ec='#444',lw=0.8)); ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=10,linespacing=1.2)
    def arr(x1,y1,x2,y2): ax.annotate('',xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle='->',lw=0.9,color='#333'))
    box(0.1,15.8,9.8,2.4,'Big-Vul, curated C/C++ subset\n4,074 + 4,074 train, 1,007 + 1,007 test','#E3EEF8'); arr(5,15.8,5,14.9)
    box(0.1,12.5,9.8,2.4,'Exclusions and class balance\n3,903 + 3,903 train, 955 + 955 test','#E3EEF8'); arr(2.6,12.5,2.6,11.6); arr(7.4,12.5,7.4,11.6)
    box(0.1,8.3,4.8,3.3,'Retrieval index\nMiniLM, top-1,\nsame-CVE excluded','#FBEBD3'); box(5.1,8.3,4.8,3.3,'Input variants\ncomments stripped,\nidentifiers neutral,\nline numbers','#FBEBD3'); arr(2.6,8.3,4.2,7.3); arr(7.4,8.3,5.8,7.3)
    box(0.1,3.8,9.8,3.5,'Eight training conditions\nnull, retrieved, random,\nunannotated, vulnerable-only,\ncomments, neutral, linenum','#E4F1EA'); arr(5,3.8,5,2.9)
    box(0.1,0.0,9.8,2.9,'25 runs, greedy decoding,\nsame 1,910 test functions;\nstrict line scorer, cluster bootstrap,\nequivalence tests, interventions','#ECE6F2')
    fig.savefig('fig/fig1.png',bbox_inches='tight',pad_inches=0.03); plt.close()
# ---------- Fig 2 exact match by condition
def fig2():
    order=[('null',BL),('retrieved',BL),('random',BL),('unannotated',BL),('comments',OR),('neutral',OR),('linenum',OR),('vulonly_retrieved',GR)]
    fig,ax=plt.subplots(figsize=(W,3.3)); y=np.arange(len(order))[::-1]
    for (c,col),yy in zip(order,y):
        e,lo,hi=cb(EXs[c].mean(0)); ax.plot([lo,hi],[yy,yy],color=col,lw=2.2,solid_capstyle='butt'); ax.plot(e,yy,'D',color=col,ms=6)
        ax.plot(EXs[c].mean(1)*100,[yy]*3,'o',mfc='white',mec=col,ms=3.6,mew=0.8)
    ax.set_yticks(y); ax.set_yticklabels(['null','retrieved','random','unannotated','comments','neutral','linenum','vul.-only*']); ax.set_xlim(66,90); ax.set_xlabel('Exact match (%)'); ax.axvline(0,color='k',lw=0)
    fig.savefig('fig/fig2.png',bbox_inches='tight',pad_inches=0.03); plt.close()
# ---------- Fig 3 contrasts with equivalence band
def fig3():
    P=json.load(open('../rev/an/stats3.json')) 
    return P
# ---------- Fig 4 identity heatmap
def sig(run):
    rows=[json.loads(l) for l in open(B+f'runs/{run}/pred_compact.jsonl')]
    out=[]
    for i in pos:
        r=rows[i]; pp=is_vuln(r['predict']) ; out.append(tuple(sorted(lines_of(r['predict']))) if pp else ('__none__',))
    return out
def fig4():
    fam=['null','retrieved','random','unannotated']; R=[r for c in fam for r in conds[c]]; SG={r:sig(r) for r in R}
    n=len(R); Mx=np.zeros((n,n))
    for a in range(n):
        for b_ in range(n): Mx[a,b_]=np.mean([x==y for x,y in zip(SG[R[a]],SG[R[b_]])])*100
    fig,ax=plt.subplots(figsize=(W,3.2)); im=ax.imshow(Mx,cmap='Blues',vmin=80,vmax=100)
    ax.set_xticks([1,4,7,10]); ax.set_xticklabels(['null','retr.','rand.','unann.']); ax.set_yticks([1,4,7,10]); ax.set_yticklabels(['null','retrieved','random','unannotated'])
    for k in (2.5,5.5,8.5): ax.axhline(k,color='k',lw=1); ax.axvline(k,color='k',lw=1)
    ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
    cb_=fig.colorbar(im,ax=ax,fraction=0.046,pad=0.03); cb_.set_label('Identical output (%)'); cb_.outline.set_visible(False)
    fig.savefig('fig/fig4.png',bbox_inches='tight',pad_inches=0.03); plt.close(); return Mx
# ---------- Fig 5 similarity terciles
def fig5():
    sim=np.array([M[i]['ex_sim'] for i in pos]); q=np.quantile(sim,[1/3,2/3]); t=np.digitize(sim,q)
    fig,ax=plt.subplots(figsize=(W,2.9)); xs=np.arange(3); w=0.36
    for k,(c,col,lab) in enumerate((('null',GR,'null'),('retrieved',BL,'retrieved'))):
        for j in range(3):
            e,lo,hi=cb(EXs[c].mean(0),t==j); ax.bar(xs[j]+(k-.5)*w,e,w,color=col,label=lab if j==0 else None); ax.plot([xs[j]+(k-.5)*w]*2,[lo,hi],color='k',lw=1)
    ax.set_xticks(xs); ax.set_xticklabels([f'low\n<{q[0]:.2f}',f'middle',f'high\n>{q[1]:.2f}']); ax.set_ylim(60,92); ax.set_ylabel('Exact match (%)'); ax.set_xlabel('Exemplar similarity tercile'); ax.legend(frameon=False,loc='upper left',ncol=2,fontsize=10)
    fig.savefig('fig/fig5.png',bbox_inches='tight',pad_inches=0.03); plt.close()
# ---------- Fig 6 taxonomy
def tax(c):
    cat=Counter(); tot=0
    for r in conds[c]:
        rows=[json.loads(l) for l in open(B+f'runs/{r}/pred_compact.jsonl')]; strip=c=='linenum'
        for i in pos:
            x=rows[i]; pp=is_vuln(x['predict'],strip); G=set(lines_of(x['label'],strip)); Pl=set(lines_of(x['predict'],strip)) if pp else set(); Gm=Counter(lines_of(x['label'],strip)); Pm=Counter(lines_of(x['predict'],strip)) if pp else Counter()
            tot+=1
            if not pp: k='not detected'
            elif Gm==Pm: k='exact'
            elif G==Pl: k='count mismatch'
            elif G<Pl: k='extra lines'
            elif Pl<G: k='gold missing'
            elif G&Pl: k='partial overlap'
            elif bidir(sorted(G),sorted(Pl))>=0.75: k='near miss'
            else: k='wrong lines'
            cat[k]+=1
    return {k:v/tot*100 for k,v in cat.items()}
def fig6():
    cs=['null','retrieved','random','unannotated','comments','neutral','linenum']; T={c:tax(c) for c in cs}
    ks=['not detected','gold missing','extra lines','partial overlap','near miss','wrong lines','count mismatch']; cols=['#999999','#0072B2','#E69F00','#009E73','#CC79A7','#D55E00','#56B4E9']
    fig,ax=plt.subplots(figsize=(W,3.4)); left=np.zeros(len(cs)); y=np.arange(len(cs))[::-1]
    for k,col in zip(ks,cols):
        v=np.array([T[c].get(k,0) for c in cs]); ax.barh(y,v,left=left,color=col,label=k,height=0.7); left+=v
    ax.set_yticks(y); ax.set_yticklabels(cs); ax.set_xlabel('Share of vulnerable functions (%)'); ax.legend(frameon=False,fontsize=10,loc='upper center',bbox_to_anchor=(0.45,-0.25),ncol=2,columnspacing=0.8,handlelength=1)
    fig.savefig('fig/fig6.png',bbox_inches='tight',pad_inches=0.03); plt.close(); return T
if __name__=='__main__':
    fig1(); fig2(); Mx=fig4(); fig5(); T=fig6(); json.dump(T,open('tax.json','w'),indent=1)
    print({c:{k:round(v,1) for k,v in d.items()} for c,d in T.items()})
    print('identity same-cond / cross-cond range'); n=12
    same=[Mx[a,b] for a in range(n) for b in range(n) if a<b and a//3==b//3]; cross=[Mx[a,b] for a in range(n) for b in range(n) if a<b and a//3!=b//3]
    print(min(same),max(same),min(cross),max(cross))
