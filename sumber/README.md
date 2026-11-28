# Sumber

| File | Isi | Asal |
|---|---|---|
| `ihya-jk.txt` | Matan Ihya + takhrij al-'Iraqi (*al-Mughni 'an Haml al-Asfar*) inline, dipisah tanda `+`. Penanda halaman `PageVxxPyyy` (akhir halaman), cetakan Dar al-Ma'rifah 4 jilid. | OpenITI 0525AH, `0505Ghazali.IhyaCulumDin.JK000001-ara1` |
| `ihya-syamilah.txt` | Matan yang sama dengan judul bertingkat (`### ||` kitab, `|||` bab, `||||` bayan, `|||||` sub). Sebagian halaman bolong / catatan kaki bercampur. Dipakai untuk judul dan pemeriksaan silang. | OpenITI 0525AH, `0505Ghazali.IhyaCulumDin.Shamela0009472-ara1` |
| `ithaf.txt` | *Ithaf as-Sadah al-Muttaqin*, az-Zabidi, cet. 1414 H, jilid 2–10 (**jilid 1 tidak ada**). Mazj: matan Ihya dalam `( … )`. | OpenITI 1225AH, `1205MurtadaZabidi.IthafSada.ShamAY0035035-ara1` |
| `parse.py` | membangun `../data.json` dari JK + Syamilah, membaca `koreksi.json`, menulis `laporan-parse.txt` | |
| `koreksi.json` | koreksi manual: takhrij yang menelan matan (`pisah`), segmen yang keliru dianggap takhrij (`bukan_takhrij`) | |
| `laporan-parse.txt` | hasil terakhir parse: judul gagal, takhrij yang masih dicurigai, potongan otomatis | |
| `index_ithaf.py` | peta unit → rentang baris Ithaf (`ithaf-index.json`) + halaman per baris (`ithaf-halaman.json`) | |

Urutan menjalankan ulang (hanya bila sumber/koreksi berubah):
```
python3 sumber/parse.py        # menolak bila unit yang sudah disyarah bergeser; --paksa hanya atas izin Udox
python3 sumber/index_ithaf.py
python3 build.py --cek
```
Lisensi korpus OpenITI (rilis Zenodo): CC BY-NC-SA 4.0. Teks asalnya dari al-Maktabah asy-Syamilah.
