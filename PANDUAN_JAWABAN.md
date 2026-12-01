# Panduan Pengerjaan Tugas KNIME — Analitik & Visualisasi Data

## Cara umum memulai setiap soal
1. Buka KNIME → buat workflow baru (New KNIME Workflow).
2. Drag node **CSV Reader** ke canvas → konfigurasi → pilih file CSV soal → Execute (F7).
3. Setiap soal di bawah berisi: alur node → screenshot yang perlu diambil → hasil yang diharapkan → interpretasi.

## Cara menyimpan & mengumpulkan
- Save workflow: **Ctrl+S** (tersimpan di folder workspace KNIME).
- Export untuk diupload: **File → Export KNIME Workflow...** → centang workflow → hasil file **.knwf**.
- Upload file .knwf + CSV + screenshot ke Google Drive atau repo GitHub masing-masing.

---

## SOAL 1 — Outlier Revenue dengan IQR (Sales_Data.csv)

### Workflow
1. **CSV Reader** → baca `Sales_Data.csv`
2. **Numeric Outliers** → pilih kolom `Revenue`, k = 1.5
   - Di tab konfigurasi, opsi *estimation type* pilih **R_3** (lihat catatan di bawah)
   - Opsi penanganan: **"Remove entire row"** → output berisi data bersih
3. **Statistics** (atau **GroupBy** dengan agregasi Mean) pada data SEBELUM pembersihan → hitung mean Revenue
4. **Statistics** / **GroupBy** (Mean) pada data SESUDAH Numeric Outliers → hitung mean Revenue
5. (Opsional) **Box Plot** sebelum & sesudah untuk screenshot pendukung

### Screenshot yang diambil
- Konfigurasi Numeric Outliers, output data bersih (5 baris), dan tabel mean sebelum/sesudah.

### Hasil yang diharapkan
- Data terurut: 250, 300, 320, 1500, 1800, 7200, 9000
- Q1 = 300, Q3 = 1800, IQR = 1500 → batas [−1950, 4050]
- Outlier terdeteksi: **7200 (ID 3) dan 9000 (ID 6)**
- **Mean SEBELUM: 2910.00** | **Mean SESUDAH: 834.00**

### CATATAN PENTING (jelaskan ini di laporan — nilai plus!)
Hasil deteksi outlier IQR bergantung pada metode estimasi kuartil:
- R_7 / interpolasi linear (default banyak tools): Q1=310, Q3=4500 → batas atas 10785 → **tidak ada outlier**
- R_3 (nearest order statistic, default SAS): Q1=300, Q3=1800 → **7200 & 9000 outlier**
Ini terjadi karena dataset sangat kecil (n=7) sehingga kuartil sensitif terhadap metode. Untuk tugas ini gunakan R_3 agar sesuai jawaban yang diharapkan.

### Interpretasi dampak bisnis (poin 4)
- Mean turun 2910 → 834 (−71%). Rata-rata sebelum pembersihan **terdistorsi** oleh 2 transaksi ekstrem dan tidak merepresentasikan penjualan tipikal.
- Setelah pembersihan, analisis (forecasting, target penjualan, segmentasi) menjadi lebih stabil dan tidak bias.
- Sisi lain: kedua transaksi outlier adalah penjualan Electronics bernilai tinggi — jangan langsung dihapus permanen. Periksa dulu apakah ini transaksi valid (pembelian korporat/grosir) atau kesalahan input. Dalam bisnis nyata, outlier valid justru bisa menjadi segmen pelanggan premium yang penting.

---

## SOAL 2 — Linear Correlation (Employee_Performance.csv)

### Workflow
1. **CSV Reader** → `Employee_Performance.csv`
2. **Column Filter** (opsional) → buang kolom `ID`
3. **Linear Correlation** → hitung semua pasangan kolom numerik
4. **Correlation Filter** (opsional) → hanya tampilkan |r| > 0.7

### Screenshot
- Tabel/matriks korelasi dari Linear Correlation node dan view visualnya.

### Hasil yang diharapkan (korelasi Pearson vs Performance)
| Fitur | r | Kekuatan |
|---|---|---|
| Age | +0.969 | sangat kuat |
| Projects | +0.968 | sangat kuat |
| Experience | +0.940 | sangat kuat |
| Training_Hours | −0.904 | sangat kuat (negatif) |

**Semua fitur lolos threshold |r| > 0.7.**

### Interpretasi (poin 3)
- Age, Projects, dan Experience berkorelasi positif kuat → karyawan lebih tua/berpengalaman/mengerjakan lebih banyak proyek cenderung berkinerja lebih tinggi.
- Training_Hours berkorelasi negatif kuat — pada data ini jam pelatihan lebih banyak diberikan ke karyawan muda/junior, sehingga berkorelasi terbalik dengan Performance (korelasi ≠ kausalitas).
- Untuk prediksi: fitur-fitur ini dapat dipakai sebagai variabel input model regresi/ML untuk memprediksi Performance. Waspada: Age, Experience, Projects saling berkorelasi tinggi satu sama lain (multikolinearitas) → cukup gunakan 1–2 fitur utama (mis. Experience dan Projects) agar model tidak redundan.

---

## SOAL 3 — K-Means Clustering k=3 (Customer_Segmentation.csv)

### Workflow
1. **CSV Reader** → `Customer_Segmentation.csv`
2. **Normalizer** (disarankan, Min-Max) → normalisasi Age, Income, Spending_Score
3. **k-Means** → jumlah klaster = 3
4. **Color Manager** + **Scatter Plot** (Income vs Spending_Score, warna = cluster) untuk visualisasi
5. **Pivoting/GroupBy** (opsional) → rata-rata tiap klaster untuk interpretasi

### Screenshot
- Scatter plot dengan warna klaster dan tabel anggota klaster.

### Hasil yang diharapkan (3 klaster)
| Klaster | Anggota | Profil |
|---|---|---|
| A | ID 1, 6 | Muda (~22.5 th), Income rendah (~21), Spending tinggi (~82.5) → **"Young Spenders"** |
| B | ID 2, 3 | Usia ~27.5, Income ~30, Spending sedang (~50) → **"Middle Average"** |
| C | ID 4, 5, 7 | Usia ~40, Income tinggi (~65), Spending rendah (~15) → **"Wealthy Conservatives"** |

### Interpretasi (poin 2)
- Klaster A: pelanggan muda berpenghasilan rendah tapi sangat aktif berbelanja → cocok untuk promo bundling, loyalty program, diskon mahasiswa.
- Klaster B: segmen transisi/menengah → target upselling untuk menaikkan spending score.
- Klaster C: pendapatan tinggi namun spending rendah → potensi belum tergarap; strategi: penawaran produk premium, kampanye personalized untuk mengaktifkan belanja.

---

## SOAL 4 — Regresi Linear House Price (House_Price.csv)

### Workflow
1. **CSV Reader** → `House_Price.csv`
2. **Partitioning** → relative 70% (training) / 30% (testing), metode *Take from top*
3. **Linear Regression Learner** → target `Price`, fitur `Size_m2` dan `Rooms` (input = port atas 70%)
   - ⚠️ `Distance_to_City` dikecualikan: hanya 4 baris training sementara 3 prediktor + intercept = 4 parameter (KNIME mewajibkan jumlah data > jumlah parameter). Distance juga hampir kolinear sempurna dengan Size (r≈0.99) → multikolinearitas.
4. **Regression Predictor** → input model + port bawah (test 30%) → output kolom `Prediction (Price)`
5. **Numeric Scorer** → bandingkan kolom `Price` vs `Prediction (Price)` → output R², RMSE, MAE

### Screenshot
- Workflow lengkap + output Numeric Scorer (R², RMSE).

### Hasil (terverifikasi di KNIME 5.8.3)
- Split "Take from top" (train ID 1–4, test ID 5–6), fitur Size_m2 + Rooms:
  - Prediksi: ID 5 → **357.5** (aktual 380); ID 6 → **477.5** (aktual 500)
  - **R² = 0.859, RMSE = 22.5, MAE = 22.5, MSE = 506.25**

### Interpretasi (poin 3)
- R² = 0.859 → model menjelaskan ~86% variasi harga pada data testing; RMSE 22.5 → rata-rata kesalahan prediksi ±22.5 satuan harga (≈5% dari rentang harga) — cukup baik untuk dataset ini.
- Size_m2 dan Rooms berpengaruh positif pada harga (semakin besar/banyak kamar → harga naik).
- Dengan hanya 6 data (4 train, 2 test), evaluasi tetap tidak stabil — pada data nyata dibutuhkan lebih banyak sampel atau cross-validation. Distance_to_City dihapus sebagai bagian dari feature selection karena multikolinearitas dengan Size_m2.

---

## SOAL 5 — Analisis What-If Profit (Production.csv)

### Workflow
1. **CSV Reader** → `Production.csv`
2. **Math Formula** → ekspresi: `$Revenue$ - $Cost$` → kolom baru `Profit`
3. **Math Formula** (simulasi) → `$Revenue$ - ($Cost$ * 1.10)` → kolom `Profit_simulasi`
4. **GroupBy** → SUM dari `Profit` dan `Profit_simulasi` → total sebelum & sesudah
5. (Opsional) **Math Formula** tambahan: `Profit_simulasi - Profit` untuk delta per produk

### Screenshot
- Konfigurasi Math Formula + tabel output dengan kolom Profit & Profit_simulasi + total GroupBy.

### Hasil yang diharapkan
| Produk | Profit awal | Profit (+10% cost) | Δ |
|---|---|---|---|
| A | 300 | 230 | −70 |
| B | 700 | 570 | −130 |
| C | 700 | 620 | −80 |
| D | 800 | 700 | −100 |
| **Total** | **2500** | **2120** | **−380** |

Total profit turun **380 (−15.2%)**, tepat sebesar 10% dari total cost (3800).

### Interpretasi & rekomendasi efisiensi (poin 3)
- Kenaikan biaya 10% memangkas profit 15.2% — sensitivitas profit terhadap biaya lebih besar 1.5x, karena margin tipis.
- Produk B paling terdampak absolut (−130) karena cost terbesar; produk D paling tahan (margin tertinggi 44%).
- Rekomendasi: (a) negosiasi kontrak jangka panjang/hedging harga bahan, (b) cari pemasok alternatif untuk produk B & C, (c) naikkan harga jual produk bermargin tipis atau dorong volume produk D yang marginnya paling sehat, (d) audit efisiensi produksi untuk menekan cost per unit.
