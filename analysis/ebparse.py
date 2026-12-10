import numpy as np, pandas as pd, re
def read_eb(path):
    L = open(path, errors='ignore').read().splitlines()
    i0 = next(i for i, l in enumerate(L) if l.strip().startswith('i') and 'x(um)' in l)
    hdr = [h.strip() for h in L[i0].split('\t') if h.strip()]
    rows = []
    for l in L[i0 + 1:]:
        if not l.strip(): 
            if rows: break
            else: continue
        p = l.split('\t'); p = [q for q in p if q.strip()]
        try: rows.append([float(q) for q in p[:len(hdr)]])
        except ValueError: break
    d = pd.DataFrame(rows, columns=hdr[:len(rows[0])])
    bias = float(re.search(r'Workpoint bias voltage\s+([-\d.]+)', '\n'.join(L)).group(1))
    return d, bias
if __name__ == '__main__':
    import sys
    d, b = read_eb(sys.argv[1]); print(b, d.shape, list(d.columns)[:8]); print(d[['x(um)', 'Ec(eV)', 'Fn(eV)', 'Fp(eV)', 'Ev(eV)']].iloc[::60].to_string())
