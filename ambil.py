#!/usr/bin/env python3
"""Keluarkan bahan kerja dalam bentuk ringkas (jangan membaca data.json / dist langsung).

Pakai:
  python3 ambil.py --daftar          -> daftar 41 kitab: nomor, jumlah unit, takhrij, unit yang sudah disyarah
  python3 ambil.py 1                 -> peta Kitab 1: pohon judul bab/bayan + daftar unit (id, halaman, panjang, jenis, takhrij)
  python3 ambil.py 01-002            -> satu unit: jalur judul, matan polos dengan [n] di tempat takhrij, daftar takhrij + tebakan derajat
  python3 ambil.py 01-002 --html     -> sertakan HTML matan apa adanya (perlu bila menulis ulang mt berharakat)
  python3 ambil.py 02-003 --ithaf    -> sertakan syarah Ithaf as-Sadah al-Muttaqin untuk unit ini, dengan penanda ‹akhir hlm. j/h›
  python3 ambil.py 02-003..02-006    -> beberapa unit berurutan (boleh dengan --ithaf)
Ithaf tidak memuat Kitab al-'Ilm dan Muqaddimah (jilid 1 tidak ada di sumber).
"""
import json, os, re, sys, glob, signal
if hasattr(signal, 'SIGPIPE'): signal.signal(signal.SIGPIPE, signal.SIG_DFL)
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass

ROOT = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(os.path.join(ROOT, 'data.json'), encoding='utf-8'))
K = J['KITAB']
U = {u['id']: (k, u) for k in K for u in k['u']}
ORDER = [u['id'] for k in K for u in k['u']]
DONE = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(ROOT, 'syarah', '[0-9][0-9]', '[0-9][0-9]-[0-9][0-9][0-9].json'))}
DJ = {'sh': 'shahih', 'hs': 'hasan', 'df': "dha'if", 'mw': "maudhu'", 'la': 'tidak ditemukan asalnya', 'mq': 'mauquf',
      'rj': 'rujuk takhrij sebelumnya', 'tq': 'sumber saja'}

def plain(h):
    h = re.sub(r'<sup class="fn">(\d+)</sup>', r' [\1]', h or '')
    h = re.sub(r'</p>\s*<p>', '\n  ', h)
    return re.sub(r'<[^>]+>', '', h).strip()

def head_path(k, hp):
    if hp is None: return []
    out = [k['heads'][hp]]; lv = out[0]['lv']
    for i in range(hp - 1, -1, -1):
        if lv <= 1: break
        if k['heads'][i]['lv'] < lv:
            out.insert(0, k['heads'][i]); lv = k['heads'][i]['lv']
    return out

ITHAF = None
def ithaf(uid):
    global ITHAF
    if ITHAF is None:
        L = open(os.path.join(ROOT, 'sumber', 'ithaf.txt'), encoding='utf-8').read().split('\n')
        IX = json.load(open(os.path.join(ROOT, 'sumber', 'ithaf-index.json'), encoding='utf-8'))['u']
        PG = json.load(open(os.path.join(ROOT, 'sumber', 'ithaf-halaman.json'), encoding='utf-8'))
        ITHAF = (L, IX, PG)
    L, IX, PG = ITHAF
    if uid[:2] in ('00', '01'):
        return '  >> ITHAF: jilid 1 Ithaf (Muqaddimah & Kitab al-\'Ilm) tidak ada di sumber.'
    v = IX.get(uid)
    if not v:
        return '  >> ITHAF: unit tidak terindeks.'
    a, b, ok = v[0], v[1], v[2]
    out = ['  >> ITHAF AS-SADAH AL-MUTTAQIN (baris %d–%d, hlm. %s–%s)%s' % (a, b, v[3], v[4],
           '' if ok else '  [awal unit tidak ditemukan otomatis: rentang ini menumpang unit sebelumnya, cari manual]')]
    for li in range(a, b):
        t = L[li]
        if t.startswith('#META'): continue
        t = re.sub(r'^(~~|# |###\s*\|+\s*)', '', t)
        t = re.sub(r'\s*\bms\d+\b\s*', ' ', t)
        t = re.sub(r'@?\s*PageV\d+P\d+', lambda m: ' ‹akhir hlm. %s›' % PG[li], t)
        t = t.strip()
        if t: out.append('    ' + t)
    return '\n'.join(out)

def show_unit(uid, html=False, ith=False):
    k, u = U[uid]
    print('=' * 72)
    print('[%s] %s · hlm. %s · %d huruf · jenis (tebakan): %s · %d takhrij%s' % (
        uid, k['id'], u['pg'], u['len'], u['jn'], len(u['fn']), '  · (file syarah sudah ada)' if uid in DONE else ''))
    for h in head_path(k, u['hp']):
        print('  %s %s' % ('#' * h['lv'], h['ar']))
    print('-' * 72)
    print('  ' + plain(u['mt']))
    if u['fn']:
        print('-' * 72)
        for n in u['fn']:
            print('  (%d) [%s] %s' % (n['n'], DJ.get(n['d'], n['d']), n['h']))
    if html:
        print('  HTML: ' + u['mt'])
    if ith:
        print(ithaf(uid))

args = [a for a in sys.argv[1:] if not a.startswith('--')]
if '--daftar' in sys.argv:
    for k in K:
        d = sum(1 for u in k['u'] if u['id'] in DONE)
        print('%2d  %3d unit  %4d takhrij  %s%-44s %s' % (k['kn'], len(k['u']), sum(len(u['fn']) for u in k['u']),
              ('✓%-3d ' % d) if d else '     ', k['id'][:44], k['ar'][:50]))
    sys.exit()
if not args:
    print(__doc__); sys.exit()
a = args[0]
if re.fullmatch(r'\d+', a):
    k = K[int(a)]
    print('KITAB %d · %s · %s · %d unit' % (k['kn'], k['id'], k['ar'], len(k['u'])))
    by = {}
    for u in k['u']: by.setdefault(u['hp'], []).append(u)
    def ulist(us):
        for u in us:
            print('      %s%s  hlm.%-10s %5d h  %-8s %2d tk  %s' % (u['id'], '✓' if u['id'] in DONE else ' ', u['pg'], u['len'], u['jn'], len(u['fn']), u['tar'][:50]))
    ulist(by.get(None, []))
    for h in k['heads']:
        print('  [%d] %s%s' % (h['i'], '  ' * (h['lv'] - 1), h['ar']))
        ulist(by.get(h['i'], []))
    sys.exit()
m = re.fullmatch(r'(\d\d-\d\d\d)(?:\.\.(\d\d-\d\d\d))?', a)
if not m or m.group(1) not in U:
    print('Unit tidak dikenal: %s (bentuk: 01-002 atau 01-002..01-005)' % a); sys.exit(1)
i0 = ORDER.index(m.group(1)); i1 = ORDER.index(m.group(2)) if m.group(2) else i0
for uid in ORDER[i0:i1 + 1]:
    show_unit(uid, '--html' in sys.argv, '--ithaf' in sys.argv)
