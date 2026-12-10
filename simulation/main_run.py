# Main study runner (executed by cell 2 of main_study.ipynb after cal_setup.py). Resumable.
import json, csv, os, time, itertools, copy
MS_DIR = r'D:\Scaps3311\main_study'
CFG = json.load(open(os.path.join(MS_DIR, 'main_config.json'), encoding='utf-8'))
DB  = json.load(open(r'D:\Scaps3311\database\tl_sets.json', encoding='utf-8'))
CAL = json.load(open(r'D:\Scaps3311\calibration\calibrated_absorbers.json', encoding='utf-8'))
SETS = {s['id']: s for s in DB['sets']}
KEYS = ('Eg', 'chi', 'eps', 'Nc', 'Nv', 'mu_n', 'mu_p', 'ND', 'NA', 'Nt')
ABS_NAMES = ('FASnI3', 'CsSnI3', 'MASnI3')

def layer_from_set(sid, d_nm):
    s = SETS[sid]; L = dict(name=s['material'], d_nm=d_nm)
    for k in KEYS:
        v = s[k]
        L[k] = CFG['defaults'][k] if v is None else v
    return L

def sets_of(material):
    return [sid for sid, s in SETS.items() if s['material'] == material]

def device(abs_key, etl_sid, htl_sid, d_etl, d_htl, contact=None, abs_over=None, etl_over=None, nif_htl=None, htl_over=None, nplus=None,
           T_opt=None, Rs=None, nif_mult=1.0, etl2=None):
    contact = contact or CFG['contacts']
    cal = CAL['devices'][CFG['absorbers'][abs_key]]
    A = next({k: v for k, v in L.items() if k != 'src'} for L in cal['stack'] if L['name'] in ABS_NAMES)
    if abs_over: A = dict(A, **abs_over)
    E = layer_from_set(etl_sid, d_etl); H = layer_from_set(htl_sid, d_htl)
    if etl_over: E.update(etl_over)
    if htl_over: H.update(htl_over)
    if htl_over and 'VB' in htl_over: H['chi'] = htl_over['VB'] - H['Eg']; H.pop('VB')
    Nplus = None
    if nplus:   # thin, heavily doped fullerene slice next to the Ag/BCP contact; bulk ETL keeps its own ND
        Nplus = dict(E, name=E['name'] + '-np', d_nm=nplus['d_nm'], ND=nplus['ND'])
        E = dict(E, d_nm=E['d_nm'] - nplus['d_nm'])
    if contact == 'flatband':
        # SCAPS ignores the 'flatband : 1' flag when a settings file is loaded by script (tested 30 Nov 2026),
        # so ohmic contacts are imposed explicitly: Phi_m = equilibrium Fermi level of the adjacent layer.
        import math
        kT = 0.025852
        Eb = Nplus if (Nplus and not (nplus or {}).get('side') == 'absorber') else E
        nd = max(Eb['ND'] - Eb['NA'], 1e10); na = max(H['NA'] - H['ND'], 1e10)
        back_wf  = Eb['chi'] + kT * math.log(Eb['Nc'] / nd)            # n-type ETL: EF below CB
        front_wf = H['chi'] + H['Eg'] - kT * math.log(H['Nv'] / na)    # p-type HTL: EF above VB
        if CFG.get('wf_margin'):   # keep Phi_m at least wf_margin eV inside the gap (degenerate sets, e.g. NA ~ Nv)
            back_wf = max(back_wf, E['chi'] + CFG['wf_margin']); front_wf = min(front_wf, H['chi'] + H['Eg'] - CFG['wf_margin'])
    else:
        back_wf, front_wf = 3.95, 4.70                                  # Ag:BCP / ITO (clamped to band edges in simulate)
    if Nplus and nplus.get('side') == 'absorber':   # doped slice at the fullerene/perovskite interface
        etl_layers = [E, Nplus]
    else:
        etl_layers = ([Nplus] if Nplus else []) + [E]
    if etl2:   # second ETL between the first ETL and the absorber (e.g. PCBM/C60 bilayer: C60 at Ag, PCBM at perovskite)
        E2 = layer_from_set(etl2[0], etl2[1])
        if etl2[2:] and etl2[2]: E2.update(etl2[2])
        if E2['name'] == E['name']: E2['name'] += '-2'
        etl_layers = etl_layers + [E2]
    Eadj = etl_layers[-1]
    return dict(name=f'{abs_key}|{etl_sid}|{htl_sid}', stack=etl_layers + [A, H],
                interfaces=dict([((Eadj['name'], A['name']), dict(N=cal['N_if'] * nif_mult, sigma=1e-15, Et=0.6))] +
                               ([((A['name'], H['name']), dict(N=nif_htl, sigma=1e-15, Et=0.6))] if nif_htl else [])),
                back_wf=back_wf, front_wf=front_wf, flatband=(False, False), v_on_right=True,
                T_opt=cal['T_opt'] if T_opt is None else T_opt, Rs=cal['Rs_ohm_cm2'] if Rs is None else Rs)

FIELDS = ['stage', 'absorber', 'ETL', 'HTL', 'etl_set', 'htl_set', 'd_etl', 'd_htl', 'Voc', 'Jsc', 'FF', 'PCE', 'ok', 'seconds']
def run_points(points, csv_name, stage):
    path = os.path.join(MS_DIR, 'results', csv_name)
    done = set()
    if os.path.exists(path):
        for r in csv.DictReader(open(path, encoding='utf-8')):
            done.add((r['absorber'], r['etl_set'], r['htl_set'], r['d_etl'], r['d_htl']))
    todo = [p for p in points if (p[0], p[1], p[2], str(p[3]), str(p[4])) not in done]
    print(f'{stage}: {len(points)} points, {len(points) - len(todo)} done, {len(todo)} to run')
    new = not os.path.exists(path)
    fh = open(path, 'a', newline='', encoding='utf-8'); w = csv.DictWriter(fh, fieldnames=FIELDS)
    if new: w.writeheader()
    t0 = time.time(); fails = 0
    for i, (ab, es, hs, de, dh) in enumerate(todo, 1):
        t1 = time.time(); r = simulate(device(ab, es, hs, de, dh))
        row = dict(stage=stage, absorber=ab, ETL=SETS[es]['material'], HTL=SETS[hs]['material'], etl_set=es, htl_set=hs,
                   d_etl=de, d_htl=dh, ok=r is not None, seconds=round(time.time() - t1, 1))
        if r: row.update(Voc=round(r[0], 5), Jsc=round(r[1], 4), FF=round(r[2], 3), PCE=round(r[3], 4))
        else: fails += 1
        w.writerow(row); fh.flush()
        if i % 20 == 0 or i == len(todo):
            left = (len(todo) - i) * (time.time() - t0) / i
            print(f'  {i}/{len(todo)} done, {fails} failed, about {left/60:.0f} min left')
    fh.close()
    return path

ref = CFG['reference_sets']
pairs = [(e, h) for e in CFG['ETL'] for h in CFG['HTL']]

if CFG['run'].get('smoke'):
    pts = [('FA', ref['C60'], ref['PEDOT-PSS'], 40, 30), ('FA', ref['PCBM'], ref['NiO'], 40, 30),
           ('CS', ref['ICBA'], ref['PEDOT-PSS'], 40, 30), ('MA', ref['C60'], ref['PEDOT-PSS'], 30, 40)]
    p = run_points(pts, 'smoke.csv', 'smoke')
    for r in csv.DictReader(open(p, encoding='utf-8')): print('  ', r['absorber'], r['ETL'], r['HTL'], r['Voc'], r['Jsc'], r['FF'], r['PCE'], r['ok'])

if CFG['run'].get('diag'):
    D = [('FA', ref['C60'], ref['PEDOT-PSS'], 'flatband'), ('FA', ref['C60'], ref['PEDOT-PSS'], 'wf'),
         ('FA', 'ETL_C60_Calib-Aktas23', ref['PEDOT-PSS'], 'flatband'), ('FA', 'ETL_C60_Calib-Aktas23', ref['PEDOT-PSS'], 'wf'),
         ('CS', ref['ICBA'], ref['PEDOT-PSS'], 'flatband'), ('CS', ref['ICBA'], ref['PEDOT-PSS'], 'wf')]
    for i, (ab, es, hs, ct) in enumerate(D, 1):
        t1 = time.time(); r = simulate(device(ab, es, hs, 40, 30, ct), keep=f'diag{i}')
        print(f'diag{i} {ab} {SETS[es]["paper"]:<14} {SETS[hs]["material"]:<10} {ct:<8} ->',
              None if r is None else tuple(round(x, 3) for x in r), f'({time.time()-t1:.0f} s)')

if CFG['run'].get('A'):
    pts = [(ab, ref[e], ref[h], de, dh) for ab in CFG['absorbers_to_run'] for e, h in pairs
           for de in CFG['thickness_grid']['ETL'] for dh in CFG['thickness_grid']['HTL']]
    p = run_points(pts, 'stageA_thickness.csv', 'A')
    best = {}
    for r in csv.DictReader(open(p, encoding='utf-8')):
        if r['ok'] != 'True': continue
        k = f"{r['absorber']}|{r['ETL']}|{r['HTL']}"
        if k not in best or float(r['PCE']) > best[k]['PCE']:
            best[k] = dict(d_etl=int(r['d_etl']), d_htl=int(r['d_htl']), PCE=float(r['PCE']))
    json.dump(best, open(os.path.join(MS_DIR, 'results', 'stageA_best.json'), 'w'), indent=1)
    print('Stage A best thicknesses saved:', len(best), 'pairs')

if CFG['run'].get('B'):
    best = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))
    pts = []
    for ab in CFG['absorbers_to_run']:
        for e, h in pairs:
            b = best[f'{ab}|{e}|{h}']
            pts += [(ab, es, hs, b['d_etl'], b['d_htl']) for es in sets_of(e) for hs in sets_of(h)]
    run_points(pts, 'stageB_factorial.csv', 'B')

if CFG['run'].get('retry'):
    # Re-run Stage-B failures with a finer IV step and a longer timeout (same physics, numerics only)
    rows = list(csv.DictReader(open(os.path.join(MS_DIR, 'results', 'stageB_factorial.csv'), encoding='utf-8')))
    pts = [(r['absorber'], r['etl_set'], r['htl_set'], int(r['d_etl']), int(r['d_htl'])) for r in rows if r['ok'] != 'True']
    _old = (IV_INCREMENT_V, IV_POINTS, runner.timeout)
    CFG['wf_margin'] = 0.05; runner.timeout = 120      # numerical regularisation only for the failed points
    try:
        run_points(pts, 'stageB_retry_wf005.csv', 'B-retry')
    finally:
        IV_INCREMENT_V, IV_POINTS, runner.timeout = _old; CFG.pop('wf_margin', None)

if CFG['run'].get('repeat'):
    # Quality control: re-run a fixed random 5 % of successful Stage-B points with the normal settings
    import random
    rows = [r for r in csv.DictReader(open(os.path.join(MS_DIR, 'results', 'stageB_factorial.csv'), encoding='utf-8')) if r['ok'] == 'True']
    random.seed(20261130); pick = random.sample(rows, 43)
    pts = [(r['absorber'], r['etl_set'], r['htl_set'], int(r['d_etl']), int(r['d_htl'])) for r in pick]
    run_points(pts, 'stageB_repeat.csv', 'B-repeat')

if CFG['run'].get('jiang'):
    # External check: Jiang et al. Nat. Commun. 11 (2020) 1245 on PEA0.15FA0.85SnI3 (measured Eg 1.39, CBM -3.69 eV).
    # Calibrated FASnI3 deck with Jiang's measured band edges; all literature sets of the three tested pairs.
    over = dict(chi=3.69, Eg=1.39)
    best = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))
    path = os.path.join(MS_DIR, 'results', 'jiang_check.csv'); new = not os.path.exists(path)
    done = set()
    if not new:
        for r in csv.DictReader(open(path, encoding='utf-8')): done.add((r['etl_set'], r['htl_set']))
    fh = open(path, 'a', newline='', encoding='utf-8'); w = csv.DictWriter(fh, fieldnames=FIELDS)
    if new: w.writeheader()
    for e, h in [('ICBA', 'PEDOT-PSS'), ('PCBM', 'PEDOT-PSS'), ('ICBA', 'NiO')]:
        b = best[f'FA|{e}|{h}']
        for es in sets_of(e):
            for hs in sets_of(h):
                if (es, hs) in done: continue
                t1 = time.time(); r = simulate(device('FA', es, hs, b['d_etl'], b['d_htl'], abs_over=over))
                row = dict(stage='jiang', absorber='FA-Jiang', ETL=e, HTL=h, etl_set=es, htl_set=hs, d_etl=b['d_etl'], d_htl=b['d_htl'],
                           ok=r is not None, seconds=round(time.time() - t1, 1))
                if r: row.update(Voc=round(r[0], 5), Jsc=round(r[1], 4), FF=round(r[2], 3), PCE=round(r[3], 4))
                w.writerow(row); fh.flush()
                print(f'  {e}/{h} {SETS[es]["paper"]}/{SETS[hs]["paper"]}:', None if r is None else round(r[3], 2))
    fh.close()

if CFG['run'].get('nd_test'):
    # Mechanism test: is the simulated Voc set by the fullerene donor density ND rather than by its LUMO?
    over = dict(chi=3.69, Eg=1.39); best = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))
    path = os.path.join(MS_DIR, 'results', 'nd_test.csv'); fh = open(path, 'w', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=['ETL', 'ND', 'Voc', 'Jsc', 'FF', 'PCE']); w.writeheader()
    for e, sid in [('PCBM', ref['PCBM']), ('ICBA', ref['ICBA'])]:
        b = best[f'FA|{e}|PEDOT-PSS']
        for nd in [1e17, 1e18, 1e19, 1e20]:
            r = simulate(device('FA', sid, ref['PEDOT-PSS'], b['d_etl'], b['d_htl'], abs_over=over, etl_over=dict(ND=nd)))
            row = dict(ETL=e, ND=nd, **({} if r is None else dict(Voc=round(r[0], 4), Jsc=round(r[1], 3), FF=round(r[2], 2), PCE=round(r[3], 3))))
            w.writerow(row); fh.flush(); print('  ', row)
    fh.close()

if CFG['run'].get('C'):
    # Stage C: fullerene donor density ND as an explicit factor. Every ETL set x ND level, with the reference HTL set
    # of each HTL material; plus ICBA Eg variants (Eg is assumed for ICBA). Stage-A thicknesses.
    best = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))
    path = os.path.join(MS_DIR, 'results', 'stageC_ND.csv'); new = not os.path.exists(path)
    F = ['absorber', 'ETL', 'HTL', 'etl_set', 'htl_set', 'variant', 'ND', 'd_etl', 'd_htl', 'Voc', 'Jsc', 'FF', 'PCE', 'ok', 'seconds']
    done = set()
    if not new:
        for r in csv.DictReader(open(path, encoding='utf-8')): done.add((r['absorber'], r['etl_set'], r['htl_set'], r['variant'], r['ND']))
    pts = []
    for ab in CFG['absorbers_to_run']:
        for e in CFG['ETL']:
            variants = [('set', {})] + ([('Eg1.7', dict(Eg=1.7)), ('Eg2.2', dict(Eg=2.2))] if e == 'ICBA' else [])
            for es in sets_of(e):
                for h in CFG['HTL']:
                    for vname, vo in variants:
                        for nd in CFG['ND_levels']:
                            pts.append((ab, e, h, es, ref[h], vname, vo, nd))
    todo = [p for p in pts if (p[0], p[3], p[4], p[5], repr(float(p[7]))) not in done]
    print(f'C: {len(pts)} points, {len(pts) - len(todo)} done, {len(todo)} to run')
    fh = open(path, 'a', newline='', encoding='utf-8'); w = csv.DictWriter(fh, fieldnames=F)
    if new: w.writeheader()
    t0 = time.time(); fails = 0
    try:
        for i, (ab, e, h, es, hs, vname, vo, nd) in enumerate(todo, 1):
            b = best[f'{ab}|{e}|{h}']; t1 = time.time()
            r = simulate(device(ab, es, hs, b['d_etl'], b['d_htl'], etl_over=dict(vo, ND=float(nd))))
            row = dict(absorber=ab, ETL=e, HTL=h, etl_set=es, htl_set=hs, variant=vname, ND=repr(float(nd)), d_etl=b['d_etl'], d_htl=b['d_htl'],
                       ok=r is not None, seconds=round(time.time() - t1, 1))
            if r: row.update(Voc=round(r[0], 5), Jsc=round(r[1], 4), FF=round(r[2], 3), PCE=round(r[3], 4))
            else: fails += 1
            w.writerow(row); fh.flush()
            if i % 20 == 0 or i == len(todo):
                print(f'  {i}/{len(todo)} done, {fails} failed, about {(len(todo) - i) * (time.time() - t0) / i / 60:.0f} min left')
    finally:
        fh.close()

if CFG['run'].get('nd_check'):
    # Re-check the possibly non-monotonic PCBM point (Jiang absorber, PEDOT ref)
    over = dict(chi=3.69, Eg=1.39); best = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))
    b = best['FA|PCBM|PEDOT-PSS']
    for nd in [1e17, 2e17, 2.93e17, 5e17, 1e18]:
        r = simulate(device('FA', ref['PCBM'], ref['PEDOT-PSS'], b['d_etl'], b['d_htl'], abs_over=over, etl_over=dict(ND=nd)))
        print('  PCBM ND', nd, None if r is None else tuple(round(x, 4) for x in r))

def run_B_variant(csv_name, stage, contact=None, thick=None, abs_over_map=None, etl_over=None, nif_htl=None, etl_only_ref_htl=False, only_ref_etl=False, dev_kw=None):
    """Full Stage-B factorial (all ETL x HTL sets) under one changed assumption. Resumable."""
    best = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))
    path = os.path.join(MS_DIR, 'results', csv_name); new = not os.path.exists(path)
    done = set()
    if not new:
        for r in csv.DictReader(open(path, encoding='utf-8')): done.add((r['absorber'], r['etl_set'], r['htl_set']))
    pts = []
    for ab in CFG['absorbers_to_run']:
        for e, h in pairs:
            b = best[f'{ab}|{e}|{h}']; de, dh = thick if thick else (b['d_etl'], b['d_htl'])
            E_ = [ref[e]] if only_ref_etl else sets_of(e)
            pts += [(ab, es, hs, de, dh) for es in E_ for hs in sets_of(h) if (ab, es, hs) not in done]
    print(f'{stage}: {len(pts)} points to run')
    fh = open(path, 'a', newline='', encoding='utf-8'); w = csv.DictWriter(fh, fieldnames=FIELDS)
    if new: w.writeheader()
    t0 = time.time(); fails = 0
    try:
        for i, (ab, es, hs, de, dh) in enumerate(pts, 1):
            t1 = time.time()
            r = simulate(device(ab, es, hs, de, dh, contact=contact, abs_over=(abs_over_map or {}).get(ab), etl_over=etl_over, nif_htl=nif_htl, **(dev_kw or {})))
            row = dict(stage=stage, absorber=ab, ETL=SETS[es]['material'], HTL=SETS[hs]['material'], etl_set=es, htl_set=hs,
                       d_etl=de, d_htl=dh, ok=r is not None, seconds=round(time.time() - t1, 1))
            if r: row.update(Voc=round(r[0], 5), Jsc=round(r[1], 4), FF=round(r[2], 3), PCE=round(r[3], 4))
            else: fails += 1
            w.writerow(row); fh.flush()
            if i % 25 == 0 or i == len(pts):
                print(f'  {i}/{len(pts)} done, {fails} failed, about {(len(pts) - i) * (time.time() - t0) / i / 60:.0f} min left')
    finally:
        fh.close()

if CFG['run'].get('D'):   # contacts: measured work functions (ITO 4.70 / Ag:BCP 3.95, clamped) instead of ohmic
    run_B_variant('stageD_contacts_wf.csv', 'D-contacts', contact='wf')
if CFG['run'].get('E'):   # thickness: a fixed common 40 nm ETL / 30 nm HTL instead of the per-pair optimum
    run_B_variant('stageE_thick_40_30.csv', 'E-thickness', thick=(40, 30))
if CFG['run'].get('F'):   # absorber: the other calibrated (equally good) Nt value of each absorber
    run_B_variant('stageF_absorber_alt.csv', 'F-absorber-alt', abs_over_map={'FA': dict(Nt=1e16), 'CS': dict(Nt=2e16), 'MA': dict(Nt=1e16)})

if CFG['run'].get('H'):   # Jiang 2020 check: ND levels x contact treatment
    over = dict(chi=3.69, Eg=1.39); best = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))
    path = os.path.join(MS_DIR, 'results', 'jiang_ND_contacts.csv'); new = not os.path.exists(path)
    F = ['contact', 'ND', 'ETL', 'HTL', 'etl_set', 'htl_set', 'Voc', 'Jsc', 'FF', 'PCE', 'ok', 'seconds']
    done = set()
    if not new:
        for r in csv.DictReader(open(path, encoding='utf-8')): done.add((r['contact'], r['ND'], r['etl_set'], r['htl_set']))
    fh = open(path, 'a', newline='', encoding='utf-8'); w = csv.DictWriter(fh, fieldnames=F)
    if new: w.writeheader()
    try:
        for ct in ['flatband', 'wf']:
            for nd in [1e14, 1e16, 1e18, 1e20]:
                for e, h in [('ICBA', 'PEDOT-PSS'), ('PCBM', 'PEDOT-PSS'), ('ICBA', 'NiO')]:
                    b = best[f'FA|{e}|{h}']
                    for es in sets_of(e):
                        for hs in sets_of(h):
                            if (ct, repr(nd), es, hs) in done: continue
                            t1 = time.time()
                            r = simulate(device('FA', es, hs, b['d_etl'], b['d_htl'], contact=ct, abs_over=over, etl_over=dict(ND=nd)))
                            row = dict(contact=ct, ND=repr(nd), ETL=e, HTL=h, etl_set=es, htl_set=hs, ok=r is not None, seconds=round(time.time() - t1, 1))
                            if r: row.update(Voc=round(r[0], 5), Jsc=round(r[1], 4), FF=round(r[2], 3), PCE=round(r[3], 4))
                            w.writerow(row); fh.flush()
                print(f'  H: contact {ct} done')
    finally:
        fh.close()

if CFG['run'].get('G'):   # full factorial with fullerene ND equalised (all ETL sets), two levels
    for nd in CFG.get('G_ND', [1e16, 1e18]):
        run_B_variant(f'stageG_ND_{nd:.0e}.csv', f'G-ND{nd:.0e}', etl_over=dict(ND=float(nd)))
if CFG['run'].get('I'):   # HTL/absorber interface defects (assumed absent so far); reference ETL sets x all HTL sets
    for n in CFG.get('I_Nif', [1e10, 1e12]):
        run_B_variant(f'stageI_NifHTL_{n:.0e}.csv', f'I-NifHTL{n:.0e}', nif_htl=float(n), only_ref_etl=True)

if CFG['run'].get('J') or CFG['run'].get('K'):
    CFG['wf_margin'] = 0.05     # screening/n+ samples can be degenerate; margin only for J and K
if CFG['run'].get('J'):
    # "Missing physics" test (Jiang 2020 device): physically plausible bulk fullerene ND (1e13) + a thin heavily doped slice
    # next to Ag/BCP (contact-induced doping), instead of a uniformly over-doped ETL.
    over = dict(chi=3.69, Eg=1.39); best = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))
    path = os.path.join(MS_DIR, 'results', 'stageJ_nplus.csv'); new = not os.path.exists(path)
    F = ['contact', 'ETL', 'HTL', 'bulk_ND', 'np_d_nm', 'np_ND', 'Voc', 'Jsc', 'FF', 'PCE', 'ok', 'seconds']
    done = set()
    if not new:
        for r in csv.DictReader(open(path, encoding='utf-8')): done.add((r['contact'], r['ETL'], r['HTL'], r['np_d_nm'], r['np_ND']))
    fh = open(path, 'a', newline='', encoding='utf-8'); w = csv.DictWriter(fh, fieldnames=F)
    if new: w.writeheader()
    try:
        for ct in ['wf', 'flatband']:
            for e in ['ICBA', 'PCBM']:
                for h in ['PEDOT-PSS', 'NiO']:
                    b = best[f'FA|{e}|{h}']; d_etl = max(b['d_etl'], 20)
                    for dnp, ndp in [(0, 0)] + [(d, n) for d in (2, 5, 10) for n in (1e18, 1e19, 1e20)]:
                        if (ct, e, h, str(dnp), repr(float(ndp))) in done: continue
                        t1 = time.time()
                        r = simulate(device('FA', ref[e], ref[h], d_etl, b['d_htl'], contact=ct, abs_over=over,
                                            etl_over=dict(ND=1e13), nplus=(dict(d_nm=dnp, ND=ndp) if dnp else None)))
                        row = dict(contact=ct, ETL=e, HTL=h, bulk_ND=1e13, np_d_nm=dnp, np_ND=repr(float(ndp)), ok=r is not None, seconds=round(time.time() - t1, 1))
                        if r: row.update(Voc=round(r[0], 5), Jsc=round(r[1], 4), FF=round(r[2], 3), PCE=round(r[3], 4))
                        w.writerow(row); fh.flush()
                print(f'  J: {ct} done')
    finally:
        fh.close()

if CFG['run'].get('K'):
    # Morris elementary-effects screening of continuous transport-layer parameters over the literature ranges.
    import numpy as np
    rng = np.random.default_rng(20261201)
    ETLP = [('chi', 3.7, 4.5, 'lin'), ('Eg', 1.7, 2.0, 'lin'), ('eps', 3.9, 6.0, 'lin'),
            ('mu_n', 1.6e-3, 50, 'log'), ('ND', 1e13, 1e20, 'log'), ('Nc', 1e19, 2.5e21, 'log')]
    ETLP_phys = [p if p[0] != 'ND' else ('ND', 1e11, 1e17, 'log') for p in ETLP]   # conductivity-derived range
    HTLP = [('VB', 5.0, 5.6, 'lin'), ('Eg', 1.6, 3.8, 'lin'), ('eps', 2.3, 11.75, 'lin'),
            ('mu_p', 4e-3, 40, 'log'), ('NA', 1e18, 3e20, 'log'), ('Nv', 1.8e18, 2e21, 'log')]
    def val(spec, x):
        n, lo, hi, sc = spec
        return lo + x * (hi - lo) if sc == 'lin' else 10 ** (np.log10(lo) + x * (np.log10(hi) - np.log10(lo)))
    def trajectories(k, r, p=4):
        D = 2 / 3   # p/(2(p-1)) with p = 4 levels
        T = []
        for _ in range(r):
            x = rng.integers(0, 2, k) / 3.0              # start on levels {0, 1/3}
            pts = [x.copy()]
            for j in rng.permutation(k):
                x = x.copy(); x[j] = x[j] + D if x[j] + D <= 1 else x[j] - D; pts.append(x)
            T.append(pts)
        return T
    path = os.path.join(MS_DIR, 'results', 'stageK_morris.csv'); new = not os.path.exists(path)
    F = ['group', 'absorber', 'contact', 'traj', 'step', 'x', 'params', 'Voc', 'Jsc', 'FF', 'PCE', 'ok', 'seconds']
    done = set()
    if not new:
        for r in csv.DictReader(open(path, encoding='utf-8')): done.add((r['group'], r['absorber'], r['contact'], r['traj'], r['step']))
    fh = open(path, 'a', newline='', encoding='utf-8'); w = csv.DictWriter(fh, fieldnames=F)
    if new: w.writeheader()
    best = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))
    R = CFG.get('K_r', 20)
    jobs = [('ETL', ab, 'flatband') for ab in CFG['absorbers_to_run']] + [('HTL', ab, ct) for ab in CFG['absorbers_to_run'] for ct in ('flatband', 'wf')]
    if CFG['run'].get('R8'):   # same ETL screening with the physically constrained ND range
        jobs += [('ETL-physND', ab, 'flatband') for ab in CFG['absorbers_to_run']]
    try:
        for grp, ab, ct in jobs:
            specs = ETLP if grp == 'ETL' else (ETLP_phys if grp == 'ETL-physND' else HTLP)
            T = trajectories(len(specs), R)      # same random stream order -> reproducible design
            b = best[f'{ab}|PCBM|NiO']
            for ti, pts in enumerate(T):
                for si, x in enumerate(pts):
                    if (grp, ab, ct, str(ti), str(si)) in done: continue
                    pv = {sp[0]: float(val(sp, xi)) for sp, xi in zip(specs, x)}
                    t1 = time.time()
                    if grp.startswith('ETL'):
                        r = simulate(device(ab, ref['PCBM'], ref['NiO'], b['d_etl'], b['d_htl'], contact=ct, etl_over=pv))
                    else:
                        r = simulate(device(ab, ref['PCBM'], ref['NiO'], b['d_etl'], b['d_htl'], contact=ct, htl_over=pv))
                    row = dict(group=grp, absorber=ab, contact=ct, traj=ti, step=si, x=json.dumps([round(float(v), 4) for v in x]),
                               params=json.dumps(pv), ok=r is not None, seconds=round(time.time() - t1, 1))
                    if r: row.update(Voc=round(r[0], 5), Jsc=round(r[1], 4), FF=round(r[2], 3), PCE=round(r[3], 4))
                    w.writerow(row); fh.flush()
            print(f'  K: {grp} {ab} {ct} done')
    finally:
        fh.close()

CFG.pop('wf_margin', None)   # R-stages use exactly the Stage-B settings
# ---------------- Reviewer-driven robustness checks (R1-R8) ----------------
_calabs = {k: next(L for L in CAL['devices'][v]['stack'] if L['name'] in ABS_NAMES) for k, v in CFG['absorbers'].items()}
if CFG['run'].get('R1'):   # Is the PEDOT:PSS ranking an optics artefact? HTL made optically transparent
    run_B_variant('R1_htl_transparent.csv', 'R1-HTL-transparent', only_ref_etl=True, dev_kw=dict(htl_over=dict(abs_scale=0.0)))
if CFG['run'].get('R2'):   # Optical factor double counting (FA calibrated without an HTL layer): T_opt 0.85 and 1.0
    for t in (0.85, 1.0):
        run_B_variant(f'R2_Topt_{t}.csv', f'R2-Topt{t}', only_ref_etl=True, dev_kw=dict(T_opt=t))
if CFG['run'].get('R3'):   # Lab-specific series resistance carried to all stacks: Rs = 0
    run_B_variant('R3_Rs0.csv', 'R3-Rs0', only_ref_etl=True, dev_kw=dict(Rs=1e-6))
if CFG['run'].get('R4'):   # ETL/absorber interface defect transferred from calibration: x0.1 and x10
    for m in (0.1, 10.0):
        run_B_variant(f'R4_Nif_x{m}.csv', f'R4-Nif-x{m}', only_ref_etl=True, dev_kw=dict(nif_mult=m))
if CFG['run'].get('R5'):   # Absorber thickness fixed at the calibration value: -33 % and +50 %
    for f in (0.67, 1.5):
        run_B_variant(f'R5_absd_x{f}.csv', f'R5-absd-x{f}', only_ref_etl=True,
                      abs_over_map={k: dict(d_nm=round(L['d_nm'] * f)) for k, L in _calabs.items()})
if CFG['run'].get('R6'):   # Thickness optimum at the grid bound: extend the Stage-A grid downwards (reference sets)
    pts = []
    for ab in CFG['absorbers_to_run']:
        for e, h in pairs:
            for de, dh in [(10, 5), (10, 10), (10, 30), (20, 5), (40, 5)]:
                pts.append((ab, ref[e], ref[h], de, dh))
    run_points(pts, 'R6_thickness_ext.csv', 'R6-thick-ext')
if CFG['run'].get('R7'):   # Numerical convergence: the 43 repeat points with a finer IV step (0.002 V)
    rows = list(csv.DictReader(open(os.path.join(MS_DIR, 'results', 'stageB_repeat.csv'), encoding='utf-8')))
    pts = [(r['absorber'], r['etl_set'], r['htl_set'], int(r['d_etl']), int(r['d_htl'])) for r in rows]
    _old = (IV_INCREMENT_V, IV_POINTS)
    IV_INCREMENT_V = 0.002; IV_POINTS = int(round((IV_STOP_V - IV_START_V) / IV_INCREMENT_V)) + 1
    try:
        run_points(pts, 'R7_numerics_dV0002.csv', 'R7-numerics')
    finally:
        IV_INCREMENT_V, IV_POINTS = _old

if CFG['run'].get('J2'):
    # Follow-up to J: the n+ slice at the Ag side restores FF but not Voc. Is the Voc gain an INTERFACE effect?
    # Same test with the doped slice at the fullerene/perovskite interface.
    CFG['wf_margin'] = 0.05
    over = dict(chi=3.69, Eg=1.39); best = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))
    path = os.path.join(MS_DIR, 'results', 'stageJ2_nplus_interface.csv'); new = not os.path.exists(path)
    F = ['contact', 'ETL', 'HTL', 'bulk_ND', 'np_side', 'np_d_nm', 'np_ND', 'Voc', 'Jsc', 'FF', 'PCE', 'ok', 'seconds']
    done = set()
    if not new:
        for r in csv.DictReader(open(path, encoding='utf-8')): done.add((r['contact'], r['ETL'], r['HTL'], r['np_d_nm'], r['np_ND']))
    fh = open(path, 'a', newline='', encoding='utf-8'); w = csv.DictWriter(fh, fieldnames=F)
    if new: w.writeheader()
    try:
        for ct in ['wf', 'flatband']:
            for e in ['ICBA', 'PCBM']:
                for h in ['PEDOT-PSS', 'NiO']:
                    b = best[f'FA|{e}|{h}']; d_etl = max(b['d_etl'], 20)
                    for dnp, ndp in [(d, n) for d in (2, 5, 10) for n in (1e18, 1e19, 1e20)]:
                        if (ct, e, h, str(dnp), repr(float(ndp))) in done: continue
                        t1 = time.time()
                        r = simulate(device('FA', ref[e], ref[h], d_etl, b['d_htl'], contact=ct, abs_over=over, etl_over=dict(ND=1e13),
                                            nplus=dict(d_nm=dnp, ND=ndp, side='absorber')))
                        row = dict(contact=ct, ETL=e, HTL=h, bulk_ND=1e13, np_side='absorber', np_d_nm=dnp, np_ND=repr(float(ndp)),
                                   ok=r is not None, seconds=round(time.time() - t1, 1))
                        if r: row.update(Voc=round(r[0], 5), Jsc=round(r[1], 4), FF=round(r[2], 3), PCE=round(r[3], 4))
                        w.writerow(row); fh.flush()
                print(f'  J2: {ct} done')
    finally:
        fh.close(); CFG.pop('wf_margin', None)

if CFG['run'].get('V'):
    # Second external check: Kamarudin et al., Org. Electron. 113 (2023) 106712 (FA-based Sn perovskite, p-i-n):
    # C60 (30 nm) 8.44 % / 0.61 V  vs  PCBM/C60 bilayer 10.50 % / 0.68 V. Calibrated FASnI3 deck, PEDOT reference HTL.
    path = os.path.join(MS_DIR, 'results', 'V_kamarudin.csv'); new = not os.path.exists(path)
    F = ['contact', 'ND_mode', 'stack', 'c60_set', 'pcbm_set', 'Voc', 'Jsc', 'FF', 'PCE', 'ok', 'seconds']
    done = set()
    if not new:
        for r in csv.DictReader(open(path, encoding='utf-8')): done.add((r['contact'], r['ND_mode'], r['stack'], r['c60_set'], r['pcbm_set']))
    fh = open(path, 'a', newline='', encoding='utf-8'); w = csv.DictWriter(fh, fieldnames=F)
    if new: w.writeheader()
    try:
        for ct in ['wf', 'flatband']:
            for ndm in ['literature', '1e18']:
                eo = None if ndm == 'literature' else dict(ND=1e18)
                # PCBM thickness is not reported (2 mg/mL spin-coat) -> 10 nm ASSUMED
                jobs = [('C60', c, '') for c in sets_of('C60')] + [('PCBM/C60', c, p_) for c in sets_of('C60') for p_ in sets_of('PCBM')]
                for st_, c, p_ in jobs:
                    if (ct, ndm, st_, c, p_) in done: continue
                    t1 = time.time()
                    r = simulate(device('FA', c, ref['PEDOT-PSS'], 30, 10, contact=ct, etl_over=eo,
                                        etl2=((p_, 10, eo) if p_ else None)))
                    row = dict(contact=ct, ND_mode=ndm, stack=st_, c60_set=c, pcbm_set=p_, ok=r is not None, seconds=round(time.time() - t1, 1))
                    if r: row.update(Voc=round(r[0], 5), Jsc=round(r[1], 4), FF=round(r[2], 3), PCE=round(r[3], 4))
                    w.writerow(row); fh.flush()
                print(f'  V: {ct} {ndm} done')
    finally:
        fh.close()

if CFG['run'].get('W'):
    # Full J-V curves for figures (IV files kept in calibration/work/fig_*.iv)
    import copy
    def keep_qe(tag):   # EQE file next to the kept IV file (if SCAPS wrote one)
        if os.path.exists(OUT_QE): shutil.copy(OUT_QE, os.path.join(WORK_DIR, tag + '.qe'))
    for key, name in CFG['absorbers'].items():          # the three calibrated devices
        dv = copy.deepcopy(CAL['devices'][name]); dv['Rs'] = dv['Rs_ohm_cm2']
        dv['interfaces'] = {tuple(k.split('/')): v for k, v in dv['interfaces'].items()}
        dv['stack'] = [{k: v for k, v in L.items() if k != 'src'} for L in dv['stack']]
        r = simulate(dv, keep=f'fig_calib_{key}'); keep_qe(f'fig_calib_{key}'); print('  W calib', key, r)
    best = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))
    for ab in CFG['absorbers_to_run']:
        for e, h in pairs:
            b = best[f'{ab}|{e}|{h}']
            for ct in ['flatband', 'wf']:
                simulate(device(ab, ref[e], ref[h], b['d_etl'], b['d_htl'], contact=ct), keep=f'fig_{ab}_{e}_{h}_{ct}'); keep_qe(f'fig_{ab}_{e}_{h}_{ct}')
    print('  W: reference-set J-V curves saved')

if CFG['run'].get('R1b'):
    # R1 gave exactly zero change -> diagnose whether SCAPS reads the scaled absorption lines at all,
    # then repeat R1 with the patched builder (legacy A/B lines scaled as well).
    b0 = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))['FA|C60|PEDOT-PSS']
    diag = {}
    for tag, kw in [('base', {}), ('HTL_abs0', dict(htl_over=dict(abs_scale=0.0))),
                    ('absorber_abs0.5', dict(abs_over=dict(abs_scale=0.5)))]:
        diag[tag] = simulate(device('FA', ref['C60'], ref['PEDOT-PSS'], b0['d_etl'], b0['d_htl'], **kw), keep=f'R1diag_{tag}')
        if os.path.exists(WORK_SCAPS): shutil.copy(WORK_SCAPS, os.path.join(WORK_DIR, f'R1diag_{tag}.scaps'))
        print('  R1b diag', tag, diag[tag])
    json.dump({k: v for k, v in diag.items()}, open(os.path.join(MS_DIR, 'results', 'R1b_diag.json'), 'w'), indent=1)
    if diag['base'] and diag['HTL_abs0'] and abs(diag['HTL_abs0'][1] - diag['base'][1]) > 1e-3:
        run_B_variant('R1b_htl_transparent.csv', 'R1b-HTL-transparent', only_ref_etl=True, dev_kw=dict(htl_over=dict(abs_scale=0.0)))
    else:
        print('  R1b: HTL absorption change still has no effect on Jsc -> NOT running the full R1b; check R1diag_*.scaps')

if CFG['run'].get('P'):
    # Physically consistent fullerene model (follow-up to J/J2): bulk ND from measured conductivity (1e13)
    # + 2 nm charged slice at the fullerene/perovskite interface, vs the literature ND. Calibrated absorbers,
    # measured contact WFs, reference sets, fixed experimental-scale thickness 40/30 nm (R6: optimum is unbounded).
    CFG['wf_margin'] = 0.05
    path = os.path.join(MS_DIR, 'results', 'P_physical_model.csv'); new = not os.path.exists(path)
    F = ['absorber', 'ETL', 'HTL', 'model', 'Voc', 'Jsc', 'FF', 'PCE', 'ok', 'seconds']
    done = set()
    if not new:
        for r in csv.DictReader(open(path, encoding='utf-8')): done.add((r['absorber'], r['ETL'], r['HTL'], r['model']))
    models = {'literature': {}, 'bulk1e13': dict(etl_over=dict(ND=1e13)),
              'bulk1e13+if2nm1e19': dict(etl_over=dict(ND=1e13), nplus=dict(d_nm=2, ND=1e19, side='absorber')),
              'bulk1e13+if2nm1e20': dict(etl_over=dict(ND=1e13), nplus=dict(d_nm=2, ND=1e20, side='absorber'))}
    fh = open(path, 'a', newline='', encoding='utf-8'); w = csv.DictWriter(fh, fieldnames=F)
    if new: w.writeheader()
    try:
        for ab in CFG['absorbers_to_run']:
            for e, h in pairs:
                for mname, kw in models.items():
                    if (ab, e, h, mname) in done: continue
                    t1 = time.time()
                    r = simulate(device(ab, ref[e], ref[h], 40, 30, contact='wf', **kw))
                    row = dict(absorber=ab, ETL=e, HTL=h, model=mname, ok=r is not None, seconds=round(time.time() - t1, 1))
                    if r: row.update(Voc=round(r[0], 5), Jsc=round(r[1], 4), FF=round(r[2], 3), PCE=round(r[3], 4))
                    w.writerow(row); fh.flush()
            print(f'  P: {ab} done')
    finally:
        fh.close(); CFG.pop('wf_margin', None)

if CFG['run'].get('P2'):
    # Absorber energy-level sensitivity of the P-stage conclusion (reviewer check, 2 Dec 2026).
    # CsSnI3: chi 3.62 eV (UPS of the calibration device, Ye 2021) -> 4.38 eV (UPS/IPES, Tao 2019, Table 1).
    # FASnI3: chi 4.12 eV (Tao 2019)                                 -> 3.50 eV (UPS, Aktas 2023).
    # Eg and all other absorber parameters unchanged (whole band edges shifted); same models/settings as stage P.
    CFG['wf_margin'] = 0.05
    path = os.path.join(MS_DIR, 'results', 'P2_absorber_chi.csv'); new = not os.path.exists(path)
    F = ['absorber', 'chi', 'ETL', 'HTL', 'model', 'Voc', 'Jsc', 'FF', 'PCE', 'ok', 'seconds']
    done = set()
    if not new:
        for r in csv.DictReader(open(path, encoding='utf-8')): done.add((r['absorber'], r['chi'], r['ETL'], r['HTL'], r['model']))
    models = {'literature': {}, 'bulk1e13': dict(etl_over=dict(ND=1e13)),
              'bulk1e13+if2nm1e19': dict(etl_over=dict(ND=1e13), nplus=dict(d_nm=2, ND=1e19, side='absorber')),
              'bulk1e13+if2nm1e20': dict(etl_over=dict(ND=1e13), nplus=dict(d_nm=2, ND=1e20, side='absorber'))}
    chi_alt = {'CS': 4.38, 'FA': 3.50}
    fh = open(path, 'a', newline='', encoding='utf-8'); w = csv.DictWriter(fh, fieldnames=F)
    if new: w.writeheader()
    try:
        for ab, chi in chi_alt.items():
            for e, h in pairs:
                for mname, kw in models.items():
                    if (ab, str(chi), e, h, mname) in done: continue
                    t1 = time.time()
                    r = simulate(device(ab, ref[e], ref[h], 40, 30, contact='wf', abs_over=dict(chi=chi), **kw))
                    row = dict(absorber=ab, chi=chi, ETL=e, HTL=h, model=mname, ok=r is not None, seconds=round(time.time() - t1, 1))
                    if r: row.update(Voc=round(r[0], 5), Jsc=round(r[1], 4), FF=round(r[2], 3), PCE=round(r[3], 4))
                    w.writerow(row); fh.flush()
                    print(f'  P2 {ab} chi={chi} {e}/{h} {mname}:', row.get('PCE'))
            print(f'  P2: {ab} done')
    finally:
        fh.close(); CFG.pop('wf_margin', None)

if CFG['run'].get('BD'):
    # Energy-band diagrams for the mechanism figure: dark equilibrium (V = 0), light at short circuit (V = 0)
    # and light at open circuit (V = Voc of the same device). SCAPS script commands from the SCAPS manual
    # (action dark/light, action workingpoint.voltage, save results.eb).
    CFG['wf_margin'] = 0.05
    best = json.load(open(os.path.join(MS_DIR, 'results', 'stageA_best.json')))
    BD_DIR = os.path.join(MS_DIR, 'results', 'bands'); os.makedirs(BD_DIR, exist_ok=True)
    EB = os.path.join(WORK_DIR, 'bd_out.eb')
    bd_runner = CalRunner(SCAPS_EXE, SCAPS_DIR, SCRIPT_FILE, EB, EB + '.unused', timeout=120)
    jiang = dict(chi=3.69, Eg=1.39); bj = best['FA|ICBA|PEDOT-PSS']; dj = max(bj['d_etl'], 20)
    phys = dict(etl_over=dict(ND=1e13), nplus=dict(d_nm=2, ND=1e20, side='absorber'))
    cases = []
    for e in ('C60', 'PCBM', 'ICBA'):
        cases.append((f'P_FA_{e}_PTAA_literature', ('FA', ref[e], ref['PTAA'], 40, 30), dict(contact='wf')))
        cases.append((f'P_FA_{e}_PTAA_phys', ('FA', ref[e], ref['PTAA'], 40, 30), dict(contact='wf', **phys)))
        cases.append((f'P_CS_{e}_PTAA_phys', ('CS', ref[e], ref['PTAA'], 40, 30), dict(contact='wf', **phys)))
    cases.append(('P_FA_C60_PTAA_bulk1e13', ('FA', ref['C60'], ref['PTAA'], 40, 30), dict(contact='wf', etl_over=dict(ND=1e13))))
    cases.append(('P_CS_ICBA_PTAA_literature', ('CS', ref['ICBA'], ref['PTAA'], 40, 30), dict(contact='wf')))
    for e in ('C60', 'ICBA'):
        cases.append((f'P_MA_{e}_PTAA_phys', ('MA', ref[e], ref['PTAA'], 40, 30), dict(contact='wf', **phys)))
    cases += [('J_ICBA_PEDOT_ND1e20_uniform', ('FA', ref['ICBA'], ref['PEDOT-PSS'], dj, bj['d_htl']), dict(contact='wf', abs_over=jiang, etl_over=dict(ND=1e20))),
              ('J_ICBA_PEDOT_slice_Ag', ('FA', ref['ICBA'], ref['PEDOT-PSS'], dj, bj['d_htl']), dict(contact='wf', abs_over=jiang, etl_over=dict(ND=1e13), nplus=dict(d_nm=2, ND=1e20))),
              ('J_ICBA_PEDOT_slice_perovskite', ('FA', ref['ICBA'], ref['PEDOT-PSS'], dj, bj['d_htl']), dict(contact='wf', abs_over=jiang, etl_over=dict(ND=1e13), nplus=dict(d_nm=2, ND=1e20, side='absorber'))),
              ('J_PCBM_PEDOT_slice_perovskite', ('FA', ref['PCBM'], ref['PEDOT-PSS'], dj, bj['d_htl']), dict(contact='wf', abs_over=jiang, etl_over=dict(ND=1e13), nplus=dict(d_nm=2, ND=1e20, side='absorber')))]
    def band_run(V, light, Rs, out):
        L = [f'load allscapssettingsfile {WORK_SCAPS}', 'set script_display_mode.fully_suppressed']
        if Rs is not None: L.append(f'set external.Rs {Rs:.6e}')
        L += ['action light' if light else 'action dark', f'action workingpoint.voltage {V:.4f}',
              'action iv.checkaction 0', 'calculate singleshot', f'save results.eb {EB}']
        with open(SCRIPT_FILE, 'w') as fh: fh.write('\n'.join(L) + '\n')
        ok = bd_runner.run()
        if ok: shutil.copy(EB, out)
        return ok
    path = os.path.join(BD_DIR, 'bands_index.csv'); new = not os.path.exists(path)
    done = set() if new else {r['tag'] for r in csv.DictReader(open(path, encoding='utf-8'))}
    fh = open(path, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=['tag', 'Voc', 'Jsc', 'FF', 'PCE', 'dark0', 'light0', 'lightVoc'])
    if new: w.writeheader()
    try:
        for i, (tag, args, kw) in enumerate(cases):
            if tag in done: continue
            dv = device(*args, **kw)
            r = simulate(dv, keep=f'bd_{tag}')               # light J-V first (gives Voc); WORK_SCAPS now holds this device
            row = dict(tag=tag)
            if r:
                row.update(Voc=round(r[0], 5), Jsc=round(r[1], 4), FF=round(r[2], 3), PCE=round(r[3], 4))
                for name, V, light in (('dark0', 0.0, False), ('light0', 0.0, True), ('lightVoc', r[0], True)):
                    row[name] = band_run(V, light, dv.get('Rs'), os.path.join(BD_DIR, f'{tag}_{name}.eb'))
            w.writerow(row); fh.flush()
            print(f'  BD {i + 1}/{len(cases)} {tag}: {row}')
            if i == 0 and row.get('dark0'):
                print('  --- first lines of the .eb file (check format) ---')
                print(''.join(open(os.path.join(BD_DIR, f'{tag}_dark0.eb'), errors='ignore').readlines()[:25]))
    finally:
        fh.close(); CFG.pop('wf_margin', None)
