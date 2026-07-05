# Training Directory - Solar Panel Cleaning System

Folder untuk training YOLO model deteksi dan klasifikasi kekotoran panel surya.

**Author:** Muhammad Ridho Assidiqi — 22/505759/SV/21913  
**Institution:** Universitas Gadjah Mada, Sekolah Vokasi  
**Program Studi:** Teknologi Rekayasa Instrumentasi dan Kontrol  
**Year:** 2026

---

## 🚀 Quick Start

```bash
cd training
run_app.bat          # Windows
# atau
python app.py        # Linux/Mac
```

---

## 📁 Struktur Folder

```
training/
├── app.py                    # Main GUI app (Tkinter)
├── run_app.bat              # Windows launcher
├── requirements.txt         # Dependencies
├── colab_training.ipynb     # Google Colab notebook (alternatif)
│
├── components/              # Reusable UI components
│   ├── button.py
│   ├── dialog.py
│   ├── header.py
│   ├── image_viewer.py
│   ├── input.py
│   └── detection_labeler.py # Bounding box annotation tool
│
├── pages/                   # GUI pages
│   ├── dataset_page.py      # Dataset management + annotation
│   ├── training_page.py     # Model training + monitoring
│   ├── tester_page.py       # Model testing (image/webcam/batch)
│   └── analytics_page.py    # Training results + report generation
│
├── utils/                   # Utility functions
│   ├── dataset_utils.py     # Dataset operations (add, split, stats)
│   ├── training_utils.py    # Training pipeline (detect + classify)
│   ├── model_utils.py       # Model loading + GPU management
│   ├── test_utils.py        # Single/batch/webcam testing
│   ├── two_stage_tester.py  # Two-stage pipeline testing
│   ├── analytics_utils.py   # Training metrics extraction
│   ├── analysis_tools.py    # Report generation (evaluasi model)
│   ├── confidence_analysis.py # Confidence distribution analysis
│   └── crop_dataset.py      # Panel crop → classification dataset
│
├── dataset/                 # Dataset
│   ├── classification/      # 4 kelas (train/val split)
│   │   ├── train/
│   │   │   ├── bersih/
│   │   │   ├── kotor_ringan/
│   │   │   ├── kotor_sedang/
│   │   │   └── kotor_berat/
│   │   └── val/
│   │       └── ...
│   └── detection/           # YOLO format (images + labels)
│       ├── images/
│       ├── labels/
│       └── data.yaml
│
├── runs/                    # Training output
│   ├── classify/            # Classification model runs
│   └── detect/              # Detection model runs
│
├── models/                  # Pre-trained base models
│   ├── yolo11n.pt           # YOLOv11n detection base
│   └── yolo11n-cls.pt       # YOLOv11n-cls classification base
│
├── analysis_output/         # Generated analysis & evaluation reports
│
├── GUIDE.md                 # Training & testing guide
├── ANALYSIS.md              # Analysis & evaluation report guide
│
└── old/                     # Legacy scripts (deprecated)
```

---

## 🎯 Fitur GUI

### 1. Dataset Manager
- Browse, add, move, delete images
- Auto-organize ke folder train/val
- Preview images

### 2. Training
- Panel detection (YOLOv11n — object detection, 1 kelas)
- Dirt classification (YOLOv11n-cls — image classification, 4 kelas)
- Configurable: epochs, batch size, image size, learning rate
- Real-time training log
- Early stopping (patience 20 epoch)
- GPU memory auto-clear

### 3. Model Tester
- Test dengan images atau webcam
- Support single model atau two-stage
- Visual results dengan bounding box

### 4. Analytics
**Section 1: Training Results**
- Loss & accuracy curves
- Confusion matrix
- Validation samples
- Export metrics summary

**Section 2: Generate Reports (Evaluasi Model)**
- 📊 Confidence Analysis
- 📈 Confusion Matrix
- 🔍 Error Analysis
- ⚡ Inference Speed Test
- 📉 Training Curves
- 📊 Per-Class Performance
- 📋 Training Report
- 🎯 Generate All (18 files)

Output: `training/analysis_output/`

---

## 📊 Two-Stage Detection Pipeline

### Stage 1: Panel Detection (YOLOv11n)
- **Task**: Object detection — lokasi panel surya dalam frame
- **Confidence threshold**: ≥ 0.7
- **Model file**: `panel_detection_best.pt`
- **Output**: Bounding box panel → crop + padding 10%

### Stage 2: Dirt Classification (YOLOv11n-cls)
- **Task**: Image classification — tingkat kekotoran panel
- **Confidence threshold**: ≥ 0.7
- **Model file**: `dirt_classification_best.pt`
- **Classes**: bersih, kotor_ringan, kotor_sedang, kotor_berat

### Weighted Score Formula
```
S = 100 × w × (0.7 + 0.3 × confidence)

w = {bersih: 0, kotor_ringan: 1, kotor_sedang: 2, kotor_berat: 3}
```

---

## 📚 Dokumentasi Lengkap

- **[GUIDE.md](GUIDE.md)** - Panduan lengkap training & testing
- **[ANALYSIS.md](ANALYSIS.md)** - Panduan generate laporan analisis & evaluasi model

---

## ⚙️ Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Atau gunakan virtual environment (recommended)
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

---

## 📊 Expected Results

**Detection Model (Stage 1 — Panel Detection) — run `panel_detection_yolo11_v19`:**
- mAP@0.5: 99,43%
- mAP@0.5:0.95: 90,93%
- Precision: 97,58%
- Recall: 99,46%
- Epoch konvergensi: 50/50 (batch 16, AdamW)

**Classification Model (Stage 2 — Dirt Classification) — run `dirt_classification_yolo11_v14`:**
- Top-1 Accuracy: 98,43%
- Best Validation Loss: 0,0790 (epoch 24); training loss epoch 24 = 0,0014
- Epoch terbaik: 24/50 (early stopping epoch 44, patience 20)
- Catatan: val dari sesi terpisah (anti data leakage); confidence mean 0,9904 (std 0,0489)

**Training Hardware:**
- AMD Ryzen 5 5600H, 16 GB RAM, NVIDIA GTX 1650 (4 GB VRAM)

---

## 🚀 Deploy ke Raspberry Pi

Model files menggunakan format **PyTorch .pt** (bukan ONNX):

```bash
# Copy model Stage 1 (Panel Detection)
scp runs/detect/model_name/weights/best.pt \
    pi@raspberrypi.local:~/image-processing/raspberry-pi/models/panel_detection_best.pt

# Copy model Stage 2 (Dirt Classification)
scp runs/classify/model_name/weights/best.pt \
    pi@raspberrypi.local:~/image-processing/raspberry-pi/models/dirt_classification_best.pt
```

Model paths di `raspberry-pi/config/settings.yaml`:
```yaml
detection:
  panel_model_path: "models/panel_detection_best.pt"
  panel_confidence: 0.7
  dirt_model_path: "models/dirt_classification_best.pt"
  dirt_confidence: 0.7
```

### Verifikasi di Raspberry Pi
```bash
ssh pi@raspberrypi.local
cd ~/image-processing/raspberry-pi

# Windows development:
run_app.bat

# Production:
python main.py

# Buka http://localhost:5000/testing → test detection
```

---

**Author:** Muhammad Ridho Assidiqi — 22/505759/SV/21913  
**Institution:** Universitas Gadjah Mada, Sekolah Vokasi  
**Program Studi:** Teknologi Rekayasa Instrumentasi dan Kontrol  
**Project:** Sistem Pembersih Panel Surya Otomatis  
**Last Updated:** Mei 2026
