import os
from common import D
import pandas as pd, numpy as np, itertools
pd.set_option('display.width',220)
EXP={'ICBA/PEDOT-PSS':0.94,'ICBA/NiO':0.80,'PCBM/PEDOT-PSS':0.60}
H=pd.read_csv(os.path.join(D, 'jiang_ND_contacts.csv')); H=H[(H.ok==True)&(H.Voc<1.39-0.25)]
H['pair']=H.ETL+'/'+H.HTL
print('== Jiang 2020 (Voc, V): exp ICBA/PEDOT 0.94 > ICBA/NiO 0.80 > PCBM/PEDOT 0.60')
rows=[]
for (ct,nd),G in H.groupby(['contact','ND']):
    ic_p=G[G.pair=='ICBA/PEDOT-PSS']; ic_n=G[G.pair=='ICBA/NiO']; pc_p=G[G.pair=='PCBM/PEDOT-PSS']
    n=order=0; err=[]
    for a,b,c in itertools.product(ic_p.itertuples(),ic_n.itertuples(),pc_p.itertuples()):
        if a.htl_set!=c.htl_set: continue          # same PEDOT set for the two PEDOT devices
        n+=1; order+= int(a.Voc>b.Voc>c.Voc)
        err.append(np.sqrt(((a.Voc-0.94)**2+(b.Voc-0.80)**2+(c.Voc-0.60)**2)/3))
    rows.append(dict(contact=ct,ND=nd,combos=n,order_ok=order,frac=order/n if n else np.nan,rmse_med=np.median(err),rmse_min=np.min(err),
                     ICBA_PEDOT=ic_p.Voc.median(),ICBA_NiO=ic_n.Voc.median(),PCBM_PEDOT_med=pc_p.Voc.median(),gap_ICBA_PCBM=ic_p.Voc.median()-pc_p.Voc.median()))
print(pd.DataFrame(rows).round(3).to_string(index=False))
J=pd.read_csv(os.path.join(D, 'stageJ_nplus.csv')); J2=pd.read_csv(os.path.join(D, 'stageJ2_nplus_interface.csv')); J2=J2[J2.ok==True]
print('\n== J (slice at Ag side), wf:'); print(J[J.contact=='wf'].pivot_table(index=['ETL','HTL'],columns=['np_d_nm','np_ND'],values='Voc').round(3).to_string())
print('\n== J2 (slice at perovskite side) wf, Voc:'); print(J2[J2.contact=='wf'].pivot_table(index=['ETL','HTL'],columns=['np_d_nm','np_ND'],values='Voc').round(3).to_string())
print('\n== J2 wf, FF:'); print(J2[J2.contact=='wf'].pivot_table(index=['ETL','HTL'],columns=['np_d_nm','np_ND'],values='FF').round(1).to_string())
print('\n== J2 flatband, Voc:'); print(J2[J2.contact=='flatband'].pivot_table(index=['ETL','HTL'],columns=['np_d_nm','np_ND'],values='Voc').round(3).to_string())
