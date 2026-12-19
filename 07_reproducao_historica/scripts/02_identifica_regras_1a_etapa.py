"""Exploracao que fundamenta muniz_2024.json (gerada em 27/10/2026). Ver NOTA_REPRODUCAO_MUNIZ_2024.md."""
import os
import sys, itertools, numpy as np, pandas as pd
RAIZ=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D=RAIZ+"/04_dados_indicadores/01_brutos/muniz_2024_tabelas/"
a=pd.read_csv(D+"tabela1_energia_2018_GWh.csv",sep=";").set_index("sigla")
b=pd.read_csv(D+"tabela2_social_ambiental_2018.csv",sep=";").set_index("sigla")
t7=pd.read_csv(D+"tabela7_subindices_AESI.csv",sep=";").set_index("sigla")
t=a.join(b.drop(columns="unidade"))
I=pd.DataFrame(index=t.index)
I["TEC1"]=t.TNR/t.TFC; I["TEC2"]=t.TRE/t.TPES
I["ECO1"]=t.TPES/t.GDP_milhoes_R; I["ECO2"]=t.GDP_milhoes_R/t.Pop_mil_hab
I["SOC1"]=t.REC/t.Pop_mil_hab; I["SOC2"]=t.GNI_gini
I["ENV1"]=t.ARH_km2/t.TFC; I["ENV2"]=t.TCO2_tCO2eq/t.TPES
I["INS1"]=t.TPES/t.TFC; I["INS2"]=t.GDP_milhoes_R/t.TFC
T5={"TEC1":("-",115),"TEC2":("+",2000),"ECO1":("-",40),"ECO2":("+",12e3),"SOC1":("+",230),"SOC2":("-",1),
    "ENV1":("-",50),"ENV2":("-",750e3),"INS1":("+",640),"INS2":("+",30e3)}
ESC={"TEC1":[1,100],"TEC2":[1,100,1000,2000],"ECO1":[1,10,100,1000,3.654],"ECO2":[1000,1000/3.654],
     "SOC1":[1000,1000/12,100],"SOC2":[1],"ENV1":[1,100,1000],"ENV2":[1,1000],"INS1":[1,100],"INS2":[1,1000,1000/3.654]}
est=["RO","AC","AM","RR","PA","AP","TO","MA","MT"]
def cands(k):
    pol,R=T5[k]; v=I[k].values; out=[]
    for s in ESC[k]:
        z=np.clip(v*s/R,0,1); out.append((f"T5x{s:g}", 1-z if pol=="-" else z))
    for nome,ref in [("mm12",I[k]),("mm9",I.loc[est,k])]:
        z=np.clip((v-ref.min())/(ref.max()-ref.min()),0,1); out.append((nome,1-z if pol=="-" else z))
    return out
x=np.linspace(0,1,101)
def tri(v,a,b,c):
    v=np.asarray(v,float)
    up=(v-a)/(b-a) if b>a else (v>=b)*1.0; dn=(c-v)/(c-b) if c>b else (v<=b)*1.0
    return np.clip(np.minimum(up,dn),0,1)
IN=[(0,0,.5),(0,.5,1),(.5,1,1)]
OUT=np.array([tri(x,*p) for p in IN])
pares=list(itertools.product(range(3),repeat=2))
tabs=np.array(list(itertools.product(range(3),repeat=9)))
def monot(tb):
    m=tb.reshape(3,3); return (np.diff(m,axis=0)>=0).all() and (np.diff(m,axis=1)>=0).all()
tabs=tabs[[monot(tb) for tb in tabs]]
print("tabelas monotonas:",len(tabs))
def avalia(n1,n2,tabs):
    g1=np.array([tri(n1,*p) for p in IN]).T; g2=np.array([tri(n2,*p) for p in IN]).T  # U,3
    ativ=np.stack([np.minimum(g1[:,i],g2[:,j]) for i,j in pares],1)  # U,9
    A=np.stack([(ativ[None,:,:]*(tabs[:,None,:]==j)).max(2) for j in range(3)],2)  # T,U,3
    mu=np.minimum(A[...,None],OUT[None,None]).max(2)  # T,U,101
    return (mu*x).sum(-1)/mu.sum(-1)
for dim,(k1,k2) in {"TEC":("TEC1","TEC2"),"ECO":("ECO1","ECO2"),"SOC":("SOC1","SOC2"),"ENV":("ENV1","ENV2"),"INS":("INS1","INS2")}.items():
    y=t7[dim].values; res=[]
    for (c1,n1),(c2,n2) in itertools.product(cands(k1),cands(k2)):
        p=avalia(n1,n2,tabs); e=np.sqrt(((p-y)**2).mean(1)); i=e.argmin()
        res.append((e[i],np.abs(p[i]-y).max(),c1,c2,tabs[i].reshape(3,3).tolist(),p[i]))
    res.sort(key=lambda r:r[0])
    print("\n==",dim)
    for r in res[:5]: print(f"rmse={r[0]:.4f} max={r[1]:.4f} {r[2]} {r[3]} tabela={r[4]}")
    print("   rep:",np.round(res[0][5],3).tolist()); print("   pub:",y.tolist())

print("\n\n### identificabilidade (mm12/mm12, todas as 3^9 tabelas, rmse<=0.0008)")
tabs_all=np.array(list(itertools.product(range(3),repeat=9)))
for dim,(k1,k2) in {"TEC":("TEC1","TEC2"),"ECO":("ECO1","ECO2"),"SOC":("SOC1","SOC2"),"ENV":("ENV1","ENV2"),"INS":("INS1","INS2")}.items():
    y=t7[dim].values; n1=dict(cands(k1))["mm12"]; n2=dict(cands(k2))["mm12"]
    p=avalia(n1,n2,tabs_all); e=np.sqrt(((p-y)**2).mean(1)); ok=tabs_all[e<=0.0008]
    g1=np.array([tri(n1,*q) for q in IN]).T; g2=np.array([tri(n2,*q) for q in IN]).T
    ativ=np.stack([np.minimum(g1[:,i],g2[:,j]) for i,j in pares],1).max(0)
    var=["*" if len(set(ok[:,c]))>1 else str(ok[0,c]) for c in range(9)]
    print(dim,"n_tabelas_ok=",len(ok)," celulas(1=linha in1, col in2):",np.array(var).reshape(3,3).tolist()," ativ_max:",np.round(ativ,2).reshape(3,3).tolist())
