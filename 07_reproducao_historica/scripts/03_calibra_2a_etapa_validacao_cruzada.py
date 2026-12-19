"""Exploracao que fundamenta muniz_2024.json (gerada em 27/10/2026). Ver NOTA_REPRODUCAO_MUNIZ_2024.md."""
import os
import sys, itertools, numpy as np, pandas as pd
RAIZ=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
t7=pd.read_csv(RAIZ+"/04_dados_indicadores/01_brutos/muniz_2024_tabelas/tabela7_subindices_AESI.csv",sep=";").set_index("sigla")
dims=["TEC","ECO","SOC","ENV","INS"]; x=np.linspace(0,1,101)
def tri(v,a,b,c):
    v=np.asarray(v,float); up=(v-a)/(b-a) if b>a else (v>=b)*1.0; dn=(c-v)/(c-b) if c>b else (v<=b)*1.0
    return np.clip(np.minimum(up,dn),0,1)
IN=[(0,0,.5),(0,.5,1),(.5,1,1)]
OUT=np.array([tri(x,*p) for p in [(0,0,.25),(0,.25,.5),(.25,.5,.75),(.5,.75,1),(.75,1,1)]])
G=np.array([[[tri(t7.loc[u,d],*p) for p in IN] for d in dims] for u in t7.index])
combs=np.array(list(itertools.product(range(3),repeat=5)))
ativ=np.ones((len(t7),243))
for k in range(5): ativ=np.minimum(ativ,G[:,k,combs[:,k]])
y=t7.AESI.values
# regras que cada unidade dispara com forca > 0.2
for i,u in enumerate(t7.index):
    idx=np.where(ativ[i]>0.2)[0]
    print(u, [("".join("WMS"[c] for c in combs[j]),round(ativ[i,j],2)) for j in idx])
cache={}
def saida(cons):
    A=np.stack([np.where(cons[None,:]==j,ativ,0).max(1) for j in range(5)],1)
    mu=np.minimum(A[...,None],OUT[None]).max(1); return (mu*x).sum(1)/mu.sum(1)
res=[]
cortes_cand=list(itertools.combinations(np.arange(1,16)/16,4))
for w in itertools.product(range(11),repeat=4):
    r=10-sum(w)
    if r<0: continue
    W=np.array(list(w)+[r],float)/10; s=(combs*W).sum(1)/2
    for c in cortes_cand[::1]:
        cons=np.searchsorted(np.array(c),s,side="right")
        key=cons.tobytes()
        if key not in cache: cache[key]=saida(cons)
        p=cache[key]; d=np.abs(p-y)
        res.append(((d<=0.0015).sum(),-np.sqrt((d**2).mean()),tuple(W),c))
res.sort(reverse=True)
for r in res[:8]: print(r)
print("distintos:",len(cache))

P=np.array(list(cache.values())); print("P",P.shape)
D=np.abs(P-y[None,:])
for i,u in enumerate(t7.index):
    m=np.ones(12,bool); m[i]=False
    sc=(D[:,m]<=0.0015).sum(1); top=sc==sc.max()
    rm=np.sqrt((D[top][:,m]**2).mean(1)); sel=np.where(top)[0][rm<=rm.min()+1e-4]
    pr=P[sel,i]
    print(f"LOO {u}: pub={y[i]:.3f} prev_mediana={np.median(pr):.3f} faixa=[{pr.min():.3f},{pr.max():.3f}] n={len(sel)} acertos_outros={sc.max()}")
