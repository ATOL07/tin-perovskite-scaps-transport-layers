from ranking import *
TOL=0.2
def matched(Bdf, Vdf, ab, ref_etl_only):
    if ref_etl_only:
        Bdf=Bdf[Bdf.etl_set.isin(REF.values())]; Vdf=Vdf[Vdf.etl_set.isin(REF.values())]
    sets=sets_by_material(Bdf[Bdf.absorber==ab])
    sb,MB=scenario_tables(Bdf,ab,sets); sv,MV=scenario_tables(Vdf,ab,sets)
    keep=~(np.isnan(MB).any(1)|np.isnan(MV).any(1)); MB,MV=MB[keep],MV[keep]
    tau=tau_rows(MV,MB)
    WB=winners(MB,TOL); WV=winners(MV,TOL)
    pres=(WB&WV).any(1)
    strict=(MB.argmax(1)==MV.argmax(1))
    taur=tau_rows(np.round(MV/TOL)*TOL,np.round(MB/TOL)*TOL)
    reg=MV.max(1)-MV[np.arange(len(MV)),MB.argmax(1)]
    return dict(n=int(keep.sum()), tau_med=np.median(tau), tau_r02=np.nanmedian(taur), tau_p10=np.percentile(tau,10), preserved=pres.mean(), strict_same=strict.mean(),
                regret_med=np.median(reg), P_regret02=np.mean(reg>0.2), P_regret05=np.mean(reg>0.5), dPCE_med=np.median(MV-MB))
B=baseline()
rows=[]
# set choice itself: scenario vs reference scenario
for ab in ABS:
    r,sc,M,tau,wt=analyse(B,ab)
    ref=r['ref'].values; Wr=winners(ref[None,:],TOL)[0]; W=winners(M,TOL)
    taur=tau_rows(np.round(M/TOL)*TOL,np.tile(np.round(ref/TOL)*TOL,(len(M),1)))
    reg=M.max(1)-M[:,ref.argmax()]
    rows.append(dict(factor='Literature set choice (vs reference sets)',absorber=ab,n=len(M),tau_med=np.median(tau),tau_r02=np.nanmedian(taur),tau_p10=np.percentile(tau,10),
                     preserved=(W&Wr).any(1).mean(),strict_same=(M.argmax(1)==ref.argmax()).mean(),regret_med=np.median(reg),P_regret02=np.mean(reg>0.2),P_regret05=np.mean(reg>0.5),dPCE_med=np.nan))
full={'Contacts: measured WFs (3.95/4.70 eV) vs ohmic':'stageD_contacts_wf.csv','Thickness fixed 40/30 nm vs optimum':'stageE_thick_40_30.csv',
      'Absorber: alternative calibrated Nt':'stageF_absorber_alt.csv','Fullerene ND uniform 1e16':'stageG_ND_1e+16.csv','Fullerene ND uniform 1e18':'stageG_ND_1e+18.csv'}
refonly={'HTL/absorber interface defects 1e10 cm-2':'stageI_NifHTL_1e+10.csv','HTL/absorber interface defects 1e12 cm-2':'stageI_NifHTL_1e+12.csv',
         'HTL parasitic absorption removed':'R1b_htl_transparent.csv','Optical factor T_opt 0.85':'R2_Topt_0.85.csv','Optical factor T_opt 1.0':'R2_Topt_1.0.csv',
         'Series resistance 0':'R3_Rs0.csv','ETL/absorber N_if x0.1':'R4_Nif_x0.1.csv','ETL/absorber N_if x10':'R4_Nif_x10.0.csv',
         'Absorber thickness x0.67':'R5_absd_x0.67.csv','Absorber thickness x1.5':'R5_absd_x1.5.csv'}
for name,f in list(full.items())+list(refonly.items()):
    V=load(f)
    for ab in ABS:
        r=matched(B,V,ab,f in refonly.values()); r.update(factor=name,absorber=ab); rows.append(r)
# numerics
R7=load('R7_numerics_dV0002.csv'); m=R7.merge(B,on=KEY+['d_etl','d_htl'],suffixes=('','_B'))
rows.append(dict(factor='Numerics: IV step 0.002 V (43 points)',absorber='all',n=len(m),tau_med=1.0,tau_r02=1.0,tau_p10=1.0,preserved=1.0,strict_same=1.0,regret_med=0,P_regret02=0,P_regret05=0,dPCE_med=(m.PCE-m.PCE_B).abs().max()))
T=pd.DataFrame(rows)[['factor','absorber','n','tau_med','tau_r02','tau_p10','preserved','strict_same','regret_med','P_regret02','P_regret05','dPCE_med']]
T.to_csv('out_budget.csv',index=False)
pd.set_option('display.width',220)
P=T.pivot_table(index='factor',columns='absorber',values=['tau_med','tau_r02','P_regret02','P_regret05'],sort=False).round(2)
print(P.to_string())
print(T.round(3).to_string(index=False))
