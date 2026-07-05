# Analysis Output Folder

Folder ini berisi hasil analisis yang di-generate dari GUI Training.

## 📊 Output Files

Ketika Anda generate analysis dari tab "Analytics" → "Generate Reports", semua file akan disimpan di sini:

### Confidence Analysis (5 files)
- `confidence_histogram.png`
- `confidence_statistics.txt`
- `formula_comparison.txt`
- `ablation_study.txt`
- `ablation_ranges.png`

### Confusion Matrix (3 files)
- `confusion_matrix_detailed.png`
- `confusion_matrix_normalized.png`
- `classification_report.txt`

### Error Analysis (1 file)
- `error_analysis.txt`

### Inference Speed (2 files)
- `inference_speed.txt`
- `inference_speed_histogram.png`

### Training Curves (4 files)
- `training_loss.png`
- `training_accuracy.png`
- `learning_rate.png`
- `training_summary.png`

### Per-Class Performance (2 files)
- `per_class_performance.txt`
- `per_class_performance.png`

### Training Report (1 file)
- `training_report.txt`

**Total: 18 files**

---

## 🔄 Workflow

1. **Generate** - Generate analysis dari GUI (output ke folder ini)
2. **Review** - Review hasil analisis di folder ini
3. **Export** - Salin file yang dibutuhkan ke folder dokumentasi/publikasi
4. **Use** - Gunakan pada dokumen atau laporan teknis

---

## 📝 Notes

- Folder ini di-gitignore (kecuali README.md)
- File di sini bersifat temporary untuk review
- Setelah review, salin ke folder dokumentasi
- Bisa re-generate kapan saja tanpa overwrite dokumen

---

**Location:** `training/analysis_output/`  
**Purpose:** Temporary storage untuk review sebelum diekspor ke dokumentasi
