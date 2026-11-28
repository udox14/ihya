#!/usr/bin/env python3
"""Gabungkan kerangka (data.json) + syarah (syarah/NN/*.json) menjadi HTML pembaca.

Pakai:
  python3 build.py            -> validasi + tulis semua jilid ke dist/ + perbarui ringkasan PROGRES.md
  python3 build.py 1          -> hanya jilid yang memuat Kitab 1 (lebih cepat saat menggarap satu kitab)
  python3 build.py --cek      -> validasi saja, tidak menulis apa pun

Susunan syarah:
  syarah/01/kitab.json        -> isian tingkat kitab: kn, id, intro, ks, hd (terjemah judul bab/bayan), catatan
  syarah/01/01-002.json       -> isian satu unit (lihat PANDUAN §4)
Jilid: jilid.json = [{"nama": "...", "file": "Ihya-01-....html", "dari": 0, "sampai": 1}, ...] (nomor kitab).
"""
import json, os, re, sys, glob, datetime, copy

ROOT = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(ROOT, *a)

UNIT_FIELDS = {'id', 'title', 'jn', 'mt', 'tr', 'rk', 'mf', 'mfn', 'ex', 'tk', 'dk', 'kr', 'is', 'nt', 'catatan'}
KITAB_FIELDS = {'kn', 'id', 'intro', 'ks', 'hd', 'catatan'}
HTML_FIELDS = {'mt', 'tr', 'rk', 'mf', 'ex', 'tk', 'kr', 'is', 'nt', 'intro', 'ks'}
JENIS = {'fadhilah', 'hakikat', 'fiqh', 'kisah'}
DERAJAT = {'sh', 'hs', 'df', 'mw', 'la', 'mq', 'rj', 'tq'}
VOID = {'br', 'img', 'hr', 'rect', 'path', 'circle', 'line', 'ellipse', 'polygon', 'polyline', 'use', 'stop'}
FN = re.compile(r'<sup class="fn">(\d+)</sup>')

def tag_balance(h):
    st, errs = [], []
    for m in re.finditer(r'<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*?(/?)>', h):
        close, name, selfc = m.group(1), m.group(2).lower(), m.group(3)
        if name in VOID or selfc:
            continue
        if not close:
            st.append(name)
        elif st and st[-1] == name:
            st.pop()
        else:
            errs.append('</%s> tak berpasangan' % name)
            if name in st:
                while st and st[-1] != name:
                    errs.append('<%s> tak ditutup' % st.pop())
                st.pop()
    errs += ['<%s> tak ditutup' % t for t in st]
    return errs[:5]

def load():
    J = json.load(open(P('data.json'), encoding='utf-8'))
    K = J['KITAB']
    U = {u['id']: (k, u) for k in K for u in k['u']}
    return J, K, U

def merge(J, K, U):
    errors, warns, done_units, done_kitab = [], [], [], []
    for d in sorted(glob.glob(P('syarah', '[0-9][0-9]'))):
        kn = int(os.path.basename(d))
        if kn >= len(K):
            errors.append('syarah/%s: kitab tidak ada' % os.path.basename(d)); continue
        k = K[kn]
        kf = os.path.join(d, 'kitab.json')
        if os.path.exists(kf):
            try:
                S = json.load(open(kf, encoding='utf-8'))
            except Exception as e:
                errors.append('%02d/kitab.json: JSON rusak (%s)' % (kn, e)); S = None
            if S is not None:
                if S.get('kn') != kn:
                    errors.append('%02d/kitab.json: "kn" harus %d' % (kn, kn))
                for f in S:
                    if f not in KITAB_FIELDS:
                        errors.append('%02d/kitab.json: isian tidak dikenal "%s"' % (kn, f))
                for f in ('intro', 'ks'):
                    if S.get(f):
                        e = tag_balance(S[f])
                        if e: errors.append('%02d/kitab.json %s: %s' % (kn, f, '; '.join(e)))
                        k[f] = S[f]
                if S.get('id'):
                    k['id'] = S['id']
                for hi, txt in (S.get('hd') or {}).items():
                    try:
                        k['heads'][int(hi)]['id'] = txt
                    except (ValueError, IndexError):
                        errors.append('%02d/kitab.json hd: indeks judul %s tidak ada' % (kn, hi))
                done_kitab.append(kn)
        for f in sorted(glob.glob(os.path.join(d, '[0-9][0-9]-[0-9][0-9][0-9].json'))):
            name = '%02d/%s' % (kn, os.path.basename(f))
            uid = os.path.basename(f)[:-5]
            try:
                S = json.load(open(f, encoding='utf-8'))
            except Exception as e:
                errors.append('%s: JSON rusak (%s)' % (name, e)); continue
            if uid not in U or U[uid][0] is not k:
                errors.append('%s: unit %s tidak ada di kitab %d' % (name, uid, kn)); continue
            if S.get('id') != uid:
                errors.append('%s: "id" harus "%s"' % (name, uid)); continue
            u = U[uid][1]
            bad = False
            for fk, v in S.items():
                if fk not in UNIT_FIELDS:
                    errors.append('%s: isian tidak dikenal "%s"' % (name, fk)); bad = True; continue
                if fk in HTML_FIELDS and isinstance(v, str):
                    e = tag_balance(v)
                    if e: errors.append('%s %s: %s' % (name, fk, '; '.join(e))); bad = True
            if bad: continue
            nums = FN.findall(u['mt'])
            if S.get('mt') is not None and FN.findall(S['mt']) != nums:
                errors.append('%s mt: penanda takhrij berubah %s -> %s' % (name, nums, FN.findall(S['mt']))); continue
            if S.get('tr') and nums and sorted(set(FN.findall(S['tr'])), key=int) != sorted(set(nums), key=int):
                errors.append('%s tr: penanda <sup class="fn">n</sup> di terjemah harus sama dengan matan %s, sekarang %s' % (
                    name, nums, FN.findall(S['tr']))); continue
            if S.get('jn') and S['jn'] not in JENIS:
                errors.append('%s jn: harus salah satu %s' % (name, sorted(JENIS))); continue
            dk = S.get('dk') or {}
            ok_dk = True
            for n, c in dk.items():
                if c not in DERAJAT or not str(n).isdigit() or not (1 <= int(n) <= len(u['fn'])):
                    errors.append('%s dk: "%s": "%s" tidak sah (nomor 1–%d, kode %s)' % (name, n, c, len(u['fn']), '/'.join(sorted(DERAJAT))))
                    ok_dk = False
            if not ok_dk: continue
            for fk, v in S.items():
                if fk in ('id', 'catatan', 'dk'): continue
                u[fk] = v
            for n, c in dk.items():
                u['fn'][int(n) - 1]['dk'] = c
            if not S.get('tr'):
                warns.append('%s: belum ada terjemah (tr)' % name)
            done_units.append(uid)
    return errors, warns, done_units, done_kitab

def stats(K):
    A = [u for k in K for u in k['u']]
    return {
        'unit': len(A),
        'terjemah': sum(1 for u in A if u.get('tr')),
        'syarah': sum(1 for u in A if u.get('ex')),
        'takhrij': sum(len(u['fn']) for u in A),
        'derajat_diperiksa': sum(1 for u in A for n in u['fn'] if n.get('dk')),
        'kitab_bersyarah': sorted({int(u['id'][:2]) for u in A if u.get('ex')}),
    }

def js(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

def slim(k):
    k = copy.deepcopy(k)
    for u in k['u']:
        u.pop('len', None)
    return k

def render(J, sub, title=None):
    tpl = open(P('template.html'), encoding='utf-8').read()
    style = open(P('style.css'), encoding='utf-8').read()
    out = tpl.replace('{{STYLE}}', style).replace('{{RUBU}}', js(J['RUBU'])).replace('{{KITAB}}', js([slim(k) for k in sub]))
    if title:
        out = out.replace("<title>Ihya 'Ulumiddin</title>", "<title>Ihya 'Ulumiddin · %s</title>" % title, 1)
        out = out.replace("<p class=\"brand-lat\">Ihya 'Ulumiddin</p>", "<p class=\"brand-lat\">Ihya 'Ulumiddin · %s</p>" % title, 1)
    return out

def update_progres(st, done_units):
    f = P('PROGRES.md')
    if not os.path.exists(f):
        return
    t = open(f, encoding='utf-8').read()
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).strftime('%Y-%m-%d %H:%M WIB')
    per = {}
    for uid in done_units:
        per.setdefault(uid[:2], []).append(uid)
    lines = ', '.join('K%s: %d unit' % (k, len(v)) for k, v in sorted(per.items())) or '(belum ada)'
    block = ('<!-- OTOMATIS:MULAI -->\n'
             '_Diperbarui build.py, %s_\n\n'
             '- Unit berterjemah: **%d / %d** · bersyarah: **%d**\n'
             '- Takhrij: %d hadits · derajat sudah diperiksa (dk): %d\n'
             '- File syarah unit: %s\n'
             '<!-- OTOMATIS:SELESAI -->') % (now, st['terjemah'], st['unit'], st['syarah'], st['takhrij'], st['derajat_diperiksa'], lines)
    t = re.sub(r'<!-- OTOMATIS:MULAI -->.*?<!-- OTOMATIS:SELESAI -->', block, t, flags=re.S)
    open(f, 'w', encoding='utf-8').write(t)

def main():
    cek = '--cek' in sys.argv
    only = [int(a) for a in sys.argv[1:] if a.isdigit()]
    J, K, U = load()
    errors, warns, done_units, done_kitab = merge(J, K, U)
    st = stats(K)
    for w in warns[:20]:
        print('PERINGATAN', w)
    if len(warns) > 20:
        print('PERINGATAN … dan %d lainnya' % (len(warns) - 20))
    for e in errors:
        print('GALAT', e)
    print('Ringkasan:', json.dumps(st, ensure_ascii=False))
    if errors:
        print('Build dibatalkan: perbaiki galat di atas.'); sys.exit(1)
    if cek:
        print('Cek OK.'); return
    os.makedirs(P('dist'), exist_ok=True)
    jil = json.load(open(P('jilid.json'), encoding='utf-8'))
    for j in jil:
        if only and not any(j['dari'] <= n <= j['sampai'] for n in only):
            continue
        sub = [k for k in K if j['dari'] <= k['kn'] <= j['sampai']]
        html = render(J, sub, j['nama'])
        open(P('dist', j['file']), 'w', encoding='utf-8').write(html)
        mb = len(html.encode('utf-8')) / 1e6
        print('Tulis dist/%s  %.2f MB%s' % (j['file'], mb, '  <-- MENDEKATI 10 MB (batas Kitabuna), pecah jilid ini di jilid.json' if mb > 9 else ''))
    update_progres(st, done_units)

if __name__ == '__main__':
    main()
