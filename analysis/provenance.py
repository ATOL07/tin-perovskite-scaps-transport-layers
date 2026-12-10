from common import *
K=['Eg','chi','eps','Nc','Nv','mu_n','mu_p','ND','NA','Nt']
rows=[]
for s in DB['sets']:
    r={'id':s['id'],'mat':s['material']}
    for k in K: r[k]=s[k]
    r['n_missing']=sum(s[k] is None for k in K); r['copies']=len(s['also_in']); rows.append(r)
df=pd.DataFrame(rows)
pd.set_option('display.width',250)
print('== sets per material'); print(df.groupby('mat').size().to_dict())
print('== missing values (defaults imputed)'); print(df[df.n_missing>0][['id','n_missing']+[k for k in K if df[k].isna().any()]].to_string())
print('\n== spread per material (min..max, fold for doping/mobility/N)')
out=[]
for m,g in df.groupby('mat'):
    for k in K:
        v=g[k].dropna().astype(float)
        if len(v)==0: continue
        if k in ('Eg','chi','eps'): sp=f"{v.min():g}-{v.max():g} (range {v.max()-v.min():.2f})"
        else:
            pos=v[v>0]; fold=(pos.max()/pos.min()) if len(pos)>1 else 1
            sp=f"{v.min():.2g}-{v.max():.2g} (x{fold:.0e})"
        out.append((m,k,len(v),sp))
T=pd.DataFrame(out,columns=['mat','param','n','spread']); print(T.pivot(index='param',columns='mat',values='spread').to_string())
# key derived: band edge relevant to absorber: ETL chi; HTL VB
print('\n== key energetics'); 
for m,g in df.groupby('mat'):
    if m in ETL: print(m,'chi',sorted(g.chi.tolist()),'ND',sorted(g.ND.tolist()),'mu_n',sorted(g.mu_n.tolist()))
    else: print(m,'VB',sorted((g.chi+g.Eg).round(2).tolist()),'NA',sorted(g.NA.tolist()),'mu_p',sorted(g.mu_p.tolist()))
print('\n== exact duplicate parameter vectors (within material)')
for m,g in df.groupby('mat'):
    gg=g.fillna(-1); dup=gg[gg.duplicated(K,keep=False)]
    if len(dup): print(m, dup.groupby(K).id.apply(list).tolist())
df.to_csv('out_sets_table.csv',index=False)
