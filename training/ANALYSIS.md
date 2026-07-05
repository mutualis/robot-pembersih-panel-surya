# Analysis Tools - Laporan Analisis & Evaluasi Model

Panduan untuk membuat laporan analisis dan evaluasi performa model klasifikasi.

## 🎯 Quick Start

1. **Buka Training App**
   ```bash
   python run_app.bat
   ```

2. **Go to Analytics Tab → Generate Reports**

3. **Pilih Model Classification** (dari list kiri)

4. **Generate Analysis:**
   - Click individual button untuk analisis tertentu
   - Atau click **"Generate All"** untuk semua (18 files)

5. **Output Location:**
   ```
   training/analysis_output/
   ```

6. **Ekspor:**
   ```
   Salin file dari analysis_output/ ke folder dokumentasi sesuai kebutuhan
   ```

---

## 📊 7 Analysis Tools

### 1. Confidence Analysis 📊

**Output (5 files):**
- `confidence_histogram.png` - Histogram distribusi confidence
- `confidence_statistics.txt` - Mean, median, std per kelas
- `formula_comparison.txt` - Perbandingan 3 formula
- `ablation_study.txt` - Optimasi parameter α
- `ablation_ranges.png` - Plot rentang score

**Kegunaan:**
- Distribusi confidence score model
- Perbandingan formula weighted score
- Ablation study parameter

---

### 2. Confusion Matrix 📈

**Output (3 files):**
- `confusion_matrix_detailed.png` - Matrix dengan counts
- `confusion_matrix_normalized.png` - Matrix dalam %
- `classification_report.txt` - Precision, recall, F1-score

**Kegunaan:**
- Evaluasi model klasifikasi
- Tabel performa per kelas

---

### 3. Error Analysis 🔍

**Output (1 file):**
- `error_analysis.txt` - Top 20 misclassified images + patterns

**Kegunaan:**
- Identifikasi pola kesalahan klasifikasi
- Diagnosa kelas yang sering tertukar

---

### 4. Inference Speed Test ⚡

**Output (2 files):**
- `inference_speed.txt` - Mean, median, FPS
- `inference_speed_histogram.png` - Distribusi waktu

**Kegunaan:**
- Pengukuran kecepatan inferensi
- Tabel performa komputasi

---

### 5. Training Curves 📉

**Output (4 files):**
- `training_loss.png` - Train vs validation loss
- `training_accuracy.png` - Top-1 & Top-5 accuracy
- `learning_rate.png` - Learning rate schedule
- `training_summary.png` - Combined 2x2 grid

**Kegunaan:**
- Visualisasi proses training
- Analisis konvergensi model

---

### 6. Per-Class Performance 📊

**Output (2 files):**
- `per_class_performance.txt` - Accuracy & confidence per kelas
- `per_class_performance.png` - Bar charts

**Kegunaan:**
- Evaluasi model per kelas
- Analisis performa tiap kategori

---

### 7. Training Report 📋

**Output (1 file):**
- `training_report.txt` - Comprehensive summary

**Kegunaan:**
- Ringkasan lengkap hasil training
- Model information & metrics

---

## 📦 Total Output

**18 files** yang bisa di-generate:

| Type | Count | Files |
|------|-------|-------|
| Images (PNG) | 10 | Histogram, plots, curves, matrices |
| Text (TXT) | 8 | Statistics, reports, analysis |

---

## ⚙️ Requirements

### 1. Model Sudah Trained
```
runs/classify/model_name/weights/best.pt
```

### 2. Dataset Validasi Tersedia
```
dataset/classification/val/
├── bersih/
├── kotor_ringan/
├── kotor_sedang/
└── kotor_berat/
```

### 3. Minimal Samples
- Recommended: 100-200 images per class
- Minimum: 50 images total

---

## 💡 Tips

### Generate All Analysis
- Estimasi waktu: 5-10 menit
- Total 18 files
- Semua tersimpan otomatis di `analysis_output/`

### Untuk Dokumentasi
- Format gambar: PNG (300 DPI)
- Format text: UTF-8
- Mudah diintegrasikan ke dokumen teknis

### Troubleshooting

**Error: "No validation images found"**
```bash
# Check dataset path
ls dataset/classification/val/
```

**Error: "Model not found"**
```bash
# Check model exists
ls runs/classify/*/weights/best.pt
```

**Warning: "Few samples"**
- Tambah lebih banyak gambar validasi
- Minimum 50 images total

---

## 📚 Kategori Output

| Kategori | Tools | Files |
|----------|-------|-------|
| Hasil Training | Training Curves, Report | 5 files |
| Evaluasi Model | Confusion Matrix, Per-Class | 5 files |
| Distribusi Confidence | Confidence Analysis | 2 files |
| Perbandingan Formula | Confidence Analysis | 1 file |
| Ablation Study | Confidence Analysis | 2 files |
| Error Analysis | Error Analysis | 1 file |
| Inference Speed | Speed Test | 2 files |

**Total: 18 files**

---

## 🚀 Workflow

```
1. Train Model
   ↓
2. Open Analytics Tab
   ↓
3. Select Model
   ↓
4. Click "Generate All"
   ↓
5. Wait 5-10 minutes
   ↓
6. Review files in analysis_output/
   ↓
7. Ekspor file ke folder dokumentasi sesuai kebutuhan
```

---

## 📝 Example Usage

```bash
# 1. Buka GUI
python run_app.bat

# 2. Go to Analytics → Generate Reports

# 3. Select model: dirt_classification_v1

# 4. Click "Generate All"

# 5. Wait for completion

# 6. Check output
ls analysis_output/
```

---

**Author:** Muhammad Ridho Assidiqi  
**Institution:** Universitas Gadjah Mada  
**Project:** Sistem Pembersih Panel Surya Otomatis
