#!/usr/bin/env python3
"""Peta unit Ihya -> rentang baris di ithaf.txt (Ithaf as-Sadah al-Muttaqin, az-Zabidi).

  python3 sumber/index_ithaf.py      (jalankan sesudah parse.py)

Ithaf bersifat mazj: matan Ihya dikutip di dalam kurung (...) lalu dijelaskan. Kata-kata di dalam
kurung dijadikan satu aliran; awal tiap unit dicari di aliran itu lewat 6 kata (dinormalkan),
maju terus searah teks. Rentang unit = [baris awal unit ini, baris awal unit berikutnya).
Mukadimah az-Zabidi untuk tiap kitab ditempelkan ke unit pertama kitab tersebut.

Catatan sumber: file Ithaf ini (Syamilah, cet. 1414 H, 10 jilid) TIDAK memuat jilid 1 (mukadimah
az-Zabidi, syarah khutbah, dan Kitab al-'Ilm); isinya mulai jilid 2 = Kitab Qawa'id al-'Aqa'id.
Nomor halaman direkonstruksi (lihat page_map) dan perlu dicek sampel terhadap cetakan.
Hasil: sumber/ithaf-index.json  {"u": {"02-003": [baris_awal, baris_akhir, cocok, hlm_awal, hlm_akhir]}}
       dan sumber/ithaf-halaman.json (halaman 'jilid/hlm' per baris)
"""
import json, os, re, sys, signal, collections
if hasattr(signal, 'SIGPIPE'): signal.signal(signal.SIGPIPE, signal.SIG_DFL)
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from parse import nw, WORD, ithaf_paren_words

def page_map(lines):
    """Halaman per baris. Di file ini tiap jilid ditandai '### || CHECK [nn]'; sesudah halaman 500
    penanda berganti ke V02 lalu V03 dengan nomor mulai 1 lagi, jadi halaman = 500 x urutan + p.
    PageV menandai AKHIR halaman."""
    pg = [None] * len(lines)
    vol, run, last_v = 1, 0, None
    pend = []
    for i, l in enumerate(lines):
        m = re.search(r'CHECK \[(\d+)\]', l) if l.startswith('###') else None
        if m:
            vol, run, last_v = int(m.group(1)), 0, None
        pend.append(i)
        for mv in re.finditer(r'PageV(\d+)P(\d+)', l):
            v, p = mv.group(1), int(mv.group(2))
            if last_v is not None and v != last_v:
                run += 1
            last_v = v
            for k in pend: pg[k] = '%d/%d' % (vol, run * 500 + p)
            pend = []
    return pg

def main():
    J = json.load(open(os.path.join(ROOT, 'data.json'), encoding='utf-8'))
    lines = open(os.path.join(HERE, 'ithaf.txt'), encoding='utf-8').read().split('\n')
    import bisect
    PW = ithaf_paren_words()
    AW = []   # semua kata Ithaf (cadangan bila matan tidak dikurung, mis. jilid 9)
    for li, l in enumerate(lines):
        if l.startswith('#META'): continue
        for m in WORD.findall(re.sub(r'PageV\d+P\d+|\bms\d+\b', ' ', l)):
            x = nw(m)
            if x: AW.append((x, li))
    N = 5
    def mk(stream):
        W = [w for w, _ in stream]; LN = [l for _, l in stream]
        G = collections.defaultdict(list)
        for i in range(len(W) - N):
            G[tuple(W[i:i + N])].append(i)
        return G, LN
    S1, S2 = mk(PW), mk(AW)
    def vote(w, S, lo_line=0, hi_line=10 ** 9, need=None):
        """Cari awal unit: 5-gram dari 300 kata pertama, dikelompokkan per diagonal (posisi - offset)."""
        G, LN = S
        c0 = bisect.bisect_left(LN, lo_line); c1 = bisect.bisect_left(LN, hi_line)
        votes = collections.Counter(); firstp = {}
        for off in range(0, max(0, min(len(w) - N, 300))):
            P = G.get(tuple(w[off:off + N]), [])
            if len(P) > 150: continue          # frasa umum (salawat, basmalah) tidak dihitung
            for p in P:
                if c0 <= p < c1:
                    b = (p - off) // 250
                    votes[b] += 1
                    firstp[b] = min(firstp.get(b, p), max(c0, p - off))
        if need is None: need = 6 if len(w) > 150 else 3
        good = [b for b, v in votes.items() if v >= need]
        if not good: return None, 0
        top = max(votes[b] for b in good)
        b = min(b for b in good if votes[b] >= top * 0.6)
        return LN[firstp[b]], votes[b]
    units = [(K['kn'], u) for K in J['KITAB'] for u in K['u']]
    WORDS = []
    for kn, u in units:
        plain = re.sub(r'<sup[^>]*>.*?</sup>|<[^>]+>', ' ', u['mt'])
        WORDS.append([x for x in (nw(m) for m in WORD.findall(plain)) if x])
    # 1. kandidat global per unit
    cand = []
    for i, (kn, u) in enumerate(units):
        if kn in (0, 1):   # jilid 1 Ithaf tidak ada di file ini
            cand.append(None); continue
        l, v = vote(WORDS[i], S1)
        if l is None: l, v = vote(WORDS[i], S2)
        cand.append((l, v) if l is not None else None)
    # 2. rantai menaik terpanjang (berbobot suara) -> jangkar
    idx = [i for i, c in enumerate(cand) if c]
    best = {}; prev = {}
    import math
    tails = []  # LIS sederhana O(n^2) cukup untuk ~1.200 titik
    for a_ in range(len(idx)):
        i = idx[a_]; best[i] = math.log1p(cand[i][1]); prev[i] = None
        for b_ in range(a_):
            j = idx[b_]
            if cand[j][0] <= cand[i][0] and best[j] + math.log1p(cand[i][1]) > best[i]:
                best[i] = best[j] + math.log1p(cand[i][1]); prev[i] = j
    end = max(best, key=best.get) if best else None
    anchor = {}
    while end is not None:
        anchor[end] = cand[end][0]; end = prev[end]
    # 3. unit di luar rantai: cari di celah antar-jangkar dengan syarat lebih ringan
    starts = [None] * len(units)
    for i in anchor: starts[i] = anchor[i]
    for i, (kn, u) in enumerate(units):
        if kn in (0, 1) or starts[i] is not None: continue
        lo = max([starts[j] for j in range(i) if starts[j] is not None] or [0])
        hi = next((starts[j] for j in range(i + 1, len(units)) if starts[j] is not None), len(lines))
        if hi <= lo: continue
        l, v = vote(WORDS[i], S1, lo, hi + 1, need=2)
        if l is None: l, v = vote(WORDS[i], S2, lo, hi + 1, need=2)
        if l is not None: starts[i] = l
    miss = sum(1 for s_ in starts if s_ is None)
    # unit pertama tiap kitab: mundur ke judul kitab di Ithaf (mukadimah az-Zabidi ikut unit ini)
    first_of = {}
    for i, (kn, u) in enumerate(units):
        first_of.setdefault(kn, i)
    for kn, i in first_of.items():
        if kn in (0, 1) or starts[i] is None: continue
        K = J['KITAB'][kn]
        key = [x for x in (nw(m) for m in WORD.findall(K['ar'])) if x][1:3]
        lo = max(0, starts[i] - 4000)
        prevs = [s for s in starts[:i] if s is not None]
        if prevs: lo = max(lo, prevs[-1] + 1)
        for li in range(lo, starts[i]):
            t = ' '.join(nw(m) for m in WORD.findall(lines[li]))
            if 'كتاب' in t and key and key[0] in t:
                starts[i] = li; break
    # isi yang kosong: menumpang unit sebelumnya
    PG = page_map(lines)
    json.dump(PG, open(os.path.join(HERE, 'ithaf-halaman.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    out = {}
    fixed = [s for s in starts]
    for i in range(len(fixed)):
        if fixed[i] is None:
            fixed[i] = fixed[i - 1] if i else 0
    for i, (kn, u) in enumerate(units):
        a = fixed[i]
        b = next((fixed[j] for j in range(i + 1, len(fixed)) if starts[j] is not None and fixed[j] > a), len(lines))
        out[u['id']] = [a, b, 0 if starts[i] is None else 1, PG[a], PG[max(a, b - 1)]]
    json.dump({'u': out, 'catatan': 'baris 0-based di sumber/ithaf.txt; cocok=0 berarti awal unit tidak ditemukan dan menumpang unit sebelumnya'},
              open(os.path.join(HERE, 'ithaf-index.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    L = [v[1] - v[0] for v in out.values() if v[2]]
    L.sort()
    print('(Muqaddimah + Kitab al-\'Ilm: 61 unit tanpa Ithaf, jilid 1 tidak ada di sumber)')
    print('Unit: %d · cocok: %d · tidak ketemu: %d · panjang rentang (baris) median %d, maks %d' % (
        len(units), len(units) - miss, miss, L[len(L) // 2], L[-1]))
    miss_ids = [u['id'] for (kn, u), s in zip(units, starts) if s is None and kn >= 2]
    if miss_ids:
        print('Tidak ketemu:', ', '.join(miss_ids[:60]), '…' if len(miss_ids) > 60 else '')

if __name__ == '__main__':
    main()
