#!/usr/bin/env python3
"""Bangun kerangka data.json Ihya 'Ulumiddin dari dua versi teks OpenITI.

  python3 sumber/parse.py

Sumber (di folder ini):
  ihya-jk.txt        matan + takhrij al-'Iraqi inline (dipisah tanda "+"), tanpa judul yang rapi
  ihya-syamilah.txt  matan Dar al-Ma'rifah dengan judul bertingkat (### || kitab, ||| bab, |||| bayan, ||||| sub)

Cara kerja:
  1. JK diurai jadi aliran: paragraf matan, segmen takhrij, penanda halaman PageVxxPyyy.
  2. Judul-judul Syamilah dicari posisinya di JK lewat 6 kata pertama sesudah judul (dinormalkan).
     Sisa judul yang ikut tertulis di JK sebelum posisi itu dibuang.
  3. Teks dipotong per judul (bagian). Bagian panjang dipecah jadi beberapa unit (target ±4.000 huruf).
  4. Tiap unit: matan HTML dengan <sup class="fn">n</sup> di tempat takhrij al-'Iraqi, daftar takhrij
     + tebakan derajat, halaman cetakan, tebakan jenis bayan.
Hasil: ../data.json dan laporan ringkas (judul yang gagal dicocokkan, segmen takhrij yang dicurigai).
"""
import json, os, re, sys, signal, difflib, collections
if hasattr(signal, 'SIGPIPE'): signal.signal(signal.SIGPIPE, signal.SIG_DFL)
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

RUBU = [
    {"ar": "ربع العبادات", "id": "Rub' al-'Ibadat", "dari": 1, "sampai": 10},
    {"ar": "ربع العادات", "id": "Rub' al-'Adat", "dari": 11, "sampai": 20},
    {"ar": "ربع المهلكات", "id": "Rub' al-Muhlikat", "dari": 21, "sampai": 30},
    {"ar": "ربع المنجيات", "id": "Rub' al-Munjiyat", "dari": 31, "sampai": 40},
]
KITAB_ID = [
    "Muqaddimah al-Ghazali",
    "Kitab al-'Ilm", "Kitab Qawa'id al-'Aqa'id", "Kitab Asrar ath-Thaharah", "Kitab Asrar ash-Shalah",
    "Kitab Asrar az-Zakah", "Kitab Asrar ash-Shaum", "Kitab Asrar al-Hajj", "Kitab Adab Tilawat al-Qur'an",
    "Kitab al-Adzkar wad-Da'awat", "Kitab Tartib al-Awrad",
    "Kitab Adab al-Akl", "Kitab Adab an-Nikah", "Kitab Adab al-Kasb wal-Ma'asy", "Kitab al-Halal wal-Haram",
    "Kitab Adab al-Ulfah wal-Ukhuwwah", "Kitab Adab al-'Uzlah", "Kitab Adab as-Safar", "Kitab Adab as-Sama' wal-Wajd",
    "Kitab al-Amr bil-Ma'ruf wan-Nahy 'anil-Munkar", "Kitab Adab al-Ma'isyah wa Akhlaq an-Nubuwwah",
    "Kitab Syarh 'Aja'ib al-Qalb", "Kitab Riyadhat an-Nafs", "Kitab Kasr asy-Syahwatain", "Kitab Afat al-Lisan",
    "Kitab Dzamm al-Ghadhab wal-Hiqd wal-Hasad", "Kitab Dzamm ad-Dunya", "Kitab Dzamm al-Bukhl wa Hubb al-Mal",
    "Kitab Dzamm al-Jah war-Riya'", "Kitab Dzamm al-Kibr wal-'Ujb", "Kitab Dzamm al-Ghurur",
    "Kitab at-Taubah", "Kitab ash-Shabr wasy-Syukr", "Kitab al-Khauf war-Raja'", "Kitab al-Faqr waz-Zuhd",
    "Kitab at-Tauhid wat-Tawakkul", "Kitab al-Mahabbah wasy-Syauq wal-Uns war-Ridha", "Kitab an-Niyyah wal-Ikhlash wash-Shidq",
    "Kitab al-Muraqabah wal-Muhasabah", "Kitab at-Tafakkur", "Kitab Dzikr al-Maut wa Ma Ba'dahu",
]
TARGET = 4000      # panjang unit yang dituju (huruf matan, tanpa takhrij)
SINGLE_MAX = 5600  # bagian sampai sepanjang ini tidak dipecah

# ---------------------------------------------------------------- normalisasi
DIAC = re.compile(r'[ً-ٰٟـ]')
def nw(w):
    w = DIAC.sub('', w)
    w = re.sub('[أإآٱ]', 'ا', w)
    w = w.replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي').replace('ء', '')
    return re.sub(r'[^ء-ي]', '', w)
WORD = re.compile(r'[ء-يً-ٰٟـ]+')

def body(fn):
    return open(os.path.join(HERE, fn), encoding='utf-8').read().split('#META#Header#End#', 1)[1]

# ---------------------------------------------------------------- 1. aliran JK
TKW = re.compile(r'أخرجه|أخرجها|أخرجاه|رواه|متفق عليه|لم أجد|لم أر|لم أقف|لا أصل|بإسناد|من حديث|من رواية|تقدم')
def is_takhrij(s):
    t = re.sub(r'PageV\d+P\d+', '', s).strip()
    t = re.sub(r'^(#\s*\|?[^\n]*\n)+', '', t) if t.startswith('#') and not re.match(r'#\s*حديث', t) else t
    t = t.lstrip('# ').strip()
    if t.startswith('حديث') or t.startswith('حدث '):
        return True
    return len(t) < 700 and bool(re.search(r'أخرجه|أخرجها|أخرجاه|متفق عليه|لم أجد له|لم أر له|لا أصل له', t)) \
        and not re.match(r'(و?قال|و?كان|و?روي?|قيل)\s', t)

def sham_grams():
    b = body('ihya-syamilah.txt')
    b = re.sub(r'\n~~', ' ', b)
    G = set()
    for l in b.split('\n'):
        if l.startswith('###'): continue
        l = l.split('//')[0]
        w = [x for x in (nw(m) for m in WORD.findall(l)) if x]
        # paragraf yang tampak seperti takhrij yang tercampur di Syamilah tidak dihitung
        if re.search(r'أخرجه|متفق عليه|لم أجد له', l) and len(w) < 200: continue
        G.update(tuple(w[i:i + 6]) for i in range(len(w) - 5))
    return G

def ithaf_paren_words():
    """Kata-kata matan Ihya yang dikutip az-Zabidi di dalam kurung (...) di Ithaf, dengan nomor baris."""
    lines = open(os.path.join(HERE, 'ithaf.txt'), encoding='utf-8').read().split('\n')
    out = []  # (kata_normal, baris)
    depth = 0
    for li, l in enumerate(lines):
        if l.startswith('#META'): continue
        l = re.sub(r'PageV\d+P\d+|\bms\d+\b', ' ', l)
        if l.startswith('~~'): l = l[2:]
        elif l.startswith('# '): l = l[2:]
        for tok in re.findall(r'\(|\)|[\u0621-\u064A\u064B-\u065F\u0670\u0640]+', l):
            if tok == '(':
                depth = 1
            elif tok == ')':
                depth = 0
            elif depth:
                w = nw(tok)
                if w: out.append((w, li))
    return out

def matan_grams():
    G = sham_grams()
    W = [w for w, _ in ithaf_paren_words()]
    G.update(tuple(W[i:i + 6]) for i in range(len(W) - 5))
    return G

def split_swallowed(tk, G):
    """Takhrij panjang yang ekornya ternyata matan (6-gramnya ada di Syamilah): kembalikan (takhrij, matan)."""
    ms = [m for m in WORD.finditer(tk) if nw(m.group(0))]
    w = [nw(m.group(0)) for m in ms]
    n = len(w) - 5
    if n < 30: return tk, ''
    hit = [tuple(w[i:i + 6]) in G for i in range(n)]
    best, bs = None, None
    tot_hit = sum(hit)
    pre = 0
    for s_ in range(5, n - 14):
        pre += hit[s_ - 1] if s_ else 0
        cost = pre + ((n - s_) - (tot_hit - pre))
        if bs is None or cost < bs:
            best, bs = s_, cost
    # cara 2: potong sesudah frasa penutup takhrij (تقدم / أخرجه ... من حديث فلان / بإسناد ضعيف ...)
    for m in re.finditer(r'تقدم|سيأتي|من حديث|من رواية|بإسناد|إسناده|متفق عليه|ضعيف|صحيح|حسن|لم أجد|لم أره|لا أصل', tk):
        wi = next((i for i, x in enumerate(ms) if x.start() >= m.end()), None)
        if wi is None: break
        for c in range(wi, min(wi + 9, len(ms) - 20)):
            suf = hit[c:]
            if len(suf) >= 20 and sum(suf) / len(suf) > 0.75 and not TKW.search(tk[ms[c].start():ms[min(c + 15, len(ms) - 1)].end()]):
                return tk[:ms[c].start()], tk[ms[c].start():]
    if best is None: return tk, ''
    after = hit[best:]; before = hit[:best]
    pre_txt = tk[:ms[best].start()] if best < len(ms) else tk
    if len(after) >= 12 and sum(after) / len(after) > 0.6 and (sum(before) / max(1, len(before))) < 0.5 \
            and TKW.search(pre_txt):
        cut = ms[best].start()
        return tk[:cut], tk[cut:]
    return tk, ''

def load_koreksi():
    f = os.path.join(HERE, 'koreksi.json')
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}

def gram_ratio(t, G):
    w = [x for x in (nw(m) for m in WORD.findall(t)) if x]
    n = len(w) - 5
    return (sum(tuple(w[i:i + 6]) in G for i in range(n)) / n) if n > 0 else 0

def jk_stream():
    G = matan_grams()
    KOR = load_koreksi()
    PISAH = [x['di'] for x in KOR.get('pisah', [])]
    BUKAN = [x['awal'] for x in KOR.get('bukan_takhrij', [])]
    b = body('ihya-jk.txt')
    b = re.sub(r'\n~~', ' ', b)
    b = re.sub(r'\s*\bms\d+\b\s*', ' ', b)
    seg = b.split('+')
    iraqi_intro = seg[1]
    seg = [seg[0]] + seg[2:]
    out = []   # list of ('m', text) / ('t', text)
    flagged = []
    for s in seg:
        tkq = is_takhrij(s)
        if tkq and any(b in s for b in BUKAN):
            tkq = False   # sebenarnya matan (tanda + di JK bergeser)
            flagged.append('jadi-matan: ' + s.strip()[:60])
        if tkq:
            # takhrij yang "menelan" matan: potong di awal paragraf baru
            m = re.search(r'\n#', s)
            if m and len(s) - m.start() > 150:
                tk, rest = s[:m.start()], s[m.start():]
                flagged.append(tk[:80])
            else:
                tk, rest = s, ''
            for d in PISAH:
                m = re.search(r'\s+'.join(map(re.escape, d.split())), tk)
                if m and m.start() > 0:
                    tk, rest = tk[:m.start()], tk[m.start():] + rest
            if len(tk) > 400:
                tk2, back = split_swallowed(tk, G)
                if back:
                    flagged.append('ekor-matan: ' + tk2[:60])
                    tk, rest = tk2, back + rest
            pgs = re.findall(r'PageV\d+P\d+', tk)
            tk = re.sub(r'PageV\d+P\d+', ' ', tk)
            tk = re.sub(r'\n#\s*\|?', ' ', tk)
            out.append(('t', re.sub(r'\s+', ' ', tk).strip()))
            for p in pgs:
                out.append(('m', ' %s ' % p))
            if rest:
                out.append(('m', rest))
        else:
            out.append(('m', s))
    # takhrij yang ditulis sebagai paragraf sendiri ("# حديث ... أخرجه ...") tanpa tanda +
    out2 = []
    for k, s in out:
        if k == 't':
            out2.append((k, s)); continue
        parts = re.split(r'(\n#[^\n]*)', s)
        buf = ''
        for p in parts:
            pl = p.lstrip('\n# |').strip()
            if p.startswith('\n#') and pl.startswith('حديث ') and len(pl) < 1200 and TKW.search(pl):
                if buf: out2.append(('m', buf)); buf = ''
                pgs = re.findall(r'PageV\d+P\d+', pl)
                out2.append(('t', re.sub(r'\s+', ' ', re.sub(r'PageV\d+P\d+', ' ', pl)).strip()))
                for pg in pgs: out2.append(('m', ' %s ' % pg))
            else:
                buf += p
        if buf: out2.append(('m', buf))
    return out2, iraqi_intro, flagged

def build_ms(stream):
    """Gabung jadi satu string matan MS: takhrij -> \x01n\x01, paragraf -> \n, judul JK '# |' -> paragraf biasa."""
    TK = []
    parts = []
    for k, s in stream:
        if k == 't':
            if len(re.sub(r'^حديث\s*', '', s).strip()) < 4:
                continue   # sisa tanda + tanpa isi
            parts.append('\x01%d\x01' % len(TK)); TK.append(s)
        else:
            s = re.sub(r'(^|\n)#[ \t]*\|?[ \t]*', '\n', s)
            parts.append(s)
    ms = ''.join(parts)
    ms = re.sub(r'[ \t]+', ' ', ms)
    return ms, TK

# ---------------------------------------------------------------- 2. judul Syamilah
def sham_headings():
    KOR = load_koreksi()
    PISAH_J = KOR.get('pisah_judul', [])
    RAPI_J = {x['dari']: x['ke'] for x in KOR.get('rapikan_judul', [])}
    b = body('ihya-syamilah.txt')
    b = re.sub(r'\n~~', ' ', b)
    b = re.sub(r'\s*\bms\d+\b\s*', ' ', b)
    raw_lines = b.split('\n')
    lines = []
    for l in raw_lines:
        m = re.match(r'^(### \|{2,}\s*)(.*)$', l)
        if not m:
            lines.append(l); continue
        pref, rest = m.group(1), m.group(2)
        extra = None
        if '#' in rest:
            rest, extra = rest.split('#', 1)
        else:
            for pj in PISAH_J:
                if pj['awal'] in rest and pj['di'] in rest:
                    idx = rest.index(pj['di'])
                    rest, extra = rest[:idx], rest[idx:]
                    break
        rest_clean = re.sub(r'PageV\d+P\d+', '', rest).strip()
        if rest_clean in RAPI_J:
            rest = RAPI_J[rest_clean]
        lines.append(pref + rest.strip())
        if extra is not None and extra.strip():
            lines.append('# ' + extra.strip())
    H = []
    for i, l in enumerate(lines):
        m = re.match(r'^### (\|+)\s*(.*)$', l)
        if not m: continue
        lv = len(m.group(1))
        if lv < 2: continue
        title = re.sub(r'PageV\d+P\d+', '', m.group(2)).strip()
        # kata sesudah judul
        fol = []
        j = i + 1
        while j < len(lines) and len(fol) < 60:
            if not lines[j].startswith('###'):
                t = re.sub(r'PageV\d+P\d+|\(\d+\)|@Q[BE]@', ' ', lines[j])
                t = t.split('//')[0]
                fol += [x for x in (nw(w) for w in WORD.findall(t)) if x]
            j += 1
        H.append({'lv': lv, 'ar': title, 'fol': fol, 'hw': [x for x in (nw(w) for w in WORD.findall(title)) if x]})
    return H

# ---------------------------------------------------------------- 3. penyelarasan
def align(ms, H):
    toks = [(m.start(), m.end(), nw(m.group(0))) for m in WORD.finditer(ms)]
    toks = [t for t in toks if t[2]]
    NW = [t[2] for t in toks]
    G = collections.defaultdict(list)
    N = 6
    for i in range(len(NW) - N):
        G[tuple(NW[i:i + N])].append(i)
    cur = 0
    res = []
    for h in H:
        found = None
        for off in range(0, 36, 3):
            key = tuple(h['fol'][off:off + N])
            if len(key) < N: break
            for p in G.get(key, []):
                if p >= cur and p - cur < 400000:
                    found = max(cur, p - off); break
            if found is not None: break
        if found is None:
            res.append(None); continue
        # buang sisa judul yang tertulis di JK tepat sebelum posisi ini
        hw = h['hw']
        start = found
        if hw:
            lo = max(cur, found - len(hw) - 3)
            win = NW[lo:found]
            sm = difflib.SequenceMatcher(None, win, hw, autojunk=False)
            blocks = [b for b in sm.get_matching_blocks() if b.size]
            matched = sum(b.size for b in blocks)
            if blocks and matched >= max(1, int(len(hw) * 0.6)):
                start = lo + blocks[0].a
        res.append((start, found))
        cur = found
    return toks, res

# ---------------------------------------------------------------- 4. unit
def _w(*terms):
    """Istilah sebagai kata utuh; boleh berawalan و/ف/ب dan berakhiran ه/ها/ا."""
    return r'(?<![\u0621-\u064A])(?:[وفب])?(?:%s)(?:ه|ها|ا)?(?![\u0621-\u064A])' % '|'.join(terms)
DER = [
    ('sh', r'متفق عليه|الشيخان|أخرجه البخاري|أخرجه مسلم|رواه البخاري|رواه مسلم|في الصحيحين|أخرجاه|للشيخين|رجال الصحيح|' + _w('صحيح', 'صحح', 'ثقات')),
    ('hs', _w('حسن', 'جيد') + r'|لا بأس به'),
    ('df', _w('ضعيف', 'ضعفه', 'ضعف', 'منكر', 'مرسل', 'منقطع', 'لين', 'مجهول', 'متروك', 'ضعيفة', 'واه', 'واهي')),
    ('mw', _w('موضوع', 'كذاب', 'وضاع')),
    ('mq', _w('موقوف')),
]
LA = r'لا أصل له|لم أجد له أصلا|لم أر له أصلا|لم أجده|لم أقف عليه|لم أره|ليس له أصل|لم أجد له إسنادا'
def derajat(t):
    """Tebakan kasar dari kalimat al-'Iraqi (kode: sh shahih, hs hasan, df dha'if, mw maudhu',
    mq mauquf, la tidak ditemukan asalnya, rj rujukan ke takhrij sebelumnya, tq hanya sumber).
    Penanda yang muncul paling awal yang dipakai, karena al-'Iraqi menyebut sumber pokok lebih dulu.
    Ditimpa oleh 'dk' di file syarah bila keliru."""
    for m in re.finditer(LA, t):
        # "لم أجده مرفوعا / بهذا اللفظ / هكذا" = hanya versi itu yang tidak ditemukan, bukan tanpa asal
        if not re.match(r'\s*(مرفوعا|بهذا|هكذا|بلفظ|من حديث|من قول|إلا)', t[m.end():m.end() + 14]):
            return 'la'
    best = None
    for k, rx in DER:
        m = re.search(rx, t)
        if m and (best is None or m.start() < best[1]):
            best = (k, m.start())
    if best:
        return best[0]
    if re.search(r'تقدم|سيأتي', t):
        return 'rj'
    return 'tq'

_SRC = re.compile(r'أخرجه|أخرجاه|أخرجها|أخرجهما|رواه|روى|متفق عليه|الشيخان|لم أجد|لم أر|لم أقف|لا أصل|تقدم|سيأتي|ليس له أصل')
def derajat(t, _inner=derajat):
    """Lewati lafaz hadits yang dikutip di awal ("حديث ..."), nilai mulai dari kata sumber pertama."""
    t = t.replace('ى ', 'ي ').replace('ى\n', 'ي\n')
    if t.endswith('ى'): t = t[:-1] + 'ي'
    m = _SRC.search(t)
    return _inner(t[m.start():] if m else t)

def to_html(txt, tkmap):
    """txt: teks matan dengan \x01i\x01; tkmap: index takhrij global -> nomor lokal."""
    paras = [p.strip() for p in txt.split('\n') if p.strip()]
    out = []
    for p in paras:
        p = re.sub(r'@QB@\s*', '﴿', p)
        p = re.sub(r'\s*@QE@', '﴾', p)
        p = p.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        p = re.sub(r'\s*\x01(\d+)\x01', lambda m: '<sup class="fn">%d</sup>' % tkmap[int(m.group(1))], p)
        p = re.sub(r'﴿([^﴾]*)﴾', r'<span class="q">﴿\1﴾</span>', p)
        p = re.sub(r'\s+', ' ', p).strip()
        if re.sub(r'<[^>]+>', '', p).strip():
            out.append('<p>%s</p>' % p)
        elif out:  # paragraf berisi penanda saja -> tempel ke paragraf sebelumnya
            out[-1] = out[-1][:-4] + p + '</p>'
    return ''.join(out)

def plain_len(t):
    return len(re.sub(r'\x01\d+\x01|PageV\d+P\d+|\s+', ' ', t).strip())

def split_section(t):
    L = plain_len(t)
    if L <= SINGLE_MAX:
        return [t]
    n = max(2, round(L / TARGET))
    paras = re.split(r'(?<=\n)', t)
    # potongan di batas paragraf; paragraf raksasa dipecah di batas kalimat/takhrij
    pieces = []
    for p in paras:
        if plain_len(p) > TARGET * 1.3:
            sub = re.split(r'(?<=\x01) |(?<=[.؟!]) ', p)
            acc = ''
            for s in sub:
                acc += s + ' '
                if plain_len(acc) >= TARGET * 0.8:
                    pieces.append(acc); acc = ''
            if acc: pieces.append(acc)
        else:
            pieces.append(p)
    goal = L / n
    out, acc = [], ''
    for p in pieces:
        if acc and plain_len(acc) + plain_len(p) / 2 > goal and len(out) < n - 1:
            out.append(acc); acc = ''
        acc += p
    if acc:
        if out and plain_len(acc) < 900:
            out[-1] += acc
        else:
            out.append(acc)
    return out

def guess_jenis(kn, heads, plain, nhad):
    h = ' '.join(heads)
    if re.search(r'فضيلة|فضل|فضائل|الشواهد|شواهد', h) or (nhad and len(plain) / nhad < 500):
        return 'fadhilah'
    kis = len(re.findall(r'حكي|يحكى|حكاية|وحكي|قصة|وروي أن|ويروى', plain))
    if kis >= 4:
        return 'kisah'
    if kn in (3, 4, 5, 6, 7) or re.search(r'كيفية|شروط|سنن|آداب|واجبات|أركان|مكروه', h):
        return 'fiqh'
    return 'hakikat'

def main():
    stream, iraqi_intro, flagged = jk_stream()
    ms, TK = build_ms(stream)
    H = sham_headings()
    toks, res = align(ms, H)
    fails = [(i, h['lv'], h['ar'][:60]) for i, (h, r) in enumerate(zip(H, res)) if r is None]

    # titik potong (posisi huruf di ms); judul tanpa posisi menumpang ke posisi judul berikutnya yang ketemu
    cuts = []
    nxt = None
    for i in range(len(H) - 1, -1, -1):
        if res[i] is not None:
            nxt = res[i]
        cuts.append(nxt)
    cuts.reverse()
    END = len(ms)
    def cpos(r, which):
        if r is None: return END
        w = r[0] if which == 0 else r[1]
        return toks[w][0] if w < len(toks) else END

    # bagian: (kitab, jalur judul, teks)
    sections = []
    first = cpos(cuts[0], 0) if cuts else END
    sections.append({'kn': 0, 'h': None, 'txt': ms[:first]})
    kn = 0
    for i, h in enumerate(H):
        if h['lv'] == 2:
            kn += 1
        a = cpos(cuts[i], 1)  # teks mulai sesudah judul
        b = cpos(cuts[i + 1], 0) if i + 1 < len(H) else END
        if b < a: b = a
        sections.append({'kn': kn, 'h': i, 'txt': ms[a:b]})

    # halaman: PageVxxPyyy = akhir halaman
    def pages_in(t):
        return re.findall(r'PageV(\d+)P(\d+)', t)

    KITAB = []
    for k in range(0, 41):
        rb = next((r for r, R in enumerate(RUBU, 1) if R['dari'] <= k <= R['sampai']), 0)
        KITAB.append({'kn': k, 'rb': rb, 'ar': '', 'id': KITAB_ID[k], 'heads': [], 'u': []})
    KITAB[0]['ar'] = 'مقدمة المصنف'
    stack = {}
    last_page = (1, 1)
    gi = collections.Counter()
    tk_used = 0
    for s in sections:
        K = KITAB[s['kn']]
        hpath = None
        if s['h'] is not None:
            h = H[s['h']]
            if h['lv'] == 2:
                K['ar'] = re.sub(r'\s+', ' ', h['ar']).strip()
                hidx = None
            else:
                K['heads'].append({'i': len(K['heads']), 'lv': h['lv'] - 2, 'ar': re.sub(r'\s+', ' ', h['ar']).strip()})
                hidx = len(K['heads']) - 1
            stack[h['lv']] = hidx
            for l in list(stack):
                if l > h['lv']: del stack[l]
            hpath = hidx
        txt = s['txt']
        if not plain_len(txt):
            continue
        for part in split_section(txt):
            if plain_len(part) < 25 and not re.search(r'\x01', part):
                continue
            gi[s['kn']] += 1
            uid = '%02d-%03d' % (s['kn'], gi[s['kn']])
            ids = [int(x) for x in re.findall(r'\x01(\d+)\x01', part)]
            tkmap = {g: n for n, g in enumerate(ids, 1)}
            pgs = pages_in(part)
            pg0 = '%d/%d' % (last_page[0], last_page[1])
            if pgs:
                v, p = int(pgs[-1][0]), int(pgs[-1][1])
                last_page = (v, p + 1)
                # halaman akhir unit = halaman tempat teks terakhir berada
                tail = part[part.rfind('PageV'):]
                pg1 = '%d/%d' % (v, p + 1) if plain_len(re.sub(r'PageV\d+P\d+', '', tail)) > 20 else '%d/%d' % (v, p)
            else:
                pg1 = pg0
            clean = re.sub(r'\s*PageV\d+P\d+\s*', ' ', part)
            mt = to_html(clean, tkmap)
            plain = re.sub(r'\s+', ' ', re.sub(r'<sup[^>]*>.*?</sup>|<[^>]+>', ' ', mt)).strip()
            fn = [{'n': n, 'h': TK[g], 'd': derajat(TK[g])} for n, g in enumerate(ids, 1)]
            tk_used += len(fn)
            heads = [K['heads'][hpath]['ar']] if hpath is not None else []
            K['u'].append({'id': uid, 'hp': hpath, 'pg': pg0 if pg0 == pg1 else pg0 + '–' + pg1,
                           'mt': mt, 'fn': fn, 'len': len(plain), 'jn': guess_jenis(s['kn'], heads + [K['ar']], plain, len(fn)),
                           'tar': ' '.join(plain.split()[:7])})

    J = {'meta': {'judul': 'إحياء علوم الدين', 'sumber': 'OpenITI: 0505Ghazali.IhyaCulumDin JK000001 (matan + takhrij al-\'Iraqi) & Shamela0009472 (judul), Dar al-Ma\'rifah',
                  'iraqi_muqaddimah': re.sub(r'\s+', ' ', re.sub(r'PageV\d+P\d+|#\s*\|?', ' ', iraqi_intro)).strip()},
         'RUBU': RUBU, 'KITAB': KITAB}
    # penjaga: unit yang sudah punya file syarah tidak boleh bergeser (awal matan & jumlah takhrij harus sama)
    old_f = os.path.join(ROOT, 'data.json')
    if os.path.exists(old_f) and '--paksa' not in sys.argv:
        import glob
        old = {u['id']: u for K in json.load(open(old_f, encoding='utf-8'))['KITAB'] for u in K['u']}
        new = {u['id']: u for K in KITAB for u in K['u']}
        bad = []
        for f in glob.glob(os.path.join(ROOT, 'syarah', '[0-9][0-9]', '[0-9][0-9]-[0-9][0-9][0-9].json')):
            uid = os.path.basename(f)[:-5]
            o, n = old.get(uid), new.get(uid)
            if not o or not n or o['tar'] != n['tar'] or len(o['fn']) != len(n['fn']):
                bad.append(uid)
        if bad:
            print('DIBATALKAN: unit yang sudah disyarah akan bergeser/berubah: %s' % ', '.join(sorted(bad)[:30]))
            print('data.json lama tidak diubah. Batasi koreksi ke kitab yang belum disyarah, atau pakai --paksa lalu sesuaikan file syarah.')
            sys.exit(1)
    json.dump(J, open(old_f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    # laporan
    IR = re.compile(r'أخرجه|أخرجها|رواه|روى|حديث|إسناد|ضعيف|صحيح|حسن|الترمذي|أحمد|الطبراني|البيهقي|داود|ماجه|النسائي|الحاكم|البخاري|مسلم|نعيم|الدنيا|موقوف|mursal|مرسل|عن |تقدم')
    sus = [(u['id'], n['n'], n['h']) for K in KITAB for u in K['u'] for n in u['fn']
           if len(n['h']) > 450 and len(IR.findall(n['h'][-300:])) < 2]
    with open(os.path.join(HERE, 'laporan-parse.txt'), 'w', encoding='utf-8') as f:
        f.write('LAPORAN parse.py\n\n')
        f.write('Judul Syamilah gagal dicocokkan: %d\n' % len(fails))
        for x in fails: f.write('  #%d lv%d %s\n' % x)
        f.write('\nTakhrij yang ekornya kemungkinan masih matan (%d). Periksa; bila benar, tambahkan potongan\n'
                'awal matan ke sumber/koreksi.json -> "pisah": [{"di": "...", "catatan": "unit n"}] lalu jalankan ulang.\n\n' % len(sus))
        for uid, n, h in sus: f.write('[%s takhrij %d] %s\n\n' % (uid, n, h))
        f.write('\nSegmen takhrij yang dipotong otomatis (%d):\n' % len(flagged))
        for x in flagged: f.write('  %s\n' % x)
    nu = sum(len(K['u']) for K in KITAB)
    print('Kitab: %d · judul Syamilah: %d (gagal dicocokkan: %d) · unit: %d · takhrij: %d dari %d' % (
        sum(1 for K in KITAB if K['u']), len(H), len(fails), nu, tk_used, len(TK)))
    for f in fails[:40]:
        print('  JUDUL GAGAL #%d lv%d %s' % f)
    print('Segmen takhrij yang dipotong otomatis: %d · dicurigai masih menelan matan: %d (lihat sumber/laporan-parse.txt)' % (len(flagged), len(sus)))
    jn = collections.Counter(u['jn'] for K in KITAB for u in K['u'])
    print('Tebakan jenis:', dict(jn))
    der = collections.Counter(n['d'] for K in KITAB for u in K['u'] for n in u['fn'])
    print('Tebakan derajat:', dict(der))
    L = sorted(u['len'] for K in KITAB for u in K['u'])
    print('Panjang unit: min %d · median %d · maks %d' % (L[0], L[len(L) // 2], L[-1]))

if __name__ == '__main__':
    main()
