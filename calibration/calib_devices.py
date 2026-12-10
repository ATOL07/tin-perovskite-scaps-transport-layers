"""Calibration devices. Units: nm, eV, cm-3, cm2/Vs, cm3/s, cm2, cm-2.
Every value carries its source. 'FIT' = not measured, fitted against the device statistics.
'ASSUMED' = no primary measurement found yet; flagged in the paper and varied in sensitivity runs."""

SRC = {
 'Aktas23':   'Aktas et al., ACS Energy Lett. 8 (2023) 5170, doi 10.1021/acsenergylett.3c02098 (main text Fig. 1b/2d + SI)',
 'Aldamasy':  'Aldamasy et al., arXiv 2309.05481 (FASnI3 Hall/PL doping, C60/ICBA mobility, Ag:BCP and ITO work functions)',
 'Milot16':   'Milot et al., J. Phys. Chem. Lett. 7 (2016) 4178, doi 10.1021/acs.jpclett.6b02030',
 'Hakami25':  'J. Hakami, Results in Engineering 25 (2025) 104044, Tables 2-3 (C60 SCAPS set)',
 'Ye21':      'Ye et al., ACS Energy Lett. 6 (2021) 1480, doi 10.1021/acsenergylett.1c00342 (main + SI)',
 'Kumar14':   'Kumar et al., Adv. Mater. 26 (2014) 7122, doi 10.1002/adma.201401991 (Hall, 20% SnF2 CsSnI3)',
 'Hossain22': 'M. K. Hossain et al., ACS Omega 7 (2022) 43210, Tables 1-2 (PEDOT:PSS SCAPS set)',
}

# ---------------- FASnI3: ITO / MeO-2PACz / FASnI3 / C60 / BCP / Ag (Aktas 2023) ----------------
FASNI3_AKTAS = dict(
    name='FASnI3_Aktas2023',
    target=dict(Voc=0.594, Voc_sd=0.053, Jsc=13.2, Jsc_sd=3.0, FF=64.0, FF_sd=6.0, PCE=5.0, PCE_sd=0.8,
                champion=dict(Voc=0.637, Jsc=14.3, FF=64.0, PCE=5.8), n=32, src='Aktas23 Table S2 (FW scans)'),
    # back (left) = Ag/BCP side, front (right) = ITO/SAM side, light from the front
    v_on_right=True,          # p-i-n: hole contact (ITO/SAM) is the right/front contact
    front_S=(1e2, 1e7),       # SAM not simulated as a layer -> electron-blocking hole contact: Sn = 1e2 cm/s (ASSUMED), Sp = 1e7
    back_wf=3.95,   # Ag on BCP, Kelvin probe [Aldamasy]; 7 nm BCP not simulated as a layer (ASSUMED buffer)
    front_wf=5.30,  # ITO/MeO-2PACz: SAM level 5.3 eV [Aktas23 Fig 1b]; ASSUMED effective contact WF, varied 4.6-4.9 (above VBM 4.9 SCAPS fails; ohmic limit)
    stack=[
        dict(name='C60', d_nm=50, Eg=1.70, chi=4.50, eps=6.0, Nc=1e19, Nv=1e19, mu_n=1.6, mu_p=1.6,
             ND=1e18, NA=0, Nt=1e14,
             src=dict(d_nm='Aktas23 SI', Eg='Aktas23 Fig1b (4.5/6.2 eV)', chi='Aktas23 Fig1b',
                      mu_n='Aldamasy (1.6 cm2/Vs measured)', mu_p='ASSUMED = mu_n',
                      eps='Hakami25', Nc='Hakami25', Nv='Hakami25', ND='Hakami25', Nt='Hakami25')),
        dict(name='FASnI3', d_nm=300, Eg=1.40, chi=3.50, eps=8.2, Nc=1e18, Nv=1e18, mu_n=11.0, mu_p=11.0,
             ND=0, NA=1.5e17, Nt=1e15, Krad=2.3e-10, sigma=1e-15,
             src=dict(d_nm='Aktas23 text (~300 nm)', Eg='Aktas23 Fig1b (3.5/4.9 eV)', chi='Aktas23 Fig1b',
                      eps='ASSUMED (no measurement found)', Nc='ASSUMED', Nv='ASSUMED',
                      mu_n='Milot16 THz sum 22 cm2/Vs split equally (ASSUMED split)', mu_p='same',
                      NA='Aldamasy Hall+PL 1.5e17 cm-3', Krad='Milot16 k2', Nt='FIT')),
    ],
    interfaces={('C60', 'FASnI3'): dict(N=1e11, sigma=1e-15, Et=0.6)},   # N = FIT
    fit=dict(Nt_FASnI3=(1e14, 1e17), N_if=(1e9, 1e13), front_wf=(4.6, 4.9)),   # clamped to FASnI3 VBM (ohmic limit)
)

# ---------------- CsSnI3: ITO / PEDOT:PSS / CsSnI3 / ICBA / BCP / Ag (Ye 2021, pristine control) ----------------
CSSNI3_YE = dict(
    name='CsSnI3_Ye2021',
    target=dict(Voc=0.47, Jsc=18.09, FF=64.8, PCE=5.5, Jsc_IPCE=17.05, n=25,
                src='Ye21 Fig 4d champion of 25 pristine devices; distribution in Fig 4c (box plot only)'),
    v_on_right=True,          # p-i-n: hole contact (ITO/PEDOT) is the right/front contact
    back_wf=3.95,   # Ag on BCP, Kelvin probe [Aldamasy] (Ye21 SI Fig 15 gives bare Ag 4.2, which puts a 0.46 eV electron barrier on ICBA); BCP not simulated (ASSUMED buffer)
    front_wf=4.70,  # ITO [Ye21 SI Fig 15]
    stack=[
        dict(name='ICBA', d_nm=40, Eg=1.90, chi=3.74, eps=3.9, Nc=2.5e21, Nv=2.5e21, mu_n=0.0169, mu_p=0.0169,
             ND=1e17, NA=0, Nt=1e15,
             src=dict(d_nm='ASSUMED (not reported)', chi='Ye21 SI Fig 15 (LUMO -3.74 eV)', mu_n='Aldamasy (16.9e-3)',
                      Eg='ASSUMED - NEED SOURCE', eps='ASSUMED - NEED SOURCE', Nc='ASSUMED - NEED SOURCE',
                      Nv='ASSUMED - NEED SOURCE', ND='ASSUMED - NEED SOURCE', Nt='ASSUMED')),
        dict(name='CsSnI3', d_nm=500, Eg=1.31, chi=3.62, eps=29.0, Nc=1e18, Nv=1e18, mu_n=5.60, mu_p=2.40,
             ND=0, NA=1e17, Nt=3.9e15, sigma=1e-15,
             src=dict(d_nm='FIT 400-600 (not reported)', Eg='Ye21', chi='Ye21 SI Note 3 (UPS + Eg)',
                      eps='Ye21 SI Note 5 (measured ~29)', mu_n='Ye21 SCLC', mu_p='Ye21 SCLC',
                      NA='Kumar14 Hall, 20% SnF2 (>1e17), FIT 1e16-1e18', Nt='Ye21 SCLC trap density (start), FIT',
                      Nc='ASSUMED', Nv='ASSUMED')),
        dict(name='PEDOT-PSS', d_nm=40, Eg=1.6, chi=3.4, eps=3.0, Nc=2.2e18, Nv=1.8e19, mu_n=4.5e-2, mu_p=4.5e-2,
             ND=0, NA=1e18, Nt=1e15,
             src=dict(d_nm='ASSUMED (not reported)', all='Hossain22 PEDOT:PSS set; VB 5.0 eV agrees with Ye21 (-5.0 eV)')),
    ],
    interfaces={('ICBA', 'CsSnI3'): dict(N=1e11, sigma=1e-15, Et=0.6)},
    fit=dict(Nt_CsSnI3=(1e14, 1e17), NA_CsSnI3=(1e16, 1e18), d_CsSnI3=(400, 600), N_if=(1e9, 1e13)),
)

SRC.update({
 'Noel14': 'Noel et al., Energy Environ. Sci. 7 (2014) 3061, doi 10.1039/c4ee01076k (author PDF www-herz.physics.ox.ac.uk/publications/Noel14a.pdf)',
 'Koh15':  'Koh et al., J. Mater. Chem. A 3 (2015) 14996, doi 10.1039/c5ta00190k (energy diagram: TiO2 4.0/7.2, FTO 4.9, spiro 5.2, Au 5.1 eV)',
 'Tao19':  'Tao et al. 2019 (UPS/IPES ionisation energy and electron affinity of Sn perovskites) - full citation in absorber_params.md',
})

# ---------------- MASnI3: FTO / c-TiO2 / mp-TiO2+MASnI3 / spiro-OMeTAD / Au (Noel 2014, n-i-p) ----------------
# 1-D limitation: MASnI3 infiltrates a 400 nm mesoporous TiO2 scaffold (no capping layer, Noel Fig 3d).
# SCAPS sees a planar 400 nm absorber, so the interpenetrated electron collection is NOT represented.
MASNI3_NOEL = dict(
    name='MASnI3_Noel2014',
    target=dict(Voc=0.88, Jsc=16.8, FF=42.0, PCE=6.4,
                src='Noel14 champion (batch spread "broad", no statistics) -> +/-10 % band'),
    v_on_right=False,         # n-i-p: hole contact (Au) is the left/back contact (template default)
    back_wf=5.10,   # Au [Koh15 diagram]
    front_wf=4.00,  # FTO 4.9 [Koh15] would put a 0.9 eV electron barrier on c-TiO2 (no tunnelling in SCAPS); FTO/c-TiO2 is ohmic in practice -> TiO2 CB (ASSUMED ohmic)
    stack=[
        dict(name='Spiro', d_nm=600, Eg=3.0, chi=2.2, eps=3.0, Nc=2.2e18, Nv=1.8e19, mu_n=2e-4, mu_p=2e-4,
             ND=0, NA=1e18, Nt=1e15,
             src=dict(d_nm='Noel14 Fig 3d caption (600 nm)', chi='Koh15 HOMO 5.2 eV - Eg', Eg='ASSUMED - NEED SOURCE',
                      eps='ASSUMED - NEED SOURCE', Nc='ASSUMED - NEED SOURCE', Nv='ASSUMED - NEED SOURCE',
                      mu_p='ASSUMED - NEED SOURCE (H-TFSI doped)', NA='ASSUMED (10 mM H-TFSI doped, Noel14)')),
        dict(name='MASnI3', d_nm=400, Eg=1.23, chi=4.07, eps=8.2, Nc=1e18, Nv=1e18, mu_n=1.42, mu_p=0.18,
             ND=0, NA=5.8e18, Nt=1e15, Krad=1.4e-9, sigma=1e-15,
             src=dict(d_nm='Noel14 mp-TiO2 400 nm, fully infiltrated', Eg='Noel14 PDS/Tauc 1.23 eV',
                      chi='Tao19 EA 4.07 eV (alt. IE 5.39 - Eg 1.23 = 4.16)', eps='ASSUMED (no measurement found)',
                      Nc='ASSUMED', Nv='ASSUMED',
                      mu_n='Noel14 THz phi*mu 1.6 cm2/Vs split with mu_e ~ 8 mu_h (DERIVED)', mu_p='same',
                      NA='Noel14 THz p0 5.8e18', Krad='Noel14 bimolecular 1.4e-9', Nt='FIT (Noel14 L ~30 nm)')),
        dict(name='c-TiO2', d_nm=50, Eg=3.2, chi=4.0, eps=9.0, Nc=2.2e18, Nv=1.8e19, mu_n=20.0, mu_p=10.0,
             ND=1e18, NA=0, Nt=1e15,
             src=dict(d_nm='Noel14 Fig 3d caption 50 nm (Methods says 100 nm)', Eg='Koh15 4.0/7.2 eV', chi='Koh15',
                      eps='ASSUMED - NEED SOURCE', Nc='ASSUMED - NEED SOURCE', Nv='ASSUMED - NEED SOURCE',
                      mu_n='ASSUMED - NEED SOURCE', ND='ASSUMED - NEED SOURCE')),
    ],
    interfaces={('MASnI3', 'c-TiO2'): dict(N=1e11, sigma=1e-15, Et=0.6)},
    fit=dict(chi_MASnI3=(4.07, 4.16), Nt_MASnI3=(1e14, 1e17), N_if=(1e10, 1e12), Rs=(2, 10)),
)

SRC.update({'Fujihara17': 'Fujihara, Terakawa, Matsushima, Qin, Yahiro, Adachi, J. Mater. Chem. C 5 (2017), doi 10.1039/c6tc05069g (main + ESI)'})

# ---------------- MASnI3 (planar): ITO / PEDOT:PSS / MASnI3 / C60 / BCP / Ag (Fujihara 2017, LT-Mix) ----------------
MASNI3_FUJIHARA = dict(
    name='MASnI3_Fujihara2017',
    target=dict(Voc=0.45, Voc_sd=0.01, Jsc=11.82, Jsc_sd=1.20, FF=40.0, FF_sd=3.0, PCE=2.14, PCE_sd=0.35, n=20,
                src='Fujihara17 Table 2 / ESI Table S2, LT-Mix, 20 cells, 1.8x1.8 mm2 mask'),
    v_on_right=True,          # p-i-n: hole contact (ITO/PEDOT) is the right/front contact
    back_wf=3.95,   # Ag on BCP [Aldamasy]; 10 nm BCP not simulated (same treatment as Aktas FASnI3) -> clamped to C60 LUMO
    front_wf=4.70,  # ITO (same value as Ye21; Aldamasy 4.74)
    stack=[
        dict(name='C60', d_nm=30, Eg=1.70, chi=4.50, eps=6.0, Nc=1e19, Nv=1e19, mu_n=1.6, mu_p=1.6,
             ND=1e18, NA=0, Nt=1e14,
             src=dict(d_nm='Fujihara17 Methods (30 nm)', all_else='same C60 set as FASNI3_AKTAS (Aktas23/Aldamasy/Hakami25)')),
        dict(name='MASnI3', d_nm=126, Eg=1.23, chi=4.07, eps=8.2, Nc=1e18, Nv=1e18, mu_n=1.42, mu_p=0.18,
             ND=0, NA=1e17, Nt=1e15, Krad=1.4e-9, sigma=1e-15,
             src=dict(d_nm='Fujihara17 Table 1 / ESI Table S1 (LT-Mix 126 nm)', Eg='Noel14 1.23 eV (Fujihara IPCE edge ~1000 nm agrees)',
                      chi='Tao19 EA 4.07 (alt. IE 5.39 - Eg = 4.16)', eps='ASSUMED', Nc='ASSUMED', Nv='ASSUMED',
                      mu_n='Noel14 THz (DERIVED split)', mu_p='same', Krad='Noel14 1.4e-9',
                      NA='FIT (precursor MAI:SnI2:SnF2 = 1.0:0.8:0.2; Noel14 p0 5.8e18 was without SnF2)', Nt='FIT')),
        dict(name='PEDOT-PSS', d_nm=40, Eg=1.6, chi=3.4, eps=3.0, Nc=2.2e18, Nv=1.8e19, mu_n=4.5e-2, mu_p=4.5e-2,
             ND=0, NA=1e18, Nt=1e15,
             src=dict(d_nm='ASSUMED (AI 4083, 3000 rpm; thickness not reported)', all='Hossain22 PEDOT:PSS set (same as CSSNI3_YE)')),
    ],
    interfaces={('C60', 'MASnI3'): dict(N=1e11, sigma=1e-15, Et=0.6)},
)

DEVICES = {'FA': FASNI3_AKTAS, 'CS': CSSNI3_YE, 'MA': MASNI3_NOEL, 'MF': MASNI3_FUJIHARA}
