# Tugas KNIME — Analitik & Visualisasi Data

Lima workflow KNIME (dibuat & diverifikasi di KNIME Analytics Platform 5.8.3) untuk tugas Modul #10.

## Isi

| Soal | Workflow `.knwf` | Topik |
|---|---|---|
| 1 | `Soal1_Sales_Outlier.knwf` | Deteksi & penghapusan outlier Revenue (metode IQR) |
| 2 | `Soal2_Employee_Correlation.knwf` | Linear Correlation fitur → Performance |
| 3 | `Soal3_Customer_KMeans.knwf` | Segmentasi pelanggan, K-Means k=3 |
| 4 | `Soal4_HousePrice_Regression.knwf` | Regresi linear prediksi Price, split 70/30 |
| 5 | `Soal5_Production_WhatIf.knwf` | What-if: dampak kenaikan Cost 10% pada Profit |

- `deliverables/screenshots/` — screenshot workflow & tabel hasil tiap soal
- `*.csv` (di root dan `knime-workspace/<Soal>/data/`) — dataset
- `PANDUAN_JAWABAN.md` — panduan node-per-node + interpretasi tiap soal
- `knime-workspace/` — workflow KNIME utuh (bisa langsung di-import/dibuka)

## Ringkasan hasil

1. **Outlier IQR**: Revenue 7200 & 9000 terdeteksi outlier (Numeric Outliers, estimation type R_3). Mean Revenue 2910 → **834** setelah pembersihan — outlier menggelembungkan mean ~3.5x.
2. **Korelasi**: semua fitur kuat terhadap Performance (|r|>0.7): Age +0.969, Projects +0.968, Experience +0.940, Training_Hours −0.904.
3. **K-Means k=3**: {ID 1,6} muda low-income high-spender; {ID 2,3} segmen menengah; {ID 4,5,7} high-income low-spender.
4. **Regresi linear** (fitur Size_m2 + Rooms; Distance_to_City dihapus — multikolinearitas & n>parameter): **R²=0.859, RMSE=22.5** (prediksi 357.5 & 477.5 vs aktual 380 & 500).
5. **What-if**: Profit total 2500 → **2120** jika Cost naik 10% (−380 = −15.2%).

## Cara membuka

`File → Import KNIME Workflow…` di KNIME Analytics Platform, pilih file `.knwf`. Setiap workflow memuat dataset lewat `knime://knime.workflow/data/…` (CSV sudah tertanam di dalam workflow).
# tugas-knime
