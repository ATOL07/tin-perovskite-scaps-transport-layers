import os
from common import D
import pandas as pd, numpy as np, json
rng=np.random.default_rng(1)
d=pd.read_csv(os.path.join(D, 'stageK_morris.csv')); d['xv']=d.x.apply(json.loads)
LIM={'FA':1.40-0.25,'CS':1.31-0.25,'MA':1.23-0.25}
flag=(d.ok==True)&(d.Voc>d.absorber.map(LIM)); print('QC: Voc above Eg-0.25 V flagged as failed:',int(flag.sum())); d.loc[flag,'ok']=False
names={'ETL':['chi','Eg','eps','mu_n','ND','Nc'],'ETL-physND':['chi','Eg','eps','mu_n','ND','Nc'],'HTL':['VB','Eg','eps','mu_p','NA','Nv']}
rows=[]
for (g,ab,ct),G in d.groupby(['group','absorber','contact']):
    tr=[]; nfail_tr=0
    for t,T in G.groupby('traj'):
        T=T.sort_values('step'); X=np.array(T.xv.tolist()); Y=T.PCE.values; ok=(T.ok==True).values
        if not ok.all(): nfail_tr+=1
        ees=[]
        for s in range(1,len(T)):
            j=int(np.argmax(np.abs(X[s]-X[s-1]))); dx=X[s,j]-X[s-1,j]
            if ok[s] and ok[s-1]: ees.append((j,(Y[s]-Y[s-1])/dx))
        tr.append(ees)
    k=len(names[g])
    def stats(trs):
        out=np.full((k,3),np.nan)
        for j in range(k):
            v=np.array([e for t in trs for (jj,e) in t if jj==j])
            if len(v): out[j]=[np.mean(np.abs(v)),np.mean(v),np.std(v)]
        return out
    S=stats(tr)
    boot=np.array([stats([tr[i] for i in rng.integers(0,len(tr),len(tr))])[:,0] for _ in range(1000)])
    lo,hi=np.nanpercentile(boot,2.5,0),np.nanpercentile(boot,97.5,0)
    for j,n in enumerate(names[g]):
        nee=sum(1 for t in tr for (jj,_) in t if jj==j)
        rows.append(dict(group=g,absorber=ab,contact=ct,param=n,mu_star=S[j,0],ci_lo=lo[j],ci_hi=hi[j],mu=S[j,1],sigma=S[j,2],n_ee=nee,traj_with_fail=nfail_tr))
M=pd.DataFrame(rows); M.to_csv('out_morris.csv',index=False)
pd.set_option('display.width',200)
for (g,ct),G in M.groupby(['group','contact']):
    print(f'\n== {g} / {ct}  (mu* = mean |dPCE| over the full range, % abs; [95% bootstrap CI]; sigma)')
    for ab,H in G.groupby('absorber'):
        H=H.sort_values('mu_star',ascending=False)
        print(f'  {ab} (traj with a failure: {H.traj_with_fail.iloc[0]}/20): '+'; '.join(f"{r.param} {r.mu_star:.2f} [{r.ci_lo:.2f}-{r.ci_hi:.2f}] s{r.sigma:.2f} n{r.n_ee}" for r in H.itertuples()))
