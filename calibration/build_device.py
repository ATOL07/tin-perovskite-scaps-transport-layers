"""Build a SCAPS-1D 3.3.11 .scaps file for an arbitrary layer stack.

The file is assembled from blocks of the verified template
pilot_ranking/inputs/optimal_device_v33.scaps (same SCAPS version, same numerics,
same action list). Layers are listed from the BACK contact (left) to the FRONT
contact (right); light enters from the right (front) side, as in the template.

All inputs are in cm-based units (as in papers); they are converted to SI here.
"""
import re

TEMPLATE = r'D:\Scaps3311\pilot_ranking\inputs\optimal_device_v33.scaps'
NL = '\r\n'


def _read(path):
    return open(path, 'rb').read().decode('latin-1')


def _blocks(text):
    bc = text.index('back contact' + NL)
    l1 = text.index(NL + 'layer' + NL, bc) + len(NL)
    ip1 = text.index('interface properties' + NL, l1)
    l2 = text.index(NL + 'layer' + NL, ip1) + len(NL)
    # empty interface (WO3 / FTO in the template): the one with 'interfacename : ' + NL
    m = re.search(r'interface properties\r\n\r\ninterfacename : \r\n.*?\r\n\r\n\r\n', text, re.S)
    fc = text.index('front contact' + NL)
    return dict(head=text[:bc], back=text[bc:l1], layer=text[l1:ip1], iface=text[ip1:l2],
                iface_empty=m.group(0), tail=text[fc:])


def _fmt_like(old, val):
    s = old.strip()
    if 'e' in s.lower():
        nd = len(s.split('.')[1].lower().split('e')[0]) if '.' in s else 6
        out = f'{val:.{nd}e}'
    else:
        nd = len(s.split('.')[1]) if '.' in s else 6
        out = f'{val:.{nd}f}'
    return out.rjust(len(old))


def _set_row(block, key, val, cols=(0, 5, 6)):
    """7-column table row 'key :\\t v0\\t ... v6\\t f1\\t f2\\t[unit]': set columns 0,5,6."""
    pat = re.compile(r'^(' + re.escape(key) + r' :\t)(.*)$', re.M)
    m = pat.search(block)
    if not m:
        raise KeyError(key)
    f = m.group(2).split('\t')
    for c in cols:
        f[c] = _fmt_like(f[c], val)
    return block[:m.start(2)] + '\t'.join(f) + block[m.end(2):]


def _set_simple(block, pattern, val, fmt):
    m = re.search(pattern, block, re.M)
    if not m:
        raise KeyError(pattern)
    return block[:m.start(1)] + (fmt % val) + block[m.end(1):]


def make_layer(tpl, L):
    """L: dict with name, d_nm, Eg, chi, eps, Nc, Nv (cm-3), mu_n, mu_p (cm2/Vs), ND, NA, Nt (cm-3),
    optional vth (cm/s), Krad (cm3/s), sigma (cm2), Et_above_Ev (eV)."""
    b = tpl
    b = re.sub(r'^name : [^\r\n]*', 'name : ' + L['name'], b, count=1, flags=re.M)
    b = _set_simple(b, r'^d : (\S+) \[m\]', L['d_nm'] * 1e-9, '%.6e')
    vth = L.get('vth', 1e7) * 1e-2
    b = _set_row(b, 'v_th_n', vth); b = _set_row(b, 'v_th_p', vth)
    b = _set_row(b, 'eps', L['eps']); b = _set_row(b, 'chi', L['chi']); b = _set_row(b, 'Eg', L['Eg'])
    b = _set_row(b, 'Nc', L['Nc'] * 1e6); b = _set_row(b, 'Nv', L['Nv'] * 1e6)
    b = _set_row(b, 'mu_n', L['mu_n'] * 1e-4); b = _set_row(b, 'mu_p', L['mu_p'] * 1e-4)
    b = _set_row(b, 'K_rad', L.get('Krad', 0.0) * 1e-6)
    b = _set_row(b, 'Na(uniform)', L['NA'] * 1e6); b = _set_row(b, 'Nd(uniform)', L['ND'] * 1e6)
    b = _set_row(b, 'Nt(uniform)', L['Nt'] * 1e6)
    sig = L.get('sigma', 1e-15) * 1e-4
    b = _set_simple(b, r'^sigma_n : (\S+)\t\[m\^2\]', sig, '%.3e')
    b = _set_simple(b, r'^sigma_p : (\S+)\t\[m\^2\]', sig, '%.3e')
    b = _set_simple(b, r'^Et : +(\S+)\t\[eV\]', L.get('Et_above_Ev', L['Eg'] / 2), '%.3f')
    if 'abs_scale' in L:   # scale the sqrt(hv-Eg) absorption prefactor (0 = optically transparent layer)
        for ab in ('A', 'B'):
            pat = r'^absorption model ' + ab + r', value of parameter 1 : +(\S+)'
            m = re.search(pat, b, re.M); v = float(m.group(1)) * L['abs_scale']
            b = _set_simple(b, pat, v, '%.6e')
        # R1 (2 Dec 2026) showed ZERO change with only the 'from model' lines scaled -> SCAPS may read the
        # legacy compatibility coefficients instead; scale those too (A and B pure materials).
        for pat in (r'^A : (\S+) \[', r'^pure B material \(y=1\), A : (\S+) \[',
                    r'^B : (\S+) \[', r'^pure B material \(y=1\), B : (\S+) \['):
            m = re.search(pat, b, re.M)
            if m: b = _set_simple(b, pat, float(m.group(1)) * L['abs_scale'], '%.3e')
    return b


def make_interface(tpl, left, right, N_cm2, sigma_cm2=1e-15, Et=0.6):
    b = re.sub(r'^interfacename : [^\r\n]*', f'interfacename : {left} / {right}', tpl, count=1, flags=re.M)
    s = sigma_cm2 * 1e-4
    for k in ('sigma_nleft', 'sigma_nright', 'sigma_pleft', 'sigma_pright'):
        b = _set_simple(b, r'^' + k + r' : (\S+) \[m\^2\]', s, '%.3e')
    b = _set_simple(b, r'^Et :  (\S+) \[eV\]', Et, '%.2f')
    b = _set_simple(b, r'^N : (\S+) \[/m\^2\]', N_cm2 * 1e4, '%.6e')
    return b


def set_contact(block, Fi_m, Sn_cms=1e7, Sp_cms=1e7):
    block = _set_simple(block, r'^Fi_m : +(\S+) \[eV\]', Fi_m, '%.6f')
    block = _set_simple(block, r'^Sn : +(\S+) \[m/s\]', Sn_cms * 1e-2, '%.3e')
    block = _set_simple(block, r'^Sp : +(\S+) \[m/s\]', Sp_cms * 1e-2, '%.3e')
    return block


def build(stack, back_wf, front_wf, interfaces=None, template=TEMPLATE,
          back_S=(1e7, 1e7), front_S=(1e7, 1e7), v_on_right=False, transmission=None, flatband=(False, False)):
    """stack: list of layer dicts, back (left) -> front (right).
    interfaces: dict {(left_name, right_name): dict(N=cm-2, sigma=cm2, Et=eV)}; others are empty."""
    B = _blocks(_read(template))
    interfaces = interfaces or {}
    def _fb(block, on):   # flat-band (ohmic) contact: SCAPS computes Phi_m itself
        if not on: return block
        block, n = re.subn(r'^flatband : 0 ', 'flatband : 1 ', block, count=1, flags=re.M)
        assert n == 1, 'flatband line not found'
        return block
    out = B['head'] + _fb(set_contact(B['back'], back_wf, *back_S), flatband[0])
    for i, L in enumerate(stack):
        out += make_layer(B['layer'], L)
        if i < len(stack) - 1:
            key = (L['name'], stack[i + 1]['name'])
            if key in interfaces:
                p = interfaces[key]
                out += make_interface(B['iface'], key[0], key[1], p['N'], p.get('sigma', 1e-15), p.get('Et', 0.6))
            else:
                out += B['iface_empty']
        else:
            out += NL  # template has a blank line before 'front contact'
    fc_end = B['tail'].index(NL + 'working point')
    tail = B['tail'][fc_end:]
    if v_on_right:   # p-i-n: hole contact on the right -> apply V there so +V = forward bias
        tail, n = re.subn(r'voltage V applied to : -1 ', 'voltage V applied to : 1 ', tail)
        assert n == 1, 'voltage polarity line not found'
    if transmission is not None:   # incident-light transmission of the illuminated workpoint (lumped optical loss)
        tail, n = re.subn(r'^transmission : +\S+ %', 'transmission : %9.4f %%' % (100.0 * transmission), tail, count=1, flags=re.M)
        assert n == 1, 'transmission line not found'
    out += _fb(set_contact(B['tail'][:fc_end], front_wf, *front_S), flatband[1]) + tail
    return out


def write(path, text):
    open(path, 'wb').write(text.encode('latin-1'))
