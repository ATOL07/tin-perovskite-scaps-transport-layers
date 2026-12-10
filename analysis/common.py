"""Shared loaders and ranking utilities for the final analysis (all numbers recomputed from raw CSVs)."""
import json, itertools, os
import numpy as np, pandas as pd
from scipy.stats import kendalltau

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'results')   # raw simulation results
ETL = ['C60', 'PCBM', 'ICBA']
HTL = ['PEDOT-PSS', 'NiO', 'PTAA', 'CuSCN']
MATS = ETL + HTL
PAIRS = [(e, h) for e in ETL for h in HTL]
ABS = ['FA', 'CS', 'MA']
DB = json.load(open(os.path.join(ROOT, 'database', 'tl_sets.json')))
SETS = {s['id']: s for s in DB['sets']}
CFG = json.load(open(os.path.join(ROOT, 'simulation', 'main_config.json')))
REF = CFG['reference_sets']
KEY = ['absorber', 'etl_set', 'htl_set']


def load(name, ok_only=True):
    d = pd.read_csv(os.path.join(D, name))
    if ok_only and 'ok' in d:
        d = d[d.ok == True].copy()
    return d


def baseline(include_rescued=True):
    """Stage B (flatband/ohmic contacts, Stage-A optimum thickness). Rescued points used wf_margin 0.05."""
    b = load('stageB_factorial.csv')
    if include_rescued:
        r = load('stageB_retry_wf005.csv')
        b = pd.concat([b, r[~r.set_index(KEY).index.isin(b.set_index(KEY).index)]])
    return b


def sets_by_material(df=None):
    if df is None:
        return {m: [s for s, v in SETS.items() if v['material'] == m] for m in MATS}
    out = {}
    for m in ETL:
        out[m] = sorted(df.loc[df.ETL == m, 'etl_set'].unique())
    for m in HTL:
        out[m] = sorted(df.loc[df.HTL == m, 'htl_set'].unique())
    return out


def scenario_tables(df, ab, sets=None):
    """Return (scenarios, pce_matrix) for one absorber.
    A scenario picks one set per material; matrix rows = scenarios, cols = 12 pairs (NaN if failed)."""
    d = df[df.absorber == ab]
    L = {(r.etl_set, r.htl_set): r.PCE for r in d.itertuples()}
    sets = sets or sets_by_material(d)
    mats = [m for m in MATS if len(sets.get(m, [])) > 0]
    combos = list(itertools.product(*[sets[m] for m in mats]))
    M = np.full((len(combos), len(PAIRS)), np.nan)
    for i, c in enumerate(combos):
        w = dict(zip(mats, c))
        for j, (e, h) in enumerate(PAIRS):
            M[i, j] = L.get((w.get(e), w.get(h)), np.nan)
    return [dict(zip(mats, c)) for c in combos], M


def winners(M, tol=0.0):
    """Boolean matrix: pair j counts as (co-)best in scenario i if PCE >= max - tol. Rows with NaN dropped by caller."""
    mx = np.nanmax(M, axis=1, keepdims=True)
    return M >= mx - tol


def tau_rows(A, B):
    out = []
    for a, b in zip(A, B):
        m = ~(np.isnan(a) | np.isnan(b))
        out.append(kendalltau(a[m], b[m])[0] if m.sum() >= 4 else np.nan)
    return np.array(out)
