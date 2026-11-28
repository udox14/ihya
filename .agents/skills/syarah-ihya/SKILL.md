---
name: syarah-ihya
description: >-
  Prosedur kerja menyusun, memverifikasi, dan mem-build syarah Ihya 'Ulumiddin di C:\DATA\Codes\ihya
  (ambil.py, syarah/NN/NN-UUU.json, cek_mutu.py, build.py, PROGRES.md). Aktifkan setiap kali Udox minta
  lanjut unit/kitab Ihya, mengedit syarah, memeriksa derajat takhrij, atau mengaudit mutu.
---

# Prosedur Penyusunan Syarah *Ihya 'Ulumiddin*

## Langkah 1: Orientasi sesi
1. Baca `PANDUAN.md`, `AGENTS.md`, `PROGRES.md` (posisi terakhir, istilah baku, tokoh yang sudah diprofilkan, keputusan).
2. Cek status PANDUAN: bila masih **DRAF**, jangan menggarap massal. Kerjakan hanya yang diminta Udox (sampel).
3. Jangan membaca `data.json`, `sumber/*.txt` utuh, atau `dist/` secara langsung.

## Langkah 2: Ambil bahan
1. `python3 ambil.py N`: peta kitab (pohon judul + unit, panjang L, tebakan jenis, jumlah takhrij).
2. Per unit: `python3 ambil.py NN-UUU --ithaf` (Kitab 0–1 tanpa `--ithaf`). Simpan keluarannya ke file kerja sementara, jangan dimuat semua ke percakapan bila panjang.
3. Unit tanpa indeks Ithaf (lihat PROGRES): cari manual dengan `grep -n "potongan lafaz tanpa harakat" sumber/ithaf.txt` lalu baca rentangnya (`sed -n 'A,Bp'`).

## Langkah 3: Susun secara terprogram (anti-salah kutip)
1. Tulis generator Python kecil per unit dengan dua helper:
   - `grab(teks_ithaf, awal, akhir)`: mengiris kutipan Ithaf langsung dari keluaran `ambil.py` (buang penanda `‹akhir hlm.›`, rapikan spasi) untuk `<figure class="dalil">`. Halaman `<cite>` = halaman penanda sesudah kutipan.
   - `mf_gold(rows)`: membuat tabel kosakata 3 kolom standar dan mengisi `mfn`.
2. Terjemah `tr` utuh, paragraf demi paragraf mengikuti matan. Pasang `<sup class="fn">n</sup>` persis di posisi `[n]` keluaran `ambil.py`.
3. Periksa tiap takhrij, isi `dk` untuk semuanya. Bila ada `df`/`mw`/`la`, tulis `tk`.
4. Tentukan jenis (`jn`) dengan jujur, lalu penuhi ambang di PANDUAN §5 (`AMBANG`).
5. Tulis ke `syarah/NN/NN-UUU.json`. Sekali per kitab: `syarah/NN/kitab.json` (`id`, `intro` + `.peta`, `ks`, `hd` untuk semua judul).

## Langkah 4: Verifikasi dan build
1. `python3 cek_mutu.py NN-UUU` (atau `NN-UUU..NN-VVV`) → perbaiki sampai `TOTAL ISSUES: 0`.
2. `python3 build.py N` → tanpa GALAT. Perhatikan ukuran file (batas Kitabuna 10 MB per file).
3. Akhir kitab: `python3 cek_mutu.py N --lengkap` → 0.
4. Perbarui `PROGRES.md`: unit selesai, istilah baku baru, tokoh baru, catatan sumber, baris baru di Log chat.

## Bila menggarap banyak unit dengan beberapa agen
- Bagi per rentang unit dalam satu kitab (±5–10 unit per agen); tiap agen menulis file unitnya sendiri, sehingga tidak ada bentrok file.
- Maksimal 2–4 agen paralel per tahap. Lewati unit yang sudah lulus `cek_mutu.py` (exit 0) agar bisa dilanjutkan tanpa mengulang.
- `kitab.json` dan `PROGRES.md` hanya ditulis oleh sesi utama.
