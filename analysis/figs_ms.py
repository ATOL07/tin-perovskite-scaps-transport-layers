"""Publication figures (draft v1). Elsevier widths: single 90 mm, 1.5 col 140 mm, double 190 mm."""
import json, os, sys
import numpy as np, pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ranking import analyse, baseline
from common import *

OUT = os.path.join(ROOT, 'figures_rebuilt'); os.makedirs(OUT, exist_ok=True)
MM = 1 / 25.4
FS, HS = 1.55, 1.25   # manuscript version: fonts x1.45, heights x1.2 (figure is shown ~160 mm wide in the Word file)
TXT, TXT2, GRID = '#000000', '#222222', '#e2e2e2'
COL = {'FA': '#257de0', 'CS': '#f47230', 'MA': '#00b894'}      # validated categorical slots 1-3 (all-pairs pass)
MRK = {'FA': 'o', 'CS': 's', 'MA': '^'}                         # secondary encoding (contrast WARN -> shapes + labels)
NAME = {'FA': 'FASnI$_3$', 'CS': 'CsSnI$_3$', 'MA': 'MASnI$_3$'}
BLUE = LinearSegmentedColormap.from_list('seqblue', ['#ffffff', '#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e'])
mpl.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman'], 'mathtext.fontset': 'custom', 'mathtext.rm': 'Times New Roman', 'mathtext.it': 'Times New Roman:italic', 'mathtext.bf': 'Times New Roman:bold', 'mathtext.sf': 'Times New Roman', 'mathtext.default': 'bf', 'font.weight': 'bold', 'axes.labelweight': 'bold', 'axes.titleweight': 'bold', 'font.size': 7*FS, 'axes.labelsize': 7*FS, 'axes.titlesize': 7.5*FS,
                     'xtick.labelsize': 6.5*FS, 'ytick.labelsize': 6.5*FS, 'legend.fontsize': 6.5*FS, 'axes.edgecolor': '#333333',
                     'axes.labelcolor': TXT, 'xtick.color': TXT, 'ytick.color': TXT, 'text.color': TXT,
                     'axes.linewidth': 0.9, 'xtick.major.width': 0.9, 'ytick.major.width': 0.9, 'lines.linewidth': 1.5,
                     'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 400, 'pdf.fonttype': 42})
PAIRS_LBL = [f'{e}/{"PEDOT" if h == "PEDOT-PSS" else h}' for e, h in PAIRS]

PANELS = []
LAYOUT = {}
def panel(ax, s, extra=()):
    PANELS.append((ax, s, list(extra)))

def save(fig, name):
    """Composite figure (no panel letters) + one PNG per panel + one PNG per figure legend.
    The Word file puts the panels in a borderless table with (a), (b) ... typed below each panel."""
    from matplotlib.transforms import Bbox
    fig.canvas.draw(); r = fig.canvas.get_renderer(); inch = fig.dpi_scale_trans.inverted()
    allax = fig.axes; legs = list(fig.legends); pad = 0.05
    def crop(visible, bbs, fn):
        for a in allax: a.set_visible(a in visible)
        for l in legs: l.set_visible(False)
        bb = Bbox.union(bbs); bb = Bbox.from_extents(bb.x0 - pad, bb.y0 - pad, bb.x1 + pad, bb.y1 + pad)
        fig.savefig(os.path.join(OUT, fn), bbox_inches=bb, dpi=400)
        return round(bb.width, 4), round(bb.height, 4)
    panels = []
    pre = [(ax, s, extra, [a.get_tightbbox(r).transformed(inch) for a in [ax] + extra]) for ax, s, extra in PANELS]
    lbb = [l.get_window_extent(r).transformed(inch) for l in legs]
    for ax, s, extra, bbs in pre:
        w, h = crop([ax] + extra, bbs, f'{name}_{s}.png')
        p = ax.get_position(); panels.append(dict(label=s, file=f'{name}_{s}.png', w=w, h=h, x=p.x0, y=p.y0))
    legend = None
    if legs:
        l = legs[0]; bb = lbb[0]
        for a in allax: a.set_visible(False)
        l.set_visible(True)
        b2 = Bbox.from_extents(bb.x0 - pad, bb.y0 - pad, bb.x1 + pad, bb.y1 + pad)
        fig.savefig(os.path.join(OUT, f'{name}_legend.png'), bbox_inches=b2, dpi=400)
        legend = dict(file=f'{name}_legend.png', w=round(b2.width, 4), h=round(b2.height, 4))
    rows = {}
    for p in panels: rows.setdefault(round(p['y'], 2), []).append(p)
    grid = [sorted(v, key=lambda p: p['x']) for k, v in sorted(rows.items(), key=lambda kv: -kv[0])]
    # composite figure for separate submission: everything visible again, (a), (b) ... below each panel
    for a in allax: a.set_visible(True)
    for l in legs: l.set_visible(True)
    W, H = fig.get_size_inches()
    rowsy = {}
    for ax, s, extra, bbs in pre:
        p = ax.get_position(); rowsy.setdefault(round(p.y0, 2), []).append((p, min(b.y0 for b in bbs) / H))
    for key, items in rowsy.items():
        y = min(yb for _, yb in items) - 0.01
        for (p, _), (ax, s, extra, bbs) in zip(items, [q for q in pre if round(q[0].get_position().y0, 2) == key]):
            fig.text(p.x0 + p.width / 2, y, f'({s})', ha='center', va='top', fontsize=8 * FS, fontweight='bold')
    fig.savefig(os.path.join(OUT, f'{name}.pdf'), bbox_inches='tight')
    fig.savefig(os.path.join(OUT, f'{name}.png'), bbox_inches='tight', dpi=400)
    fig.savefig(os.path.join(OUT, f'{name}.tif'), bbox_inches='tight', dpi=600, pil_kwargs={'compression': 'tiff_lzw'})
    LAYOUT[name] = dict(rows=grid, legend=legend)
    lay = os.path.join(OUT, 'layout.json')
    old = json.load(open(lay)) if os.path.exists(lay) else {}
    old.update(LAYOUT); json.dump(old, open(lay, 'w'), indent=1)
    PANELS.clear(); plt.close(fig)

# ---------------------------------------------------------------- Fig 2: what set choice does to the ranking
def fig2():
    B = baseline(); R = {ab: analyse(B, ab) for ab in ABS}
    fig = plt.figure(figsize=(190 * MM, 78 * HS * MM))
    gs = fig.add_gridspec(1, 2, width_ratios=[2.0, 1], wspace=0.62)
    ax = fig.add_subplot(gs[0])
    M = np.array([R[ab][0]['cobest_0.2'].values for ab in ABS])
    im = ax.imshow(M, cmap=BLUE, vmin=0, vmax=1, aspect='auto')
    for i in range(3):
        for j in range(12):
            v = M[i, j]; ax.text(j, i, f'{100 * v:.0f}', ha='center', va='center', fontsize=6*FS, color='white' if v > 0.55 else TXT)
            if R[ABS[i]][0]['ref_best'] == R[ABS[i]][0]['cobest_0.2'].index[j]:
                ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fill=False, ec=TXT, lw=1.1))
    ax.set_xticks(range(12)); ax.set_xticklabels(PAIRS_LBL, rotation=45, ha='right')
    ax.set_yticks(range(3)); ax.set_yticklabels([NAME[a] for a in ABS])
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.015); cb.set_label('Co-best (%)', fontsize=6.5*FS)
    cb.set_ticks([0, .25, .5, .75, 1]); cb.set_ticklabels(['0', '25', '50', '75', '100']); cb.outline.set_visible(False)
    panel(ax, 'a', extra=[cb.ax])
    ax2 = fig.add_subplot(gs[1])
    for ab in ABS:
        r, sc, Mx, tau, wt = R[ab]
        ref = r['ref'].values; reg = np.sort(Mx.max(1) - Mx[:, ref.argmax()])
        y = 1 - np.arange(len(reg)) / len(reg)
        ax2.step(reg, y, where='post', color=COL[ab], lw=1.4)
        k = np.searchsorted(reg, 0.2); ax2.plot(reg[k], y[k], MRK[ab], color=COL[ab], ms=4, mec='white', mew=0.6)
    ax2.axvline(0.2, color=TXT2, lw=0.6, ls=(0, (3, 2)))
    ax2.text(0.24, 0.98, '0.2 % abs', fontsize=6*FS, color=TXT2, va='top')
    ax2.set_xlabel('PCE lost with the reference-set\nwinner (% abs)')
    ax2.set_ylabel('Fraction of scenarios with loss ≥ x')
    ax2.set_xlim(-0.05, 4.5); ax2.set_ylim(0, 1.02); ax2.grid(axis='y', color=GRID, lw=0.5)
    ax2.legend([plt.Line2D([], [], color=COL[a], marker=MRK[a], ms=4, lw=1.4) for a in ABS], [NAME[a] for a in ABS], frameon=False, loc='upper right', bbox_to_anchor=(1, 0.9))
    panel(ax2, 'b')
    save(fig, 'Fig2_scenario_ranking')

# ---------------------------------------------------------------- Fig 3: uncertainty budget at decision level
def fig3():
    T = pd.read_csv('out_budget.csv'); T = T[T.absorber != 'all']
    order = ['Literature set choice (vs reference sets)', 'Contacts: measured WFs (3.95/4.70 eV) vs ohmic', 'Fullerene ND uniform 1e16',
             'Fullerene ND uniform 1e18', 'HTL/absorber interface defects 1e12 cm-2', 'Thickness fixed 40/30 nm vs optimum',
             'Absorber: alternative calibrated Nt', 'HTL/absorber interface defects 1e10 cm-2', 'ETL/absorber N_if x0.1', 'ETL/absorber N_if x10',
             'Absorber thickness x0.67', 'Absorber thickness x1.5', 'HTL parasitic absorption removed', 'Optical factor T_opt 0.85',
             'Optical factor T_opt 1.0', 'Series resistance 0']
    lbl = {'Literature set choice (vs reference sets)': 'Parameter set (literature)',
           'Contacts: measured WFs (3.95/4.70 eV) vs ohmic': 'Measured contact work functions',
           'Fullerene ND uniform 1e16': 'Fullerene $N_D$ = 10$^{16}$ cm$^{-3}$', 'Fullerene ND uniform 1e18': 'Fullerene $N_D$ = 10$^{18}$ cm$^{-3}$',
           'HTL/absorber interface defects 1e12 cm-2': 'HTL interface defects 10$^{12}$ cm$^{-2}$',
           'HTL/absorber interface defects 1e10 cm-2': 'HTL interface defects 10$^{10}$ cm$^{-2}$',
           'Thickness fixed 40/30 nm vs optimum': 'ETL/HTL fixed at 40/30 nm',
           'Absorber: alternative calibrated Nt': 'Absorber $N_t$ (second fit)',
           'ETL/absorber N_if x0.1': 'ETL interface defects ×0.1', 'ETL/absorber N_if x10': 'ETL interface defects ×10',
           'Absorber thickness x0.67': 'Absorber thickness ×0.67', 'Absorber thickness x1.5': 'Absorber thickness ×1.5',
           'HTL parasitic absorption removed': 'No HTL absorption', 'Optical factor T_opt 0.85': 'Optical factor 0.85',
           'Optical factor T_opt 1.0': 'Optical factor 1.0', 'Series resistance 0': 'Series resistance 0'}
    fig, axs = plt.subplots(1, 2, figsize=(150 * MM, 92 * HS * MM), sharey=True, gridspec_kw=dict(wspace=0.14))
    y = np.arange(len(order))[::-1]
    for k, (col, xl, ttl) in enumerate([('P_regret02', 'Decision changed (% of scenarios)', 'Design decision (PCE loss > 0.2 % abs)'),
                                        ('tau_r02', 'Kendall τ (rounded PCE)', 'Full ranking')]):
        ax = axs[k]
        for i, f in enumerate(order):
            ax.axhline(y[i], color=GRID, lw=0.5, zorder=0)
        for j, ab in enumerate(ABS):
            d = T[T.absorber == ab].set_index('factor').reindex(order)
            v = d[col].values * (100 if col == 'P_regret02' else 1)
            ax.scatter(v, y + (j - 1) * 0.22, marker=MRK[ab], s=30, color=COL[ab], edgecolor='white', lw=0.5, zorder=3, label=NAME[ab])
        ax.set_xlabel(xl)
        if col == 'P_regret02': ax.set_xlim(-3, 100); ax.set_xticks([0, 25, 50, 75, 100])
        else: ax.set_xlim(0.2, 1.02); ax.set_xticks([0.4, 0.6, 0.8, 1.0]); ax.axvline(1, color=TXT2, lw=0.5, ls=(0, (3, 2)))
        ax.axhline(y[6] - 0.5, color=TXT2, lw=0.6)
        panel(ax, 'ab'[k])
    axs[0].set_yticks(y); axs[0].set_yticklabels([lbl[o] for o in order]); axs[0].tick_params(axis='y', length=0)
    axs[0].legend(frameon=False, loc='lower right')
    save(fig, 'Fig3_uncertainty_budget')

# ---------------------------------------------------------------- Fig 4: Morris
def fig4():
    M = pd.read_csv('out_morris.csv', keep_default_na=False, na_values=[''])
    spec = [('ETL', 'flatband', 'ETL, $N_D$ 10$^{13}$–10$^{20}$ cm$^{-3}$\n(wide range)', ['chi', 'ND', 'mu_n', 'Nc', 'eps', 'Eg']),
            ('ETL-physND', 'flatband', 'ETL, $N_D$ 10$^{11}$–10$^{17}$ cm$^{-3}$\n(conductivity range)', ['chi', 'ND', 'mu_n', 'Nc', 'eps', 'Eg']),
            ('HTL', 'flatband', 'HTL\nohmic contacts', ['VB', 'NA', 'mu_p', 'Nv', 'eps', 'Eg']),
            ('HTL', 'wf', 'HTL\nmeasured work functions', ['VB', 'NA', 'mu_p', 'Nv', 'eps', 'Eg'])]
    pl = {'chi': '$\\chi$', 'ND': '$N_D$', 'mu_n': '$\\mu_n$', 'Nc': '$N_C$', 'eps': '$\\varepsilon_r$', 'Eg': '$E_g$',
          'VB': '$E_V$ edge', 'NA': '$N_A$', 'mu_p': '$\\mu_p$', 'Nv': '$N_V$'}
    fig, axs2 = plt.subplots(2, 2, figsize=(190 * MM, 125 * MM), sharex=False, gridspec_kw=dict(wspace=0.22, hspace=0.9))
    axs = axs2.ravel()
    for k, (g, ct, ttl, ps) in enumerate(spec):
        ax = axs[k]; y = np.arange(len(ps))[::-1]
        for j, ab in enumerate(ABS):
            d = M[(M.group == g) & (M.contact == ct) & (M.absorber == ab)].set_index('param').reindex(ps)
            yy = y + (1 - j) * 0.24
            ax.hlines(yy, d.ci_lo, d.ci_hi, color=COL[ab], lw=1.3, zorder=2)
            ax.scatter(d.mu_star, yy, marker=MRK[ab], s=28, color=COL[ab], edgecolor='white', lw=0.5, zorder=3, label=NAME[ab])
        ax.set_yticks(y); ax.set_yticklabels([pl[p] for p in ps]); ax.tick_params(axis='y', length=0)
        ax.set_title(ttl.replace('\n', ' '), loc='left', fontsize=6.6*FS, color=TXT2, pad=4)
        ax.grid(axis='x', color=GRID, lw=0.5); ax.set_xlim(0, 8.5)
        panel(ax, 'abcd'[k])
    for ax in axs: ax.set_xlabel('Morris $\\mu^*$ (% abs PCE)')
    h_, l_ = axs[0].get_legend_handles_labels(); fig.legend(h_, l_, frameon=False, loc='upper center', ncol=3, bbox_to_anchor=(0.5, 1.03), handletextpad=0.2)
    save(fig, 'Fig4_morris')

# ---------------------------------------------------------------- Fig 5: fullerene doping
def fig5():
    fig = plt.figure(figsize=(190 * MM, 62 * HS * MM)); gs = fig.add_gridspec(1, 3, width_ratios=[1.15, 1, 0.8], wspace=0.62)
    # a: literature ND vs conductivity-implied range
    ax = fig.add_subplot(gs[0]); q = 1.602e-19
    meas = [('C60 pristine', 6e-6, 1.6), ('PCBM pristine', 3.8e-9, 0.061), ('PCBM pristine', 1e-9, 0.061),
            ('C60 doped', 9e-3, 1.6), ('PCBM doped', 6.1e-5, 0.061), ('PCBM doped', 5e-3, 0.061)]
    rows = {'C60': 2, 'PCBM': 1, 'ICBA': 0}
    for m, r in rows.items():
        v = [SETS[s]['ND'] for s in SETS if SETS[s]['material'] == m]
        jit = np.linspace(-0.18, 0.18, len(v)) if len(v) > 1 else [0]
        ax.scatter(v, r + np.array(jit), s=14, color=TXT, marker='o', zorder=3, label='Literature SCAPS sets' if m == 'C60' else None)
    for name, sig, mu in meas:
        r = rows[name.split()[0]]; nd = sig / (q * mu); doped = 'doped' in name
        ax.scatter(nd, r, s=26, marker='D', facecolor='white' if doped else '#257de0', edgecolor='#257de0', lw=1, zorder=4,
                   label=('From measured conductivity (pristine)' if not doped and name == 'C60 pristine' else
                          'From measured conductivity (doped)' if name == 'C60 doped' else None))
    ax.axvspan(1e17, 1e20, color='#efefef', zorder=0); ax.text(3e18, 2.62, 'range used\nin SCAPS sets', fontsize=5.8*FS, color=TXT2, ha='center', va='bottom')
    ax.set_xscale('log'); ax.set_xlim(1e10, 1e21); ax.set_ylim(-0.5, 3.1)
    ax.set_yticks([0, 1, 2]); ax.set_yticklabels(['ICBA', 'PCBM', 'C$_{60}$']); ax.tick_params(axis='y', length=0)
    ax.set_xlabel('Donor density $N_D$ (cm$^{-3}$)'); ax.grid(axis='x', color=GRID, lw=0.5)
    ax.legend(frameon=False, loc='upper center', fontsize=5.6*FS, bbox_to_anchor=(0.5, -0.2), ncol=1); panel(ax, 'a')
    # b: Voc vs ND (Jiang device, uniform ND) vs experiment
    ax = fig.add_subplot(gs[1]); nd = pd.read_csv(os.path.join(D, 'nd_test.csv'))
    exp = {'ICBA': 0.94, 'PCBM': 0.60}; c2 = {'ICBA': '#257de0', 'PCBM': '#f47230'}; m2 = {'ICBA': 'o', 'PCBM': 's'}
    for e in ('ICBA', 'PCBM'):
        d = nd[nd.ETL == e]; ax.plot(d.ND, d.Voc, marker=m2[e], color=c2[e], ms=4, mec='white', mew=0.5)
        ax.axhline(exp[e], color=c2[e], lw=0.8, ls=(0, (3, 2)))
        ax.text(1.0e14, exp[e] + 0.012, f'Exp. ({e})', fontsize=5.8*FS, color=TXT2)
        ax.text(d.ND.iloc[-1] * 1.5, d.Voc.iloc[-1] - 0.03, e, fontsize=6.5*FS, va='center')
    J2 = pd.read_csv(os.path.join(D, 'stageJ2_nplus_interface.csv')); J2 = J2[(J2.ok == True) & (J2.contact == 'wf') & (J2.HTL == 'PEDOT-PSS') & (J2.np_d_nm == 2)]
    for e in ('ICBA', 'PCBM'):
        v = J2[(J2.ETL == e) & (J2.np_ND.astype(float) == 1e20)].Voc
        if len(v): ax.scatter([3e13], v, marker='*', s=40, color=c2[e], edgecolor='white', lw=0.4, zorder=4)
    ax.text(1.4e13, 0.855, 'stars: bulk 10$^{13}$\n+ 2 nm interface\nlayer', fontsize=5.6*FS, color=TXT2, ha='left', va='center')
    ax.set_xscale('log'); ax.set_xlim(5e12, 3e21); ax.set_ylim(0.45, 1.02)
    ax.set_xlabel('Uniform fullerene $N_D$ (cm$^{-3}$)'); ax.set_ylabel('$V_{OC}$ (V)'); ax.grid(axis='y', color=GRID, lw=0.5)
    panel(ax, 'b')
    # c: Kamarudin bilayer advantage
    ax = fig.add_subplot(gs[2]); V = pd.read_csv(os.path.join(D, 'V_kamarudin.csv')); V = V[V.ok == True]
    c = V[V['stack'] == 'C60'][['contact', 'ND_mode', 'c60_set', 'PCE']]; b = V[V['stack'] == 'PCBM/C60']
    m = b.merge(c, on=['contact', 'ND_mode', 'c60_set'], suffixes=('', '_c')); m['win'] = m.PCE > m.PCE_c
    g = m.groupby(['ND_mode', 'contact']).win.mean()
    xs = [0, 1]; w = 0.34
    for k, (ct, lab, hatch) in enumerate([('wf', 'measured WF contacts', None), ('flatband', 'ohmic contacts', '////')]):
        vals = [100 * g[('literature', ct)], 100 * g[('1e18', ct)]]
        bars = ax.bar(np.array(xs) + (k - 0.5) * w, vals, w * 0.92, color='#257de0' if k == 0 else 'white', edgecolor='#257de0', hatch=hatch, lw=0.8, label=lab)
        for bx, v in zip(bars, vals): ax.text(bx.get_x() + bx.get_width() / 2, v + 2, f'{v:.0f}', ha='center', fontsize=6*FS)
    ax.set_xticks(xs); ax.set_xticklabels(['literature\n$N_D$', 'all $N_D$\n= 10$^{18}$ cm$^{-3}$'])
    ax.set_ylim(0, 135); ax.set_yticks([0, 20, 40, 60, 80, 100]); ax.set_ylabel('Set combinations reproducing\nPCBM/C$_{60}$ > C$_{60}$ (%)')
    ax.legend(frameon=False, fontsize=5.6*FS, loc='upper center')
    panel(ax, 'c')
    save(fig, 'Fig5_fullerene_doping')

# ---------------------------------------------------------------- Fig 1: provenance
def fig1():
    tiers = {'A (partly)': ('A', 'D', '#191919'), 'B': ('B', 'o', '#257de0'), 'B/C': ('B', 'o', '#257de0'), 'C': ('C', 'o', '#9c9c9c'), 'D': ('D', 'o', 'white')}
    db = json.load(open(os.path.join(ROOT, 'database', 'tl_sets.json')))['sets']
    mats = ['C60', 'PCBM', 'ICBA', 'PEDOT-PSS', 'NiO', 'PTAA', 'CuSCN']; ml = ['C$_{60}$', 'PCBM', 'ICBA', 'PEDOT:PSS', 'NiO', 'PTAA', 'CuSCN']
    fig, axs = plt.subplots(1, 4, figsize=(190 * MM, 62 * HS * MM), sharey=True, gridspec_kw=dict(wspace=0.12, width_ratios=[1, 1, 1, 0.9]))
    y = {m: len(mats) - 1 - i for i, m in enumerate(mats)}
    def edge(s): return s['chi'] if s['role'] == 'ETL' else s['chi'] + s['Eg']
    def mob(s): return s['mu_n'] if s['role'] == 'ETL' else s['mu_p']
    def dop(s): return s['ND'] if s['role'] == 'ETL' else s['NA']
    for k, (fn, xl, logx) in enumerate([(edge, 'Transport edge (eV)\nETL: $\\chi$ | HTL: $\\chi + E_g$', False), (mob, 'Majority-carrier mobility\n(cm$^2$ V$^{-1}$ s$^{-1}$)', True),
                                         (dop, 'Doping density\n(cm$^{-3}$)', True)]):
        ax = axs[k]
        for m in mats:
            ss = [s for s in db if s['material'] == m]; jit = np.linspace(-0.25, 0.25, len(ss)) if len(ss) > 1 else [0]
            for s, j in zip(ss, jit):
                t, mk, c = tiers[s['tier']]
                if k == 2: mk, c = 'o', '#9c9c9c'   # no doping value in any set is measured-sourced
                ax.scatter(fn(s), y[m] + j, marker=mk, s=13, facecolor=c, edgecolor='#191919' if c in ('white', '#191919') else c, lw=0.6, zorder=3)
        if logx: ax.set_xscale('log')
        ax.set_xlabel(xl); ax.grid(axis='x', color=GRID, lw=0.5)
        for m in mats: ax.axhline(y[m] - 0.5, color=GRID, lw=0.4)
        panel(ax, 'abc'[k])
    axs[0].set_yticks([y[m] for m in mats]); axs[0].set_yticklabels(ml); axs[0].tick_params(axis='y', length=0)
    for a_ in axs[:3]: a_.axhline(3.5, color=TXT2, lw=0.6)
    axs[2].axvspan(1e11, 1e13, color='#cce3fd', zorder=0); axs[2].text(1e12, 6.6, 'fullerene\nconductivity\nrange', fontsize=5.3*FS, ha='center', va='top', color=TXT2)
    for m, v in (('PCBM', 3.91), ('ICBA', 3.74)): axs[0].plot([v, v], [y[m] - .35, y[m] + .35], color='#ec4647', lw=1.2)
    axs[1].plot([1.6, 1.6], [y['C60'] - .35, y['C60'] + .35], color='#ec4647', lw=1.2); axs[1].plot([0.061, 0.061], [y['PCBM'] - .35, y['PCBM'] + .35], color='#ec4647', lw=1.2)
    # d: tier tally
    ax = axs[3]; from collections import Counter
    for m in mats:
        cnt = Counter(tiers[s['tier']][0] for s in db if s['material'] == m); left = 0
        for t, c in (('A', '#191919'), ('B', '#257de0'), ('C', '#9c9c9c'), ('D', 'white')):
            n = cnt.get(t, 0)
            if n: ax.barh(y[m], n, left=left, height=0.62, color=c, edgecolor='#191919' if t in ('A', 'D') else 'white', lw=0.6); left += n
    ax.set_xlabel('Parameter sets\n(evidence tier)'); ax.set_xlim(0, 8.5); ax.set_xticks([0, 2, 4, 6, 8]); ax.grid(axis='x', color=GRID, lw=0.5); panel(ax, 'd')
    hs = [plt.Line2D([], [], marker='D', ls='', mfc='#191919', mec='#191919', ms=4), plt.Line2D([], [], marker='o', ls='', mfc='#257de0', mec='#257de0', ms=4),
          plt.Line2D([], [], marker='o', ls='', mfc='#9c9c9c', mec='#9c9c9c', ms=4), plt.Line2D([], [], marker='o', ls='', mfc='white', mec='#191919', ms=4),
          plt.Line2D([], [], color='#ec4647', lw=1.2)]
    fig.legend(hs, ['A: measured (calibration sets, this work)', 'B: cites an experiment', 'C: cites another simulation', 'D: no citation', 'measured value'],
               loc='lower center', ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.98))
    save(fig, 'Fig1_provenance')


# ---------------------------------------------------------------- Fig 6: band diagrams (mechanism)
def fig6():
    import re
    from ebparse import read_eb
    BD = os.path.join(D, 'bands')
    idx = pd.read_csv(os.path.join(BD, 'bands_index.csv')).set_index('tag')
    def ifs(path):
        t = open(path, errors='ignore').read(); s = t[t.index('\ninterface'):]
        return [1000 * float(m) for m in re.findall(r'^\s+\d+\s+([\d.]+)\s', s, re.M)]
    def load(tag, cond):
        p = os.path.join(BD, f'{tag}_{cond}.eb'); d, b = read_eb(p); d['x'] = d['x(um)'] * 1000; return d, ifs(p)
    def shade(ax, X, slice_=False):
        ax.axvspan(0, X[-2], color='#efefef', zorder=0)
        if slice_: ax.axvspan(X[-3], X[-2], color='#cfcfcf', zorder=0)
    def bands(ax, d, qfl=True, c='#191919', ls='-', lab=None):
        ax.plot(d.x, d['Ec(eV)'], color=c, ls=ls, lw=1.1, label=lab); ax.plot(d.x, d['Ev(eV)'], color=c, ls=ls, lw=1.1)
        if qfl:
            ax.plot(d.x, d['Fn(eV)'], color='#257de0', lw=1.0, ls=(0, (4, 1.5))); ax.plot(d.x, d['Fp(eV)'], color='#f47230', lw=1.0, ls=(0, (4, 1.5)))
    fig, axs = plt.subplots(2, 3, figsize=(190 * MM, 112 * HS * MM), gridspec_kw=dict(wspace=0.28, hspace=0.78))
    top = [('P_FA_C60_PTAA_literature', 'C$_{60}$ $N_D$ = 10$^{17}$ (literature set)', False),
           ('P_FA_C60_PTAA_bulk1e13', 'C$_{60}$ $N_D$ = 10$^{13}$', False),
           ('P_FA_C60_PTAA_phys', 'C$_{60}$ $N_D$ = 10$^{13}$ + 2-nm 10$^{20}$ layer', True)]
    for k, (tag, lab, sl) in enumerate(top):
        ax = axs[0, k]; d, X = load(tag, 'light0'); shade(ax, X, sl); bands(ax, d)
        r = idx.loc[tag]; ax.text(0.97, 0.05, f"FF {r.FF:.0f} %\nPCE {r.PCE:.1f} %", transform=ax.transAxes, ha='right', fontsize=6*FS, color=TXT)
        ax.text(0.02, 0.97, lab, transform=ax.transAxes, fontsize=6*FS, va='top')
        if not sl: ax.text(20, -0.55, 'depleted ETL', fontsize=5.8*FS, color=TXT2, ha='center', rotation=28)
        ax.set_xlim(0, 100); ax.set_ylim(-2.0, 2.0); panel(ax, 'abc'[k])
    for k, (absn, tagI, tagP) in enumerate([('FA', 'P_FA_ICBA_PTAA_phys', 'P_FA_PCBM_PTAA_phys'), ('CS', 'P_CS_ICBA_PTAA_phys', 'P_CS_PCBM_PTAA_phys')]):
        ax = axs[1, k]; dI, X = load(tagI, 'lightVoc'); dP, _ = load(tagP, 'lightVoc'); shade(ax, X, True)
        bands(ax, dI, qfl=False, c='#257de0', lab=f"ICBA ($V_{{OC}}$ {idx.loc[tagI].Voc:.2f} V)")
        bands(ax, dP, qfl=False, c='#f47230', ls=(0, (4, 1.5)), lab=f"PCBM ($V_{{OC}}$ {idx.loc[tagP].Voc:.2f} V)")
        ax.set_xlim(20, 80); ax.set_ylim(-3.5, 1.2); ax.set_yticks([-3, -2, -1, 0, 1]); ax.legend(frameon=False, fontsize=5.8*FS, loc='lower right')
        ax.text(0.02, 0.97, f"{NAME[absn]}, at $V_{{OC}}$", transform=ax.transAxes, fontsize=6*FS, va='top'); panel(ax, 'de'[k])
        note = {'FA': '$\\Delta E_C$: ICBA +0.37 eV,\nPCBM +0.22 eV (spike)', 'CS': '$\\Delta E_C$: ICBA $-$0.12 eV,\nPCBM $-$0.28 eV (cliff)'}[absn]
        ax.text(0.97, {'FA': 0.615, 'CS': 0.635}[absn], note, transform=ax.transAxes, fontsize=5.6*FS, ha='right', va='center', color=TXT)
    ax = axs[1, 2]
    for tag, c, ls, lab in [('J_ICBA_PEDOT_slice_Ag', '#9c9c9c', (0, (4, 1.5)), 'layer at Ag side'), ('J_ICBA_PEDOT_slice_perovskite', '#191919', '-', 'layer at perovskite side')]:
        d, X = load(tag, 'light0'); r = idx.loc[tag]
        ax.plot(d.x, d['Ec(eV)'], color=c, ls=ls, lw=1.1, label=f"{lab} ($V_{{OC}}$ {r.Voc:.2f} V)"); ax.plot(d.x, d['Ev(eV)'], color=c, ls=ls, lw=1.1)
    ax.axvspan(0, X[-2], color='#efefef', zorder=0); ax.set_xlim(0, 60); ax.set_ylim(-2.2, 4.0)
    ax.legend(frameon=False, fontsize=5.6*FS, loc='upper left', title='ICBA, short circuit', title_fontsize=6*FS, alignment='left'); panel(ax, 'f')
    for ax in axs.flat:
        ax.set_xlabel('Position from Ag contact (nm)'); ax.grid(axis='y', color=GRID, lw=0.4)
    for ax in axs[:, 0]: ax.set_ylabel('Energy (eV)')
    hs = [plt.Line2D([], [], color='#191919', lw=1.1), plt.Line2D([], [], color='#257de0', lw=1, ls=(0, (4, 1.5))), plt.Line2D([], [], color='#f47230', lw=1, ls=(0, (4, 1.5))),
          plt.Rectangle((0, 0), 1, 1, color='#efefef'), plt.Rectangle((0, 0), 1, 1, color='#cfcfcf')]
    fig.legend(hs, ['$E_C$, $E_V$', '$E_{Fn}$', '$E_{Fp}$', 'fullerene ETL', 'interface layer'], loc='upper center', ncol=5, frameon=False, bbox_to_anchor=(0.5, 1.01))
    save(fig, 'Fig6_band_diagrams')

if __name__ == '__main__':
    which = sys.argv[1:] or ['1', '2', '3', '4', '5']
    for w in which: globals()[f'fig{w}'](); print('done fig', w)
