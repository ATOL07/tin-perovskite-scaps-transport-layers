from common import *
import glob
print('== failure rate per file/absorber')
for f in sorted(glob.glob(os.path.join(D, '*.csv'))):
    d=pd.read_csv(f)
    if 'ok' not in d or 'absorber' not in d: continue
    g=d.groupby('absorber').ok.apply(lambda s: f"{(s!=True).sum()}/{len(s)}")
    print(f"{os.path.basename(f):30s}", g.to_dict())
B=baseline(False); Ball=pd.read_csv(os.path.join(D, 'stageB_factorial.csv'))
print('\n== baseline B failures by set (systematic?)')
F=Ball[Ball.ok!=True]
print(F.groupby(['absorber','htl_set']).size().to_string())
print(F.groupby(['absorber','etl_set']).size().to_string())
r=pd.read_csv(os.path.join(D, 'stageB_retry_wf005.csv')); print('\nrescued with wf_margin:', r[r.ok==True][KEY].values.tolist())
print('\n== dead / S-shaped devices in baseline (ok runs)')
Bb=baseline()
dead=Bb[(Bb.Jsc<1)|(Bb.FF<25)]
print(len(dead),'of',len(Bb)); print(dead[KEY+['Voc','Jsc','FF','PCE']].to_string())
print('\n== repeatability')
P=load('stageB_repeat.csv'); m=P.merge(Bb,on=KEY+['d_etl','d_htl'],suffixes=('','_B'))
print('n',len(m),'max|dPCE|',(m.PCE-m.PCE_B).abs().max())
R7=load('R7_numerics_dV0002.csv'); m=R7.merge(Bb,on=KEY+['d_etl','d_htl'],suffixes=('','_B'))
print('R7 n',len(m),'max|dPCE|',round((m.PCE-m.PCE_B).abs().max(),4),'max|dVoc|',round((m.Voc-m.Voc_B).abs().max(),5))
print('\n== PCE distribution baseline'); print(Bb.groupby('absorber').PCE.describe().round(2))
