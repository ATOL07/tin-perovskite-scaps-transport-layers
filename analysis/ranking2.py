from ranking import *
B=baseline()
print('== tie-aware Kendall tau-b (PCE rounded to resolution r before ranking)')
for ab in ABS:
    r,sc,M,tau,wt=analyse(B,ab,verbose=False)
    ref=r['ref'].values
    row=[]
    for res in (0, 0.1, 0.2, 0.5):
        if res==0: t=tau
        else: t=tau_rows(np.round(M/res)*res, np.tile(np.round(ref/res)*res,(len(M),1)))
        row.append(f'r={res}: med {np.nanmedian(t):.2f} P(<0.5) {np.nanmean(t<0.5):.2f}')
    print(ab,' | '.join(row))
print('\n== leave-one-paper-out (remove every set of one paper; keep >=1 set per material)')
papers=sorted({s['paper'] for s in SETS.values()})
for ab in ABS:
    base,*_=analyse(B,ab); b_tau=base['tau_med']; b_top=base['cobest_0.2'].idxmax(); b_val=base['cobest_0.2'].max()
    rows=[]
    for p in papers:
        sets={m:[s for s in v if SETS[s]['paper']!=p] for m,v in sets_by_material(B[B.absorber==ab]).items()}
        if any(len(v)==0 for v in sets.values()): rows.append((p,'removes a whole material - skipped',None,None)); continue
        r,*_=analyse(B,ab,sets=sets)
        rows.append((p, round(r['tau_med']-b_tau,2), r['cobest_0.2'].idxmax(), round(r['cobest_0.2'].max(),2)))
    df=pd.DataFrame(rows,columns=['paper','d_tau_med','top_cobest0.2','value'])
    print(f'\n{ab}: baseline tau med {b_tau:.2f}, top co-best(0.2) {b_top} {b_val:.2f}')
    print(df.to_string(index=False))
