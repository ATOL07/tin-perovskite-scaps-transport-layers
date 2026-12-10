# Setup for the calibration runner (executed by cell 1 of run_calibration.ipynb)
import os, sys, csv, time, itertools, importlib, shutil, re
import numpy as np, pandas as pd
CAL_DIR   = r'D:\Scaps3311\calibration'
SCAPS_DIR = r'D:\Scaps3311'
SCAPS_EXE = os.path.join(SCAPS_DIR, 'scaps3311.exe')
TEMPLATE  = r'D:\Scaps3311\pilot_ranking\inputs\optimal_device_v33.scaps'
WORK_DIR  = os.path.join(CAL_DIR, 'work'); os.makedirs(WORK_DIR, exist_ok=True)
SCRIPT_FILE = os.path.join(SCAPS_DIR, 'script', 'calibration.script')
WORK_SCAPS  = os.path.join(WORK_DIR, 'calib_device.scaps')
OUT_IV, OUT_QE = os.path.join(WORK_DIR, 'calib_out.iv'), os.path.join(WORK_DIR, 'calib_out.qe')
sys.path.insert(0, CAL_DIR)
import build_device as bd, calib_devices as cd
importlib.reload(bd); importlib.reload(cd)
for p in (SCAPS_EXE, TEMPLATE):
    print('found' if os.path.exists(p) else 'NOT FOUND', p)

OUT_DIR = WORK_DIR   # scaps_tools.py expects this name
get_ipython().run_line_magic('run', '-i D:/Scaps3311/pilot_ranking/inputs/scaps_tools.py')
write_scaps_script(SCRIPT_FILE, WORK_SCAPS, OUT_IV, OUT_QE)
import ctypes
class CalRunner(ScapsRunner):
    # Same runner; also closes the SCAPS 'While calculating I(V) ...' convergence popup (keyword is in its title).
    KEYS = ('while calculating', 'convergence', 'calculation failed', 'no iv calculation', 'error')
    def _detect_and_dismiss_windows_popups(self):
        hits = []
        if not self.is_windows:
            return hits
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        Proc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
        def title(h):
            n = user32.GetWindowTextLengthW(h); b = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(h, b, n + 1); return (b.value or '').strip()
        @Proc
        def cb(h, _):
            try:
                if user32.IsWindowVisible(h):
                    t = title(h)
                    if any(k in t.lower() for k in self.KEYS):
                        hits.append(t)
                        self._press_ok(user32, wintypes, h)
            except Exception:
                pass
            return True
        user32.EnumWindows(cb, 0)
        return hits

    @staticmethod
    def _press_ok(user32, wintypes, h):
        # click the dialog's OK button (BM_CLICK); fall back to IDOK command, Enter key and WM_CLOSE
        Child = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
        found = []
        @Child
        def ccb(c, _):
            n = user32.GetWindowTextLengthW(c); b = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(c, b, n + 1)
            if (b.value or '').replace('&', '').strip().upper() == 'OK':
                found.append(c)
            return True
        user32.EnumChildWindows(h, ccb, 0)
        for c in found:
            user32.PostMessageW(c, 0x00F5, 0, 0)          # BM_CLICK
        user32.PostMessageW(h, 0x0111, 1, 0)              # WM_COMMAND IDOK
        user32.PostMessageW(h, 0x0100, 0x0D, 0); user32.PostMessageW(h, 0x0101, 0x0D, 0)   # Enter
        user32.PostMessageW(h, 0x0010, 0, 0)              # WM_CLOSE

runner = CalRunner(SCAPS_EXE, SCAPS_DIR, SCRIPT_FILE, OUT_IV, OUT_QE, timeout=180)

def read_iv_summary(path):
    # Strict reader: only the SCAPS summary lines. Missing Voc = IV was cut before Voc -> not a valid point.
    txt = open(path, encoding='latin-1').read()
    v = {}
    for k in ('Voc', 'Jsc', 'FF', 'eta'):
        m = re.search(r'^\s*' + k + r'\s*=\s*([-+0-9.eE]+)', txt, re.M)
        if m:
            v[k] = float(m.group(1))
    return v

def simulate(dev, overrides=None, keep=None):
    # overrides: dict with keys like ('FASnI3','Nt'), 'front_wf', 'N_if'
    o = overrides or {}
    stack = []
    for L in dev['stack']:
        L2 = {k: v for k, v in L.items() if k != 'src'}
        for (lay, key), val in [(k, v) for k, v in o.items() if isinstance(k, tuple)]:
            if lay == L2['name']:
                L2[key] = val
        stack.append(L2)
    ifs = {k: dict(v) for k, v in dev['interfaces'].items()}
    if 'N_if' in o:
        for v in ifs.values():
            v['N'] = o['N_if']
    # SCAPS cannot handle a contact Fermi level inside a band (degenerate contact -> convergence failure).
    # Clamp each work function to the band edges of the layer it touches = ohmic limit (stated assumption).
    def clamp(wf, L):
        lo, hi = L['chi'], L['chi'] + L['Eg']
        return min(max(wf, lo), hi)
    bwf0, fwf0 = o.get('back_wf', dev['back_wf']), o.get('front_wf', dev['front_wf'])
    bwf, fwf = clamp(bwf0, stack[0]), clamp(fwf0, stack[-1])
    if keep and (bwf != bwf0 or fwf != fwf0):
        print(f'   contact WF clamped to ohmic limit: back {bwf0} -> {bwf:.2f} eV, front {fwf0} -> {fwf:.2f} eV')
    text = bd.build(stack, bwf, fwf, ifs, template=TEMPLATE,
                    back_S=dev.get('back_S', (1e7, 1e7)), front_S=dev.get('front_S', (1e7, 1e7)),
                    v_on_right=dev.get('v_on_right', False), transmission=o.get('T_opt', dev.get('T_opt')),
                    flatband=dev.get('flatband', (False, False)))
    bd.write(WORK_SCAPS, text)
    # series resistance is not stored in .scaps; it is set per run in the SCAPS script
    write_scaps_script(SCRIPT_FILE, WORK_SCAPS, OUT_IV, OUT_QE, rs_val_ohm_cm2=o.get('Rs', dev.get('Rs')))
    if not runner.run():
        print('   SCAPS run failed:', runner.last_error, runner.last_popup_texts)
        return None
    if keep:
        shutil.copy(OUT_IV, os.path.join(WORK_DIR, keep + '.iv'))
    v = read_iv_summary(OUT_IV)
    if runner.last_popup_texts:
        print('   SCAPS popup closed:', runner.last_popup_texts)
    if not all(k in v for k in ('Voc', 'Jsc', 'FF')) or not (0 < v['Voc'] < 2.0) or not (0 < v['FF'] <= 100):
        print('   no valid Voc/Jsc/FF in SCAPS output (IV cut before Voc?):', v)
        return None
    voc, jsc, ff = v['Voc'], abs(v['Jsc']), v['FF']
    return voc, jsc, ff, voc * jsc * ff / 100.0

def scan(dev, grid, csv_path):
    keys = list(grid.keys())
    done = set()
    if os.path.exists(csv_path):
        for row in csv.DictReader(open(csv_path, encoding='utf-8')):
            done.add(tuple(row[str(k)] for k in keys))
    new = not os.path.exists(csv_path)
    fh = open(csv_path, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=[str(k) for k in keys] + ['Voc', 'Jsc', 'FF', 'PCE', 'ok', 'seconds'])
    if new: w.writeheader()
    combos = list(itertools.product(*grid.values())); t0 = time.time(); n = 0
    for c in combos:
        tag = tuple(repr(v) for v in c)
        if tag in done: continue
        t1 = time.time(); r = simulate(dev, dict(zip(keys, c)))
        row = {str(k): repr(v) for k, v in zip(keys, c)}
        row.update(dict(zip(['Voc', 'Jsc', 'FF', 'PCE'], r)) if r else {})
        row.update(ok=r is not None, seconds=round(time.time() - t1, 1))
        w.writerow(row); fh.flush(); n += 1
        if n % 10 == 0:
            left = (len(combos) - len(done) - n) * (time.time() - t0) / n
            print(f'{n} new runs, about {left/60:.0f} min left')
    fh.close(); print('finished', csv_path)

FA = cd.FASNI3_AKTAS

CS = cd.CSSNI3_YE

def summary(dev, csv_path, top=10):
    df = pd.read_csv(csv_path); ok = df[df.ok == True].copy()
    t = dev['target']
    sd = {k: t.get(k + '_sd', 0.10 * t[k]) for k in ('Voc', 'Jsc', 'FF', 'PCE')}   # champion only: +/-10 % band
    ok['dist'] = np.sqrt(sum(((ok[k] - t[k]) / sd[k]) ** 2 for k in ('Voc', 'Jsc', 'FF', 'PCE')) / 4)
    ok['inside_band'] = ok['dist'] <= 1.0
    print(f"{dev['name']}: {len(df)} runs, {len(ok)} valid, {int(ok.inside_band.sum())} inside the measured band")
    print(ok.sort_values('dist').head(top).round(4).to_string(index=False))
    ok.to_csv(csv_path.replace('.csv', '_ranked.csv'), index=False)
print('Setup done. Now run cell 2.')
