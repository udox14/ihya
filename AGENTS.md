# Aturan Wajib Proyek Syarah Ihya 'Ulumiddin (`c:\DATA\ihya`)

Aturan ini melengkapi `PANDUAN.md` (TERKUNCI 2026-11-28) dan `PROGRES.md` (ketiganya wajib dibaca di awal sesi). Jangan membaca `data.json`, `sumber/*.txt` utuh, atau HTML di `dist/` secara langsung. Gunakan `ambil.py`.

## 1. Gerbang mutu (non-negotiable)
- Setiap unit yang ditulis atau diubah **wajib lulus** `python3 cek_mutu.py <unit/rentang>` dengan **`TOTAL ISSUES: 0`** sebelum `python3 build.py`.
- `python3 build.py N` wajib selesai tanpa GALAT. Perbarui `PROGRES.md` di akhir sesi.
- Sebelum kitab dinyatakan selesai: `python3 cek_mutu.py N --lengkap` → 0.
- Ambang kedalaman (`AMBANG` di `cek_mutu.py`) hanya diubah atas permintaan Udox.

## 2. Kedalaman tanpa tier
- Tidak ada label A/B/C. Kedalaman mengikuti **panjang matan (L)** dan **jenis bayan** (`fadhilah` / `hakikat` / `fiqh` / `kisah`), lihat PANDUAN §5.
- Tebakan jenis di `data.json` boleh ditimpa dengan `jn` bila keliru. Jangan menurunkan jenis hanya untuk menghindari ambang.
- Syarah **tidak mengulang isi matan**. Panjang `ex` diisi peta argumen, istilah, nukilan, catatan kritis, dan visual, bukan parafrase.
- Prosa `ex` dihitung di luar `<svg>`. Dilarang menyalin paragraf antar-unit (cek anti-boilerplate).

## 3. Matan, terjemah berpasangan, dan takhrij
- `mt` memakai **harakat Opsi B (sebagian)**: ayat Al-Qur'an, hadits Nabi, syair, dan atsar salaf berharakat; prosa ulasan al-Ghazali tetap gundul. Paragraf panjang (> ±600 huruf) dipecah `</p><p>` di `mt` agar nyaman dibaca bergantian dengan terjemah. Penanda `<sup class="fn">n</sup>` dan `<span class="q">` wajib tetap sama persis.
- `tr` adalah terjemah **utuh** (≥ 95% panjang matan), berbahasa Indonesia natural (tidak kaku), dengan **jumlah `<p>` sama persis 1-ke-1 dengan `mt`** (cek `PAIR COUNT`) dan penanda `<sup class="fn">n</sup>` di tempat yang sama dengan matan.
- **Semua** takhrij di unit wajib diperiksa derajatnya dan dicatat di `dk` (kode `sh hs df mw la mq rj tq`) agar badge popup akurat tanpa `*`. Jangan mengarang derajat; dasarnya kalimat al-'Iraqi. Kolom `tk` **opsional** (takhrij tampil di popup angka kecil, bukan di halaman utama).

## 4. Nukilan
- Kotak kutipan Arab `<figure class="dalil">` **hanya dari Ithaf** (`sumber/ithaf.txt`), diambil dari keluaran `ambil.py … --ithaf`, bukan diketik dari ingatan, dengan `<cite>Ithaf as-Sadah al-Muttaqin, j/h</cite>` yang cocok (±1 halaman).
- Kitab 0 dan 1 tidak punya Ithaf (jilid 1 tidak ada di sumber): tanpa kotak kutipan.
- Rujukan lain: parafrase berbahasa Indonesia dengan atribusi, tanpa kutipan Arab dan tanpa nomor halaman.

## 5. Gaya bahasa, format, dan ejaan
- **Ramah pembaca umum (non-akademisi)**: bahasa hangat, natural, mengalir; **dilarang** memakai jargon akademis Barat (*epistemologis, ontologis, pedagogis, retoris, dialektis, thought experiment*, dll.) dan **dilarang** menyebut kata `"unit"` maupun kode internal (`01-002`, `01-008`) di seluruh teks pembaca (`intro`, `ks`, `tr`, `rk`, `mf`, `ex`, `kr`, `is`, `nt`, SVG) — pakai "bahasan" / "bagian".
- Kosakata `mf`: persis `<table><tr><th>Lafaz</th><th>Arti</th><th>Keterangan</th></tr>…`, **tanpa** `<thead>`/`<tbody>`; `mfn` = jumlah baris data.
- SVG: hanya kelas resmi `style.css` (`sv-*`), tanpa `#hex`, tanpa teks keluar kotak. Kelas `.viz`, `.tbl`, `.cards`, `.kr`, `.rk` persis seperti katalog PANDUAN §9.
- `kitab.json`: `intro` ditutup `<div class="peta">` dengan `<div class="cNs"><b>…</b><small>…</small></div>`; `ks` diawali `<ol class="ksl">`; `hd` menerjemahkan semua judul bab/bayan.
- Larangan: `<a href="#…">`; mengubah/menghilangkan penanda takhrij saat menulis `mt`; ejaan "tobat" (selalu **taubat**).
- `data.json` jangan diubah tangan. Koreksi sumber lewat `sumber/koreksi.json` + `python3 sumber/parse.py`. parse.py menolak bila unit yang sudah disyarah ikut bergeser.
