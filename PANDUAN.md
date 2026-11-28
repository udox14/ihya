# PANDUAN Syarah Ihya 'Ulumiddin

> **Status: TERKUNCI (2026-11-28).** Sampel pertama (`01-002`, `01-003`, `01-007`, `02-003`, plus `01/kitab.json` & `02/kitab.json`) telah disetujui Udox. Format isian (§4), gaya bahasa (§8), ambang kedalaman (`AMBANG` di `cek_mutu.py`), tema Marun *Jildah* Turats, harakat sebagian (Opsi B), pasangan paragraf Arab–Terjemah, takhrij popup + audit `dk`, dan 8 jilid HTML telah dikunci. Ubah panduan ini hanya bila Udox minta.

## 1. Tujuan

Buku digital *Ihya 'Ulumiddin* (al-Ghazali) untuk pembaca web Maktabah/Kitabuna: matan Arab, takhrij al-'Iraqi dengan label derajat, terjemah utuh, dan syarah. Berbeda dari Fathul Qarib atau Riyadh, matan Ihya sudah panjang dan sudah menjelaskan dirinya sendiri. Karena itu syarah di sini **tidak mengulang isi matan**. Tugasnya:

1. membuat teks panjang bisa dinavigasi (ringkasan inti, peta argumen, visual),
2. memverifikasi (derajat hadits, catatan takhrij, nukilan Ithaf),
3. meluruskan (istilah tasawuf, catatan kritis, perbandingan dengan mu'tamad fiqh), dan
4. membumikan (amaliah, miskonsepsi).

Dikerjakan unit demi unit, lintas chat.

## 2. Isi folder `c:\DATA\ihya`

| File | Fungsi | Diubah? |
|---|---|---|
| `PANDUAN.md` | aturan ini | hanya bila Udox minta |
| `AGENTS.md` | aturan wajib ringkas (gerbang mutu, larangan) | hanya bila Udox minta |
| `PROGRES.md` | status, istilah baku, catatan antar-chat | **ya, tiap akhir chat** |
| `data.json` | kerangka: 41 kitab (0 = muqaddimah), 619 judul bab/bayan, 1.221 unit, 4.528 takhrij | jangan (hasil `sumber/parse.py`) |
| `syarah/NN/kitab.json` | isian tingkat kitab (pengantar, kesimpulan, terjemah judul) | **ya** |
| `syarah/NN/NN-UUU.json` | isian satu unit | **ya, ini kerjanya** |
| `ambil.py` | menampilkan bahan kerja (kitab, unit, Ithaf) | tidak |
| `cek_mutu.py` | gerbang mutu (harus `TOTAL ISSUES: 0`) | ambang `AMBANG` hanya bila Udox minta |
| `build.py` | validasi + gabung → `dist/*.html` + ringkasan PROGRES | tidak |
| `template.html`, `style.css` | pembaca (tema Marun *Jildah* Turats, Arab–Terjemah bergantian, takhrij popup, kosakata collapsed) | hanya bila perlu fitur baru |
| `jilid.json` | pembagian file: **8 jilid HTML** (2 jilid per *Rubu'*) | tidak (sudah dikunci) |
| `sumber/` | teks sumber, pengurai, indeks, koreksi (lihat `sumber/README.md`) | sumber baru disimpan di sini |

## 3. Alur satu chat

1. Baca `PANDUAN.md`, `AGENTS.md`, `PROGRES.md` (cukup tiga ini; **jangan** baca `data.json`, `sumber/*.txt` utuh, atau `dist/`).
2. `python3 ambil.py N` → peta Kitab N: pohon judul bab/bayan + daftar unit (id, halaman, panjang matan, tebakan jenis, jumlah takhrij).
3. Per unit: `python3 ambil.py NN-UUU --ithaf` → matan polos dengan `[n]` di tempat takhrij, daftar takhrij + tebakan derajat, lalu syarah Ithaf untuk unit itu dengan penanda `‹akhir hlm. j/h›`. Kerjakan unit itu, simpan, lalu ambil unit berikutnya. **Jangan** mengambil Ithaf satu kitab sekaligus.
4. Tulis `syarah/NN/NN-UUU.json` (§4). Sekali per kitab: `syarah/NN/kitab.json`.
5. `python3 cek_mutu.py NN-UUU` (atau rentang `NN-UUU..NN-VVV`) → harus `TOTAL ISSUES: 0`.
6. `python3 build.py N` → tanpa GALAT.
7. Perbarui `PROGRES.md`: unit selesai, posisi terakhir, istilah baku baru, tokoh yang sudah diprofilkan, hal yang ditunda.
8. Laporkan singkat ke Udox. File hasil: `dist/Ihya-NN-….html` (dia yang memasang ke Maktabah).

Target per chat: kira-kira 3–6 unit (bergantung panjang). Akhir kitab: `python3 cek_mutu.py N --lengkap`.

## 4. Format file

### `syarah/NN/kitab.json`
```json
{
  "kn": 1,
  "id": "Kitab Ilmu",
  "intro": "<p>…kedudukan kitab dalam susunan Ihya, alasan al-Ghazali mendahulukannya, pokok bahasan…</p><div class=\"peta\">…</div>",
  "ks": "<ol class=\"ksl\"><li>…</li></ol>",
  "hd": {"0": "Bab 1: Keutamaan Ilmu, Mengajar, dan Belajar", "1": "Keutamaan Ilmu"},
  "catatan": "bebas, tidak ditampilkan"
}
```
`hd` = terjemah judul bab/bayan, kuncinya indeks judul dari `ambil.py N` (angka dalam `[ ]`). Semua judul wajib diterjemahkan sebelum kitab dianggap selesai.

### `syarah/NN/NN-UUU.json`
```json
{
  "id": "01-002",
  "title": "Kesaksian Al-Qur'an atas Keutamaan Ilmu",
  "jn": "fadhilah",
  "tr": "<p>…terjemah utuh, penanda <sup class=\"fn\">1</sup> di tempat yang sama dengan matan…</p>",
  "rk": "<ol class=\"rk\"><li>…</li><li>…</li><li>…</li></ol>",
  "mf": "<table>…</table>", "mfn": 6,
  "ex": "<h4>1. …</h4><p>…</p>",
  "tk": "<p>…catatan takhrij: hadits lemah/tanpa asal, sikap ulama, penggantinya yang shahih…</p>",
  "dk": {"1": "sh", "2": "hs", "3": "df"},
  "kr": "<p>…catatan kritis dan konteks…</p>",
  "is": "<p>…pelajaran dan amaliah…</p><div class=\"cards\">…</div>",
  "nt": "<section class=\"nb nb-k\">…</section>",
  "catatan": "bebas, tidak ditampilkan"
}
```

| Isian | Tampil sebagai | Isi |
|---|---|---|
| `title` | judul unit (juga di daftar isi) | 2–9 kata, tema unit |
| `jn` | label jenis (opsional) | timpa tebakan jenis bila keliru: `fadhilah` / `hakikat` / `fiqh` / `kisah` (§5) |
| `mt` | matan | **harakat Opsi B (sebagian)**: ayat Al-Qur'an, hadits Nabi, syair, dan atsar salaf berharakat; prosa ulasan al-Ghazali tetap gundul. Paragraf panjang (> ±600 huruf Arab) dipecah `</p><p>` agar nyaman berpasangan dengan `tr`. Penanda `<sup class="fn">n</sup>` dan `<span class="q">` wajib tetap sama. |
| `tr` | Terjemah | **utuh** (≥ 95% panjang matan), bahasa natural tidak kaku, dan **jumlah `<p>` wajib sama persis 1-ke-1 dengan `mt`** (tampil bergantian Arab → Terjemah). Penanda takhrij `<sup class="fn">n</sup>` dipasang di tempat yang sama dengan matan. Ayat diberi rujukan (QS. 3:18). |
| `rk` | Ringkasan Inti | 3–6 butir benang merah bahasan, ditaruh sebelum pembaca masuk detail |
| `mf` + `mfn` | Kosakata | tabel 3 kolom (§9), terutama istilah tasawuf/kalam/fiqh; di pembaca default tertutup (*collapsed*) |
| `ex` | Penjelasan | `<h4>1. …</h4>` bernomor: peta argumen al-Ghazali, makna istilah, nukilan Ithaf, visual. **Bukan** parafrase matan, dan bebas jargon akademis. |
| `tk` | Catatan Takhrij | **opsional** (tidak tampil di halaman utama; bila ada hadits lemah/kontroversial yang penting diingatkan, cukup singgung singkat di `kr`). |
| `dk` | label derajat | **wajib untuk setiap takhrij**: kode derajat yang sudah diperiksa (§6) agar badge di popup takhrij akurat tanpa tanda `*`. |
| `kr` | Catatan Kritis dan Konteks | kritik ulama atas bagian ini (Ibnul Jauzi, Ibnu Taimiyah, al-Maziri, ath-Thurthusyi, dll.) beserta jawabannya (al-Ghazali sendiri dalam *al-Imla'*, al-'Aidarus, az-Zabidi); perbedaan dengan mu'tamad Syafi'iyyah; istilah yang rawan disalahpahami. Pakai `.kr-box`. |
| `is` | Pelajaran dan Amaliah | yang bisa dipraktikkan santri/guru/masyarakat kini; `.cards` / `.kasus` |
| `nt` | Miskonsepsi | `<section class="nb nb-k">` berisi `.kr` (Keliru / Yang benar) |

## 5. Kedalaman: proporsional, menurut jenis (tanpa tier)

Ambang dihitung dari **L** = panjang matan unit (huruf Arab, tanpa takhrij; terlihat di `ambil.py`). Angka pastinya ada di `AMBANG` (`cek_mutu.py`) dan **telah dikunci**.

| Jenis | Ciri | Fokus syarah | `ex` minimal | Wajib tambahan |
|---|---|---|---|---|
| **fadhilah** | kumpulan ayat, hadits, atsar (keutamaan, celaan) | benang merah dalil, pesan utama, kosakata, audit `dk` | 0,55 × L (min 1.800) | tabel bila L ≥ 2.000; visual bila L ≥ 3.000 |
| **hakikat** | definisi, pembagian, sebab penyakit hati, uraian | peta argumen, visual, istilah, catatan kritis, miskonsepsi | 1,0 × L (min 2.600) | visual bila L ≥ 1.800; tabel bila L ≥ 3.200; `.cards`; ≥ 2 `.kr`; ≥ 2 kutipan Ithaf bila syarah Ithaf ≥ 4.000 huruf |
| **fiqh** | tata cara ibadah/adab praktis (banyak di Rub' 1–2) | tabel perbandingan dengan mu'tamad Syafi'iyyah, amaliah | 0,8 × L (min 2.200) | `kr` ≥ 300 huruf (posisi mu'tamad); tabel bila L ≥ 1.200; `.cards` |
| **kisah** | hikayat salaf, kisah para nabi/sahabat | konteks tokoh, keabsahan kisah, pelajaran | 0,6 × L (min 1.600) | `.kisah`, catatan bila kisahnya tidak berdasar |

Ketentuan umum lainnya:
- Jumlah `<h4>` bernomor bertambah dengan L.
- Kosakata minimal `max(4, L/800)` baris (maks 12).
- Amaliah ≥ 10–15% L.
- Kutipan Ithaf: ≥ 1 bila syarah Ithaf unit itu ≥ 1.500 huruf.

Jenis di `data.json` hanya tebakan mesin (dari judul dan kepadatan hadits). Timpa dengan `jn` bila keliru.

## 6. Takhrij dan derajat

- Takhrij al-'Iraqi (*al-Mughni 'an Haml al-Asfar*) tidak ditampilkan sebagai daftar panjang di halaman utama, melainkan muncul sebagai **popup modal** ketika pembaca mengetuk angka kecil `<sup class="fn">n</sup>` di matan maupun terjemah.
- Kode derajat: `sh` shahih · `hs` hasan · `df` dha'if · `mw` maudhu' · `la` tidak ditemukan asalnya · `mq` mauquf · `rj` merujuk takhrij sebelumnya · `tq` hanya penyebutan sumber.
- **Setiap takhrij di unit yang dikerjakan tetap wajib diperiksa** dan dicatat di `dk` (meskipun tebakannya sudah benar) agar badge derajat di popup akurat tanpa tanda `*`. Dasarnya kalimat al-'Iraqi; kalau ragu, ikuti penilaian al-'Iraqi.
- `tq`: al-'Iraqi hanya menyebut sumber tanpa menilai. Jangan dipaksa menjadi shahih/dha'if tanpa dasar.
- Kolom `tk` **opsional** (tidak tampil di halaman utama). Bila ada hadits sangat lemah/maudhu'/populer disalahpahami yang penting diketahui pembaca, cukup singgung singkat dan proporsional di `kr` (Catatan Kritis), tanpa merendahkan al-Ghazali.

## 7. Rujukan dan aturan nukilan

- **Syarah induk:** *Ithaf as-Sadah al-Muttaqin bi Syarh Ihya' 'Ulum ad-Din*, Murtadha az-Zabidi (w. 1205 H), cet. 1414 H, 10 jilid, via Syamilah (`sumber/ithaf.txt`).
  - **Jilid 1 tidak ada** di sumber: Muqaddimah dan Kitab al-'Ilm dikerjakan tanpa kotak kutipan Ithaf. Rujukan ke az-Zabidi atau syarah lain di bagian ini hanya berupa parafrase dengan atribusi, tanpa nomor halaman. Bila kelak Udox mendapat file Ithaf jilid 1, simpan di `sumber/` dan indeks ulang.
  - Ithaf bersifat mazj: teks dalam kurung `( … )` adalah matan Ihya, sisanya ucapan az-Zabidi. Yang dikutip di kotak adalah ucapan az-Zabidi atau nukilannya.
  - Nomor halaman Ithaf **direkonstruksi** dari penanda Syamilah (penanda per 500 halaman di file ini bergeser). `‹akhir hlm. j/h›` di keluaran `ambil.py` menutup halaman itu. Cek sampel terhadap cetakan sebelum dikunci.
  - Teks Syamilah Ithaf ini banyak salah ketik (huruf hilang, hamzah hilang, ى/ي tertukar). Saat mengutip, ejaan boleh dirapikan (hamzah, ya/alif maqshurah, ta marbuthah) dan salah ketik yang jelas boleh dibetulkan. `cek_mutu` menerima kutipan bila ≥ 90% katanya cocok berurutan.
  - az-Zabidi banyak menukil al-'Iraqi, Ibnu Hajar, as-Subki, al-Qusyairi, Abu Thalib al-Makki (*Qut al-Qulub*), dan al-'Aidarus. Nukilan bertingkat dikutip dengan menyebut keduanya ("dinukil az-Zabidi dari …").
- **Pendamping:** *al-Imla' 'an Isykalat al-Ihya'* (al-Ghazali); *Ta'rif al-Ahya' bi Fadha'il al-Ihya'* (al-'Aidarus); *Minhaj al-Qashidin* (Ibnu Qudamah); *Mau'izhat al-Mu'minin* (al-Qasimi); *Qut al-Qulub* (Abu Thalib al-Makki); *ar-Risalah al-Qusyairiyyah*; untuk fiqh: *Minhaj ath-Thalibin*, *Tuhfat al-Muhtaj*, *Nihayat al-Muhtaj*, *Fath al-Mu'in*.
- **Kotak kutipan Arab (`figure.dalil`) hanya dari Ithaf** (teks yang ada di `sumber/`), dengan `<cite>Ithaf as-Sadah al-Muttaqin, j/h</cite>`. Jangan pernah mengarang nukilan Arab atau nomor halaman.
- Rujukan dari luar `sumber/` → parafrase Indonesia dengan atribusi ("Ibnu Qudamah meringkas …"), tanpa kutipan Arab dan tanpa nomor halaman.
- Ayat dikutip dengan rujukan surah:ayat. Hadits pendukung disebut sumbernya.

## 8. Gaya bahasa

- **Bahasa Indonesia baku yang natural, hangat, mengalir, dan mudah dibaca masyarakat umum (non-akademisi)** — seperti gaya mengaji kitab atau buku islami yang jernih, bukan terjemahan kaku ataupun makalah jurnal kampus.
- **Dilarang memakai jargon akademis/filsafat Barat** (*epistemologis, ontologis, eksistensial, pedagogis, retoris, dialektis, thought experiment, kooptasi, anestesi, mobilitas sosial, ego sektoral*, dll.). Bila istilah Arab/tasawuf perlu dipakai, langsung beri arti sederhananya.
- **Dilarang menyebut kata "unit" maupun kode internal (`01-002`, `01-008`)** dalam seluruh teks yang dibaca pengguna (`intro`, `ks`, `tr`, `rk`, `mf`, `ex`, `kr`, `is`, `nt`, SVG). Gunakan kata alami seperti **"bahasan"**, **"bagian"**, atau **"pembahasan berikutnya"**.
- Transliterasi miring `<em>` gaya Riyadh/al-Kahfi: *'ain* = ', *hamzah* = ', *al-* bersambung (*al-Ghazali*, *az-Zabidi*), tanpa titik/garis diakritik. Nama yang sudah lazim pakai ejaan Indonesia.
- Istilah tasawuf dibakukan di `PROGRES.md` (§ Istilah baku) saat pertama dipakai. Sesudahnya konsisten.
- Arab di prosa: `<span lang="ar">…</span>`; lafaz yang dibahas di tabel: `<span class="ai" lang="ar">`.
- ﷺ untuk Nabi; *radhiyallahu 'anhu/'anha/'anhuma* ditulis lengkap di terjemah; *rahimahullah* untuk ulama.
- Selalu eja **taubat** (bukan "tobat").
- Hormat kepada al-Ghazali, tetapi jujur: kritik ulama ditulis apa adanya beserta jawabannya. Hindari klaim berlebihan.

## 9. Katalog komponen (CSS sudah ada di `style.css`)

Semua komponen Riyadh tetap berlaku (kutipan, alur/tangga, tabel perbandingan, kosakata, i'rab, faidah/kisah/kasus/kartu, miskonsepsi, peta, kesimpulan, SVG). Tambahan Ihya ditandai **(baru)**.

**Kotak nukilan Ithaf**
```html
<figure class="dalil"><p class="dq" lang="ar">…teks Ithaf…</p><figcaption>"…terjemah…"</figcaption><cite>Ithaf as-Sadah al-Muttaqin, 9/19</cite></figure>
```
**Ringkasan inti (baru)**
```html
<ol class="rk"><li>…</li><li>…</li><li>…</li></ol>
```
**Catatan kritis (baru)**: prosa biasa, dengan kotak penekanan bila perlu
```html
<div class="kr-box"><b>Kritik Ibnul Jauzi</b><p>…</p></div>
```
**Alur / tangga** (`.st` warna: `a` biru, `g` hijau, `y` kuning, `r` merah; `.ar` = panah)
```html
<figure class="viz"><p class="vt">Judul visual</p>
<div class="flow"><div class="st a"><b>Langkah</b><small>keterangan</small></div><div class="ar"><span>melahirkan</span></div><div class="st g"><b>…</b><small>…</small></div></div>
<figcaption>keterangan</figcaption></figure>
```
Cabang dua: `<div class="fork">` berisi dua `.st`. Tangga bertingkat (cocok untuk maqamat): `<ol class="ladder" style="direction:ltr"><li><span><b>…</b><small>…</small></span></li>…</ol>`.

**Tabel perbandingan**
```html
<div class="tbl cmp"><table><tr><th>Pendapat</th><th>Tokoh</th><th>Dalil</th></tr><tr><td>…</td><td>…</td><td>…</td></tr></table></div>
```
**Kosakata (`mf`)**: persis 3 kolom, **tanpa** `<thead>`/`<tbody>`
```html
<table><tr><th>Lafaz</th><th>Arti</th><th>Keterangan</th></tr>
<tr><td><span class="lf">الْمُكَاشَفَةُ</span><span class="sr">كَاشَفَ – يُكَاشِفُ – مُكَاشَفَةً</span></td><td>penyingkapan batin</td><td>…≥ 40 huruf…</td></tr></table>
```
Kolom 1: lafaz berharakat + `.sr` (tashrif 3 bentuk atau mufrad/jamak) di ≥ 80% baris. Kolom 2: arti ringkas, bukan transliterasi miring. Kolom 3: rata-rata ≥ 75 huruf.

**I'rab, faidah, kisah, kasus, kartu**
```html
<div class="irab"><span class="ib k1"><b lang="ar">…</b><small>…</small></span>…</div>
<div class="faidah"><b>Judul</b><p>…</p></div>
<div class="kisah"><b>"Judul kisah"</b><p>…</p><p class="src">…</p></div>
<div class="kasus"><b>Contoh kasus</b><p>…</p></div>
<div class="cards"><div><b>…</b><p>…</p></div><div><b>…</b><p>…</p></div></div>
```
**Miskonsepsi (`nt`)**
```html
<section class="nb nb-k"><h5>Kekeliruan yang sering terjadi</h5>
<div class="kr"><div class="k-x"><span class="tag">Keliru</span><p>…</p></div><div class="k-b"><span class="tag">Yang benar</span><p>…</p></div></div></section>
```
**Peta isi kitab (penutup `intro` kitab.json)**: `<div class="peta"><div class="c2s"><b>Bab 1–2</b><small>…</small></div><div class="now c1s">…</div><div class="c3s">…</div></div>`
**Kesimpulan kitab (`ks`)**: `<ol class="ksl"><li>…</li></ol>`. **Label kecil**: `<span class="pill p-good|p-bad|p-acc|p-mid">…</span>`.

**SVG** (bila alur/tabel tidak cukup: peta hati dan tentaranya, tangga maqamat, pohon pembagian ilmu, lingkaran sebab-akibat penyakit hati)
```html
<figure class="viz"><p class="vt">Judul</p>
<svg viewBox="0 0 540 240" role="img" aria-label="…">…</svg><figcaption>…</figcaption></figure>
```
Hanya kelas resmi: kotak `sv-box sv-acc sv-q sv-gold sv-bad`; teks `sv-t sv-s sv-n sv-ar sv-cn`, warna teks `sv-acc-t sv-q-t sv-gold-t sv-bad-t`; garis `sv-ln`; panah `<polygon fill="var(--ink-3)">`. Tanpa `#hex`. Hindari diagram kotak-kotak monoton; padukan `circle`, `ellipse`, `path`, `polygon`. `cek_mutu` memeriksa overflow teks.

## 10. Sebelum menutup chat

- [ ] `python3 cek_mutu.py <unit/rentang>` → `TOTAL ISSUES: 0`
- [ ] `python3 build.py N` tanpa GALAT
- [ ] `PROGRES.md` diperbarui (unit selesai, posisi terakhir, istilah baku baru, tokoh yang diprofilkan, keputusan baru)
- [ ] Lapor ke Udox: unit yang selesai, ukuran file, hal yang perlu keputusannya

## 11. Keputusan yang telah dikunci (2026-11-28)

1. **Harakat matan (`mt`)**: **Opsi B (sebagian)** — ayat Al-Qur'an, hadits Nabi, syair, dan atsar salaf diberi harakat; prosa ulasan al-Ghazali tetap gundul. Paragraf panjang (> ±600 huruf) dipecah agar sepasang 1-ke-1 dengan `tr`.
2. **Tampilan baca**: Matan dan terjemah tampil **bergantian per paragraf** (Arab → Terjemah → Arab → Terjemah) dengan filter yang otomatis menyatukan teks saat salah satunya dimatikan; **Kosakata** default tertutup (*collapsed*); **Takhrij** tampil di popup modal saat angka kecil `<sup class="fn">` diketuk (audit `dk` tetap wajib; `tk` opsional).
3. **Gaya bahasa**: Natural, hangat, bebas jargon akademis, dan **tanpa kata "unit" / kode internal** di seluruh teks pembaca dan antarmuka.
4. **Pembagian jilid**: **8 jilid HTML** (2 jilid per *Rubu'*, ~4–6,5 MB/jilid saat penuh — aman di bawah batas 10 MB Kitabuna).
5. **Warna tema**: **Marun *Jildah* Turats + Emas Tua** (`#7A283B` / `#8C5E14` / `--bad:#B84420` / `--q:#1F5A58`) di `style.css` (terang & gelap).
6. **Ambang kedalaman**: `AMBANG` di `cek_mutu.py` dikunci sesuai hasil sampel yang disetujui.
