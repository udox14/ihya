---
name: syarah-ihya
description: >-
  Prosedur kerja menyusun, memverifikasi, dan mem-build syarah Ihya 'Ulumiddin di c:\DATA\ihya
  (ambil.py, syarah/NN/NN-UUU.json, cek_mutu.py, build.py, PROGRES.md). Aktifkan setiap kali Udox minta
  lanjut unit/kitab Ihya, mengedit syarah, memeriksa derajat takhrij, atau mengaudit mutu.
---

# Prosedur Penyusunan Syarah *Ihya 'Ulumiddin*

## Langkah 1: Orientasi sesi
1. Baca `PANDUAN.md` (TERKUNCI), `AGENTS.md`, `PROGRES.md` (posisi terakhir, istilah baku, tokoh yang sudah diprofilkan, keputusan).
2. Jangan membaca `data.json`, `sumber/*.txt` utuh, atau `dist/` secara langsung.

## Langkah 2: Ambil bahan
1. `python ambil.py N`: peta kitab (pohon judul + unit, panjang L, tebakan jenis, jumlah takhrij).
2. Per unit: `python ambil.py NN-UUU --html --ithaf` (Kitab 0–1 cukup `--html` tanpa `--ithaf`). Simpan keluarannya dalam UTF-8 ke file kerja sementara di scratch, jangan dimuat semua ke percakapan bila panjang.
3. Unit tanpa indeks Ithaf (lihat PROGRES): cari manual dengan Python/grep pada `sumber/ithaf.txt` lalu baca rentangnya saja.

## Langkah 3: Susun secara terprogram (anti-salah kutip & pasangan 1-ke-1)
1. Tulis generator Python kecil per rentang unit dengan tiga helper:
   - `verify_mt(uid, mt_new)`: memastikan `mt` berharakat Opsi B (ayat, hadits, syair, atsar berharakat; prosa gundul) serta pecahan `</p><p>` untuk paragraf panjang (> ±600 huruf) tidak mengubah satu huruf pun maupun penanda `<sup class="fn">` dan `<span class="q">`.
   - `grab(teks_ithaf, awal, akhir)`: mengiris kutipan Ithaf langsung dari keluaran `ambil.py` (buang penanda `‹akhir hlm.›`, rapikan spasi/hamzah) untuk `<figure class="dalil">`. Halaman `<cite>` = halaman penanda sesudah kutipan.
   - `mf_gold(rows)`: membuat tabel kosakata 3 kolom standar dan mengisi `mfn`.
2. Terjemah `tr` utuh (≥ 95% L), bahasa natural tidak kaku, dengan **jumlah `<p>` sama persis 1-ke-1 dengan `mt`**. Pasang `<sup class="fn">n</sup>` persis di posisi `[n]` keluaran `ambil.py`.
3. Periksa tiap takhrij al-'Iraqi dan isi `dk` untuk semuanya (agar badge popup akurat tanpa `*`). Kolom `tk` opsional.
4. Gaya bahasa: hangat, natural, mengalir untuk pembaca umum (non-akademisi). **Bebas jargon akademis Barat** dan **0 kemunculan kata "unit" maupun kode internal** di seluruh teks pembaca.
5. Tentukan jenis (`jn`) dengan jujur, lalu penuhi ambang di PANDUAN §5 (`AMBANG`).
6. Tulis ke `syarah/NN/NN-UUU.json`. Sekali per kitab: `syarah/NN/kitab.json` (`id`, `intro` + `.peta`, `ks`, `hd` untuk semua judul).

## Langkah 4: Verifikasi dan build
1. `python cek_mutu.py NN-UUU` (atau `NN-UUU..NN-VVV`) → perbaiki sampai `TOTAL ISSUES: 0`.
2. `python build.py N` → tanpa GALAT (8 jilid HTML; perhatikan ukuran file di bawah batas 10 MB Kitabuna).
3. Akhir kitab: `python cek_mutu.py N --lengkap` → 0.
4. Perbarui `PROGRES.md`: unit selesai, istilah baku baru, tokoh baru, catatan sumber, baris baru di Log chat.

## Bila menggarap banyak unit dengan beberapa agen
- Bagi per rentang unit dalam satu kitab (±5–10 unit per agen); tiap agen menulis file unitnya sendiri, sehingga tidak ada bentrok file.
- Maksimal 2–4 agen paralel per tahap. Lewati unit yang sudah lulus `cek_mutu.py` (exit 0) agar bisa dilanjutkan tanpa mengulang.
- `kitab.json` dan `PROGRES.md` hanya ditulis oleh sesi utama.
