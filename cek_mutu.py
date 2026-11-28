#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gerbang mutu syarah Ihya 'Ulumiddin. Wajib lulus (TOTAL ISSUES: 0) sebelum build.py.

  python3 cek_mutu.py 01-002              -> satu unit
  python3 cek_mutu.py 01-002..01-010      -> rentang unit
  python3 cek_mutu.py 1                   -> semua file unit yang ADA di Kitab 1 + kitab.json
  python3 cek_mutu.py 1 --lengkap         -> sama, dan semua unit Kitab 1 wajib sudah ada filenya

Kedalaman TIDAK memakai tier. Ambang dihitung dari panjang matan unit (L, huruf Arab tanpa takhrij)
dan jenis bayan (jn: fadhilah / hakikat / fiqh / kisah). Semua angka ada di AMBANG di bawah;
statusnya DRAF dan dikalibrasi ulang setelah sampel disetujui Udox.

Memeriksa:
  1. Isian wajib, terjemah lengkap (rasio panjang tr terhadap matan), penanda takhrij di tr
  2. Kedalaman: prosa ex (di luar <svg>), jumlah <h4> bernomor, .viz, .tbl, .cards, .nb-k/.kr, kr, is
  3. Takhrij: semua derajat sudah diperiksa (dk lengkap), catatan takhrij (tk) bila ada hadits
     dha'if / maudhu' / tanpa asal
  4. Kutipan Arab <figure class="dalil"> dari Ithaf: cocok dengan sumber/ithaf.txt (ejaan hamzah/ya/ta
     marbuthah boleh dirapikan) dan halaman <cite> cocok (±1)
  5. Kosakata 3 kolom standar, SVG aman mode gelap tanpa overflow, kebersihan HTML/ejaan, anti-boilerplate
"""
import json, math, pathlib, re, sys, difflib, collections, bisect, xml.etree.ElementTree as ET
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass

ROOT = pathlib.Path(__file__).resolve().parent
SY = ROOT / "syarah"

# ------------------------------------------------------------------ AMBANG (DRAF)
AMBANG = {
    #            ex: rasio x L, min, maks-wajib | h4: dasar + L/per | viz bila L>= | tbl bila L>= | nb-k .kr min | is min, rasio | cards | kr min
    "fadhilah": dict(ex_r=0.55, ex_min=1800, ex_cap=9000, h4_base=2, h4_per=2500, viz_L=3000, tbl_L=2000, kr_nt=1, is_min=400, is_r=0.10, cards=False, kr_min=0),
    "hakikat":  dict(ex_r=1.00, ex_min=2600, ex_cap=14000, h4_base=3, h4_per=1800, viz_L=1800, tbl_L=3200, kr_nt=2, is_min=600, is_r=0.15, cards=True, kr_min=0),
    "fiqh":     dict(ex_r=0.80, ex_min=2200, ex_cap=12000, h4_base=3, h4_per=2000, viz_L=3500, tbl_L=1200, kr_nt=1, is_min=500, is_r=0.12, cards=True, kr_min=300),
    "kisah":    dict(ex_r=0.60, ex_min=1600, ex_cap=8000, h4_base=2, h4_per=2500, viz_L=5000, tbl_L=99999, kr_nt=1, is_min=500, is_r=0.12, cards=False, kr_min=0),
}
TR_RATIO = 0.95       # panjang terjemah (huruf) >= 0.95 x panjang matan: terjemah harus utuh, bukan ringkasan
RK_LI = (3, 6)        # ringkasan inti 3-6 butir
MF_ROWS = lambda L: max(4, min(12, round(L / 800)))
TK_MIN = 200          # catatan takhrij bila ada hadits df/mw/la
Q_ITHAF = lambda Lith: 0 if Lith < 1500 else (1 if Lith < 6000 else 2)   # minimal kutipan Ithaf menurut panjang syarahnya

# ------------------------------------------------------------------ data
J = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
KIT = J["KITAB"]
U = {u["id"]: (k, u) for k in KIT for u in k["u"]}
ORDER = [u["id"] for k in KIT for u in k["u"]]
CSS = (ROOT / "style.css").read_text(encoding="utf-8")
VALID_SV = set(re.findall(r"\.(sv-[a-zA-Z0-9_-]+)", CSS))
TEXT_FILL_OK = {"sv-t", "sv-s", "sv-n", "sv-ar", "sv-acc-t", "sv-bad-t", "sv-q-t", "sv-gold-t"}
VOID = {'br', 'img', 'hr', 'rect', 'path', 'circle', 'line', 'ellipse', 'polygon', 'polyline', 'use', 'stop'}
FN = re.compile(r'<sup class="fn">(\d+)</sup>')

DIAC = re.compile(r'[ً-ٰٟـ]')
def nw(w):
    w = DIAC.sub('', w)
    w = re.sub('[أإآٱ]', 'ا', w)
    w = w.replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي').replace('ء', '')
    return re.sub(r'[^ء-ي]', '', w)
WORD = re.compile(r'[ء-يً-ٰٟـ]+')

def tag_balance(h):
    st, errs = [], []
    for m in re.finditer(r'<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*?(/?)>', h):
        close, name, selfc = m.group(1), m.group(2).lower(), m.group(3)
        if name in VOID or selfc: continue
        if not close: st.append(name)
        elif st and st[-1] == name: st.pop()
        else:
            errs.append('</%s>' % name)
            if name in st:
                while st and st[-1] != name: errs.append('<%s>' % st.pop())
                st.pop()
    return errs + ['<%s>' % t for t in st]

def text_len(h):
    return len(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h or '')).strip())

# ------------------------------------------------------------------ Ithaf (dimuat bila perlu)
ITH = None
def ithaf():
    global ITH
    if ITH is None:
        L = (ROOT / "sumber" / "ithaf.txt").read_text(encoding="utf-8").split("\n")
        PG = json.loads((ROOT / "sumber" / "ithaf-halaman.json").read_text(encoding="utf-8"))
        IX = json.loads((ROOT / "sumber" / "ithaf-index.json").read_text(encoding="utf-8"))["u"]
        W, LN = [], []
        for li, l in enumerate(L):
            if l.startswith('#META'): continue
            for m in WORD.findall(re.sub(r'PageV\d+P\d+|\bms\d+\b', ' ', l)):
                x = nw(m)
                if x: W.append(x); LN.append(li)
        G = collections.defaultdict(list)
        for i in range(len(W) - 4): G[tuple(W[i:i + 4])].append(i)
        ITH = (L, PG, IX, W, LN, G)
    return ITH

def ithaf_len(uid):
    if uid[:2] in ('00', '01'): return 0
    L, PG, IX, W, LN, G = ithaf()
    v = IX.get(uid)
    return sum(len(x) for x in L[v[0]:v[1]]) if v else 0

def find_quote(q):
    """Cocokkan kutipan (sudah dinormalisasi per kata) ke Ithaf. Kembalikan (rasio, [halaman])."""
    L, PG, IX, W, LN, G = ithaf()
    qw = [x for x in (nw(m) for m in WORD.findall(q)) if x]
    if len(qw) < 4: return 0, []
    best = (0, None)
    seen = set()
    for off in range(0, len(qw) - 3):
        for p in G.get(tuple(qw[off:off + 4]), [])[:400]:
            s = max(0, p - off)
            if s in seen: continue
            seen.add(s)
            win = W[s:s + len(qw) + 3]
            sm = difflib.SequenceMatcher(None, qw, win, autojunk=False)
            r = sum(b.size for b in sm.get_matching_blocks()) / len(qw)   # porsi kata kutipan yang ada di sumber, berurutan
            if r > best[0]: best = (r, s)
        if best[0] >= 0.98: break
    if best[1] is None: return 0, []
    s = best[1]
    pages = sorted({PG[LN[i]] for i in range(s, min(len(LN), s + len(qw))) if PG[LN[i]]},
                   key=lambda x: tuple(int(z) for z in x.split('/')))
    return best[0], pages

# ------------------------------------------------------------------ SVG (dari proyek Riyadh)
def svg_text_box(text, cls, el, tx, ty, anchor):
    t = re.sub(r"<[^>]+>", "", text or "")
    st_low = (el.attrib.get("style", "") or "").lower()
    m_fs = re.search(r"font-size\s*:\s*([\d.]+)\s*px", st_low)
    c = (cls or "").split()
    if m_fs: fs = float(m_fs.group(1))
    elif "sv-ar" in c: fs = 22.0
    elif "sv-t" in c: fs = 15.5
    elif "sv-s" in c or "sv-cn" in c: fs = 13.0
    elif "sv-n" in c: fs = 12.0
    else: fs = 13.0
    is_ar = "sv-ar" in c
    is_bold = ("sv-t" in c) or (el.attrib.get("font-weight", "") in ("600", "700", "bold"))
    extra_ls = (0.0 if re.search(r"letter-spacing\s*:\s*0", st_low) else 0.06 * fs) if "sv-n" in c else 0.0
    base = DIAC.sub("", t)
    w = 0.0
    if is_ar:
        for ch in base:
            if ch == " ": w += fs * 0.28
            elif ch in "اأإآرذدزوةء": w += fs * 0.38
            elif ch in "سشصض": w += fs * 0.70
            elif "؀" <= ch <= "ۿ": w += fs * 0.50
            else: w += fs * 0.55
    else:
        sc = 0.57 * (1.06 if is_bold else 1.0)
        for ch in base:
            if ch in " ilI1.,:;!'|()[]·-–": w += fs * sc * 0.52 + extra_ls
            elif ch in "MWm@—": w += fs * sc * 1.42 + extra_ls
            elif ch == "ﷺ": w += fs * 1.15
            elif "؀" <= ch <= "ۿ": w += fs * 0.52
            else: w += fs * sc + extra_ls
    if anchor == "middle": x0, x1 = tx - w / 2.0, tx + w / 2.0
    elif anchor == "end": x0, x1 = tx - w, tx
    else: x0, x1 = tx, tx + w
    asc = fs * (0.72 if is_ar else 0.76); desc = fs * (0.30 if is_ar else 0.24)
    return x0, x1, ty - asc, ty + desc, w

def check_svg(raw, where):
    out = []
    if re.search(r"#[0-9a-fA-F]{3,6}\b", raw): out.append("[HEX COLOR] %s" % where)
    try: root = ET.fromstring(raw)
    except Exception as e: return out + ["[SVG XML ERR] %s: %s" % (where, e)]
    vb = [float(x) for x in root.attrib.get("viewBox", "0 0 540 200").split()]
    vx, vy, vw, vh = vb
    shapes, texts = [], []
    def walk(el, dx=0.0, dy=0.0):
        m_tr = re.search(r"translate\(\s*([-\d.]+)\s*[,\s]\s*([-\d.]+)\s*\)", el.attrib.get("transform", ""))
        if m_tr: dx += float(m_tr.group(1)); dy += float(m_tr.group(2))
        tag = el.tag.split("}")[-1]; cs = el.attrib.get("class", "").split()
        for c in cs:
            if c not in VALID_SV: out.append("[UNKNOWN SVG CLS] %s: <%s class='%s'>" % (where, tag, c))
        if tag in ("rect", "circle", "ellipse", "path", "polygon", "line", "polyline"):
            if "sv-ar" in cs: out.append("[SHAPE SV-AR] %s" % where)
            if not cs and not ({"fill", "stroke", "style"} & set(el.attrib)): out.append("[SHAPE NO STYLE] %s <%s>" % (where, tag))
        if tag == "rect":
            rw, rh = float(el.attrib.get("width", 0)), float(el.attrib.get("height", 0))
            if rw >= 16 and rh >= 12 and not (rw >= vw * 0.96 and rh >= vh * 0.90):
                shapes.append(("rect", rw * rh, (float(el.attrib.get("x", 0)) + dx, float(el.attrib.get("y", 0)) + dy, rw, rh)))
        elif tag == "circle":
            r = float(el.attrib.get("r", 0))
            if r >= 12: shapes.append(("circle", math.pi * r * r, (float(el.attrib.get("cx", 0)) + dx, float(el.attrib.get("cy", 0)) + dy, r)))
        elif tag == "ellipse":
            rx, ry = float(el.attrib.get("rx", 0)), float(el.attrib.get("ry", 0))
            if rx >= 16 and ry >= 10: shapes.append(("ellipse", math.pi * rx * ry, (float(el.attrib.get("cx", 0)) + dx, float(el.attrib.get("cy", 0)) + dy, rx, ry)))
        elif tag == "text":
            if not (set(cs) & TEXT_FILL_OK) and not ({"fill", "style"} & set(el.attrib)): out.append("[TEXT NO FILL] %s" % where)
            s = "".join(el.itertext()).strip()
            if s: texts.append((s, el.attrib.get("class", ""), el, float(el.attrib.get("x", 0)) + dx, float(el.attrib.get("y", 0)) + dy, el.attrib.get("text-anchor", "start")))
        for ch in el: walk(ch, dx, dy)
    walk(root)
    boxes = []
    for s, cls, el, tx, ty, an in texts:
        x0, x1, y0, y1, ew = svg_text_box(s, cls, el, tx, ty, an)
        boxes.append((s, x0, x1, y0, y1))
        if x0 < vx + 1 or x1 > vx + vw - 1 or y0 < vy - 2 or y1 > vy + vh + 2:
            out.append("[TEXT OOB] %s: '%s'" % (where, s[:30]))
        enc = []
        for kind, area, p in shapes:
            if kind == "rect" and p[0] <= tx <= p[0] + p[2] and p[1] <= ty <= p[1] + p[3]: enc.append((area, kind, p))
            elif kind == "circle" and (tx - p[0]) ** 2 + (ty - p[1]) ** 2 <= p[2] ** 2: enc.append((area, kind, p))
            elif kind == "ellipse" and ((tx - p[0]) / p[2]) ** 2 + ((ty - p[1]) / p[3]) ** 2 <= 1: enc.append((area, kind, p))
        if enc:
            enc.sort(key=lambda z: z[0]); _, kind, p = enc[0]; ym = (y0 + y1) / 2
            if kind == "rect" and (x0 < p[0] + 3 or x1 > p[0] + p[2] - 3):
                out.append("[RECT OVERFLOW] %s: '%s'" % (where, s[:30]))
            elif kind == "circle" and max(math.hypot(x - p[0], y - p[1]) for x in (x0, x1) for y in (y0, ym, y1)) > p[2] - 2:
                out.append("[CIRCLE OVERFLOW] %s: '%s'" % (where, s[:30]))
            elif kind == "ellipse" and max(((x - p[0]) / p[2]) ** 2 + ((y - p[1]) / p[3]) ** 2 for x in (x0, x1) for y in (y0, ym, y1)) > 0.96:
                out.append("[ELLIPSE OVERFLOW] %s: '%s'" % (where, s[:30]))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if min(a[2], b[2]) - max(a[1], b[1]) > 3 and min(a[4], b[4]) - max(a[3], b[3]) > 3:
                out.append("[TEXT OVERLAP] %s: '%s' x '%s'" % (where, a[0][:20], b[0][:20]))
    return out

# ------------------------------------------------------------------ pemeriksaan
SEEN = {}

def check_unit(uid, S):
    k, u = U[uid]
    iss = []
    def bad(code, msg=''): iss.append('[%s] %s%s' % (code, uid, (': ' + msg) if msg else ''))
    raw = json.dumps(S, ensure_ascii=False)
    L = u['len']
    jn = S.get('jn') or u['jn']
    A = AMBANG.get(jn)
    if not A: bad('JN ERR', jn); return iss, {}
    for f in ('title', 'tr', 'rk', 'mf', 'mfn', 'ex', 'is'):
        if not S.get(f): bad('FIELD MISSING', f)
    for f in ('tr', 'rk', 'mf', 'ex', 'tk', 'kr', 'is', 'nt', 'mt'):
        if isinstance(S.get(f), str):
            tb = tag_balance(S[f])
            if tb: bad('HTML ERR', '%s %s' % (f, tb[:4]))
    if '<a href="#' in raw: bad('LINK ERR', 'jangan pakai <a href="#...">')
    if re.search(r'\btobat\b', raw, re.I): bad('EJAAN', "pakai 'taubat' (bukan 'tobat')")
    if S.get('title') and not (2 <= len(S['title'].split()) <= 9): bad('TITLE', '2–9 kata')
    # terjemah & pasangan paragraf Arab-Terjemah
    tr = S.get('tr', '')
    eff_mt = S.get('mt') or u['mt']
    if tr:
        tl = text_len(re.sub(r'<sup[^>]*>.*?</sup>', '', tr))
        if tl < TR_RATIO * L: bad('TR SHORT', 'terjemah %d huruf < %.2f x matan %d (harus utuh)' % (tl, TR_RATIO, L))
        nums = sorted(set(FN.findall(u['mt'])), key=int)
        if nums and sorted(set(FN.findall(tr)), key=int) != nums: bad('TR FN', 'penanda takhrij di tr harus %s' % nums)
        mt_ps = re.findall(r'<p\b[^>]*>.*?</p>', eff_mt, re.S)
        tr_ps = re.findall(r'<p\b[^>]*>.*?</p>', tr, re.S)
        if mt_ps and tr_ps and len(mt_ps) != len(tr_ps):
            bad('PAIR COUNT', 'jumlah <p> tr (%d) != matan (%d) — harus sepasang 1-ke-1' % (len(tr_ps), len(mt_ps)))
    # ringkasan inti
    rk = S.get('rk', '')
    if rk:
        if not rk.startswith('<ol class="rk">'): bad('RK FORMAT', 'harus <ol class="rk"><li>…</li></ol>')
        n = len(re.findall(r'<li\b', rk))
        if not (RK_LI[0] <= n <= RK_LI[1]): bad('RK COUNT', '%d butir (harus %d–%d)' % (n, *RK_LI))
    # kosakata
    mf = S.get('mf', '')
    if mf:
        if '<thead' in mf or '<tbody' in mf: bad('MF THEAD')
        if not mf.startswith('<table><tr><th>Lafaz</th><th>Arti</th><th>Keterangan</th></tr>'): bad('MF HDR', 'header harus Lafaz|Arti|Keterangan')
        trs = [t for t in re.findall(r'<tr[^>]*>(.*?)</tr>', mf, re.S) if '<td' in t]
        if S.get('mfn') != len(trs): bad('MFN ERR', 'mfn=%s baris=%d' % (S.get('mfn'), len(trs)))
        if len(trs) < MF_ROWS(L): bad('MF DEPTH', '%d baris < %d' % (len(trs), MF_ROWS(L)))
        sr = 0; ket = []
        for i, t in enumerate(trs, 1):
            tds = re.findall(r'<td[^>]*>(.*?)</td>', t, re.S)
            if len(tds) != 3: bad('MF COL', 'baris %d: %d kolom' % (i, len(tds))); continue
            sr += 'class="sr"' in tds[0]
            if 'class="lf"' not in tds[0]: bad('MF LF', 'baris %d tanpa <span class="lf">' % i)
            a = tds[1].strip()
            if a.startswith('<em>') and a.endswith('</em>'): bad('MF ARTI ITALIC', 'baris %d' % i)
            kl = text_len(tds[2]); ket.append(kl)
            if kl < 40: bad('MF KET SHORT', 'baris %d: %d huruf' % (i, kl))
        if trs and sr / len(trs) < 0.8: bad('MF SR LOW', 'tashrif/bentuk %d/%d baris (< 80%%)' % (sr, len(trs)))
        if ket and sum(ket) / len(ket) < 75: bad('MF KET AVG', 'rata-rata %d < 75' % (sum(ket) / len(ket)))
    # penjelasan
    ex = S.get('ex', '')
    prose = text_len(re.sub(r'<svg\b.*?</svg>', '', ex, flags=re.S))
    need = min(A['ex_cap'], max(A['ex_min'], int(A['ex_r'] * L)))
    if ex and prose < need: bad('EX SHORT', 'prosa %d < %d (jenis %s, L=%d)' % (prose, need, jn, L))
    h4 = re.findall(r'<h4>(\d+)\.\s', ex)
    need_h4 = A['h4_base'] + L // A['h4_per']
    if ex and len(h4) < need_h4: bad('H4 LOW', '%d subjudul bernomor < %d' % (len(h4), need_h4))
    if h4 and [int(x) for x in h4] != list(range(1, len(h4) + 1)): bad('H4 NUM', 'nomor <h4> harus 1, 2, 3, …')
    allh = ex + S.get('is', '') + S.get('kr', '') + S.get('nt', '') + S.get('tk', '')
    if ex and L >= A['viz_L'] and ex.count('class="viz"') < 1: bad('NO VIZ', 'L=%d >= %d' % (L, A['viz_L']))
    if ex and L >= A['tbl_L'] and allh.count('class="tbl') < 1: bad('NO TBL', 'L=%d >= %d' % (L, A['tbl_L']))
    # amaliah
    is_ = S.get('is', '')
    need_is = max(A['is_min'], int(A['is_r'] * L))
    if is_ and text_len(is_) < need_is: bad('IS SHORT', '%d < %d' % (text_len(is_), need_is))
    if is_ and A['cards'] and 'class="cards"' not in is_: bad('IS CARDS', 'jenis %s wajib .cards' % jn)
    # miskonsepsi
    nt = S.get('nt', '')
    if A['kr_nt']:
        if 'class="nb nb-k"' not in nt or nt.count('class="kr"') < A['kr_nt']:
            bad('NT WEAK', 'butuh <section class="nb nb-k"> dengan >= %d .kr' % A['kr_nt'])
    # catatan kritis
    if A['kr_min'] and text_len(S.get('kr', '')) < A['kr_min']: bad('KR SHORT', 'jenis %s: catatan kritis >= %d huruf' % (jn, A['kr_min']))
    # takhrij: audit derajat (dk) wajib agar badge popup akurat; catatan takhrij (tk) opsional
    dk = S.get('dk') or {}
    if u['fn']:
        miss = [str(n['n']) for n in u['fn'] if str(n['n']) not in dk]
        if miss: bad('DK MISSING', 'derajat belum diperiksa untuk takhrij %s (isi "dk": {"n": "kode"})' % ','.join(miss))
    # kutipan Ithaf
    nq = 0
    for f, h in S.items():
        if not isinstance(h, str): continue
        for m in re.finditer(r'<figure class="dalil"><p class="dq" lang="ar">(.*?)</p><figcaption>.*?</figcaption><cite>(.*?)</cite></figure>', h, re.S):
            nq += 1
            q, cite = m.group(1), m.group(2)
            if 'Ithaf' not in cite: bad('QUOTE SRC', 'kotak kutipan hanya dari Ithaf (sumber/): cite=%s' % cite); continue
            r, pages = find_quote(q)
            if r < 0.9: bad('QUOTE MISMATCH', '%s rasio %.2f: %s' % (f, r, re.sub(r'\s+', ' ', q)[:60]))
            else:
                cp = re.findall(r'(\d+)/(\d+)', cite)
                okp = any(abs(int(p.split('/')[1]) - int(c[1])) <= 1 and p.split('/')[0] == c[0] for c in cp for p in pages)
                if not cp or not okp: bad('PAGE MISMATCH', '%s cite=%s, ditemukan di %s' % (f, cite, pages[:3]))
        for sm in re.finditer(r'<svg\b.*?</svg>', h, re.S):
            iss += check_svg(sm.group(0), '%s.%s' % (uid, f))
    need_q = Q_ITHAF(ithaf_len(uid)) if (ex and uid[:2] not in ('00', '01')) else 0
    if jn == 'hakikat' and need_q: need_q = max(need_q, 2) if ithaf_len(uid) >= 4000 else need_q
    if nq < need_q: bad('ITHAF LOW', '%d kutipan Ithaf < %d' % (nq, need_q))
    # anti-boilerplate
    for p in re.findall(r'<p>(.*?)</p>', ex + is_ + nt + S.get('kr', ''), re.S):
        t = re.sub(r'\s+', ' ', p).strip()
        if len(t) > 130:
            if t in SEEN and SEEN[t] != uid: bad('BOILERPLATE', 'sama dengan %s: %s' % (SEEN[t], t[:60]))
            else: SEEN[t] = uid
    return iss, {'jn': jn, 'L': L, 'ex': prose, 'need': need, 'q': nq}

def check_kitab(kn, lengkap):
    iss = []
    f = SY / ('%02d' % kn) / 'kitab.json'
    k = KIT[kn]
    if not f.exists():
        return ['[KITAB MISSING] %02d/kitab.json' % kn]
    S = json.loads(f.read_text(encoding='utf-8'))
    if S.get('kn') != kn: iss.append('[KITAB KN] %02d' % kn)
    if not S.get('id') or len(S['id']) < 6: iss.append('[KITAB ID] %02d: judul Indonesia kitab' % kn)
    intro = S.get('intro', '')
    pm = re.search(r'<div class="peta">(.*?)</div>\s*$', intro, re.S)
    if not pm: iss.append('[PETA ERR] %02d: intro harus ditutup <div class="peta">' % kn)
    elif "<b>" not in pm.group(1) or "<small>" not in pm.group(1) or "<br" in pm.group(1) or "<strong>" in pm.group(1):
        iss.append('[PETA FORMAT] %02d: .peta memakai <div class="cNs"><b>…</b><small>…</small></div>' % kn)
    if text_len(intro) < 1200: iss.append('[INTRO SHORT] %02d: %d < 1200' % (kn, text_len(intro)))
    if not S.get('ks', '').startswith('<ol class="ksl">'): iss.append('[KS ERR] %02d: ks diawali <ol class="ksl">' % kn)
    hd = S.get('hd') or {}
    miss = [str(h['i']) for h in k['heads'] if str(h['i']) not in hd]
    if miss: iss.append('[HD MISSING] %02d: terjemah judul bab/bayan belum ada untuk indeks %s' % (kn, ','.join(miss[:20])))
    for fk in ('intro', 'ks'):
        tb = tag_balance(S.get(fk, ''))
        if tb: iss.append('[HTML ERR] %02d/kitab.json %s: %s' % (kn, fk, tb[:4]))
    if lengkap:
        have = {p.stem for p in (SY / ('%02d' % kn)).glob('[0-9][0-9]-[0-9][0-9][0-9].json')}
        miss = [u['id'] for u in k['u'] if u['id'] not in have]
        if miss: iss.append('[UNIT MISSING] %02d: %d unit belum ada: %s' % (kn, len(miss), ', '.join(miss[:15])))
    return iss

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args: print(__doc__); sys.exit(0)
    a = args[0]
    uids, kitabs = [], []
    if re.fullmatch(r'\d+', a):
        kn = int(a); kitabs = [kn]
        uids = [p.stem for p in sorted((SY / ('%02d' % kn)).glob('[0-9][0-9]-[0-9][0-9][0-9].json'))]
    else:
        m = re.fullmatch(r'(\d\d-\d\d\d)(?:\.\.(\d\d-\d\d\d))?', a)
        if not m or m.group(1) not in U: print('Argumen tidak dikenal:', a); sys.exit(2)
        i0 = ORDER.index(m.group(1)); i1 = ORDER.index(m.group(2)) if m.group(2) else i0
        uids = ORDER[i0:i1 + 1]
    total = 0
    for kn in kitabs:
        for x in check_kitab(kn, '--lengkap' in sys.argv):
            print('  ' + x); total += 1
    for uid in uids:
        f = SY / uid[:2] / (uid + '.json')
        if not f.exists():
            print('  [MISSING FILE] syarah/%s/%s.json' % (uid[:2], uid)); total += 1; continue
        try:
            S = json.loads(f.read_text(encoding='utf-8'))
        except Exception as e:
            print('  [JSON ERR] %s: %s' % (uid, e)); total += 1; continue
        if S.get('id') != uid:
            print('  [ID ERR] %s: "id" harus "%s"' % (uid, uid)); total += 1; continue
        iss, info = check_unit(uid, S)
        for x in iss: print('  ' + x)
        total += len(iss)
        if info:
            print('%s: %-8s L=%5d ex=%5d/%5d q=%d | %d issues' % (uid, info['jn'], info['L'], info['ex'], info['need'], info['q'], len(iss)))
    print('\nSUMMARY %s (%d unit): TOTAL ISSUES: %d' % (a, len(uids), total))
    sys.exit(1 if total else 0)

if __name__ == '__main__':
    main()
