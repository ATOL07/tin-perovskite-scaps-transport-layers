from common import *
PN=[f'{e}/{h}' for e,h in PAIRS]
def fam_weights(sets):
    fam={}
    for m,ids in sets.items():
        g={}
        for sid in ids:
            S=SETS[sid]; g.setdefault((S['Eg'],S['chi'],S['eps'],S['mu_n'],S['mu_p']),[]).append(sid)
        for mem in g.values():
            for sid in mem: fam[sid]=1.0/len(mem)/len(g)
    return fam
def analyse(df, ab, tols=(0,0.2,0.5), fail='drop', sets=None, verbose=True):
    sc, M = scenario_tables(df, ab, sets)
    if fail=='zero': M=np.nan_to_num(M, nan=0.0)
    keep=~np.isnan(M).any(1); sc=[s for s,k in zip(sc,keep) if k]; M=M[keep]
    ref=np.array([df[(df.absorber==ab)&(df.etl_set==REF[e])&(df.htl_set==REF[h])].PCE.mean() for e,h in PAIRS])
    tau=tau_rows(M, np.tile(ref,(len(M),1)))
    fam=fam_weights(sets or sets_by_material(df[df.absorber==ab]))
    wt=np.array([np.prod([fam[s[m]] for m in s]) for s in sc]); wt/=wt.sum()
    res=dict(n=len(M), n_all=len(keep), tau_med=np.median(tau), tau_q=(np.percentile(tau,25),np.percentile(tau,75)),
             p_tau_lt05=np.mean(tau<0.5), famw_tau_med=float(np.interp(0.5,np.cumsum(wt[np.argsort(tau)]),np.sort(tau))))
    for t in tols:
        W=winners(M,t); unique=W.sum(1)==1
        res[f'cobest_{t}']=pd.Series(W.mean(0),index=PN)
        res[f'cobest_famw_{t}']=pd.Series((W*wt[:,None]).sum(0),index=PN)
        res[f'unique_{t}']=unique.mean()
    gap=np.sort(M,1); res['gap12']=gap[:,-1]-gap[:,-2]
    res['ref_best']=PN[int(np.argmax(ref))]; res['ref']=pd.Series(ref,index=PN)
    return res, sc, M, tau, wt
if __name__=='__main__':
    B=baseline(); out={}
    for ab in ABS:
        r,sc,M,tau,wt=analyse(B,ab); out[ab]=r
        print(f"\n######## {ab}: scenarios {r['n']}/{r['n_all']}  tau median {r['tau_med']:.2f} IQR {r['tau_q'][0]:.2f}-{r['tau_q'][1]:.2f}  P(tau<0.5) {r['p_tau_lt05']:.2f}  famW tau med {r['famw_tau_med']:.2f}")
        print('ref best',r['ref_best'],' | gap best-2nd: median %.3f, P(gap<0.2)=%.2f, P(gap<0.5)=%.2f'%(np.median(r['gap12']),np.mean(r['gap12']<0.2),np.mean(r['gap12']<0.5)))
        T=pd.DataFrame({'best_strict':r['cobest_0'],'cobest_0.2':r['cobest_0.2'],'cobest_0.5':r['cobest_0.5'],'famW_strict':r['cobest_famw_0'],'famW_0.2':r['cobest_famw_0.2'],'ref_PCE':r['ref']})
        print(T.sort_values('best_strict',ascending=False).round(3).to_string())
        print('unique winner fraction: tol0.2 %.2f  tol0.5 %.2f'%(r['unique_0.2'],r['unique_0.5']))
        r2,*_=analyse(B,ab,fail='zero'); print('fail->0: n',r2['n'],'tau med %.2f'%r2['tau_med'], 'top strict', r2['cobest_0'].idxmax(), round(r2['cobest_0'].max(),3))
        r3,*_=analyse(baseline(False),ab); print('without wf-margin rescues: n',r3['n'],'tau med %.2f'%r3['tau_med'],'top', r3['cobest_0'].idxmax(), round(r3['cobest_0'].max(),3))
    pd.to_pickle(out,'out_ranking.pkl')
