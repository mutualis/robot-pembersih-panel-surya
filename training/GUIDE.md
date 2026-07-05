# Training & Testing Guide

Panduan lengkap untuk training model dan testing.

## 📖 Table of Contents

1. [Dataset Preparation](#dataset-preparation)
2. [Training Models](#training-models)
3. [Testing Models](#testing-models)
4. [Two-Stage Detection](#two-stage-detection)
5. [Troubleshooting](#troubleshooting)

---

## Dataset Preparation

### Classification Dataset (4 Classes)

**Struktur:**
```
dataset/classification/
├── train/
│   ├── bersih/          # 150-200 images
│   ├── kotor_ringan/    # 150-200 images
│   ├── kotor_sedang/    # 150-200 images
│   └── kotor_berat/     # 150-200 images
└── val/
    └── (20% dari train)
```

**Requirements:**
- Total: 600-800 images
- Format: JPG, JPEG, PNG
- Resolution: 640x640 recommended
- Balanced classes

### Detection Dataset (YOLO Format)

**Struktur:**
```
dataset/detection/
├── images/
│   ├── train/           # 500+ images dengan panel
│   └── val/             # 100+ images
├── labels/
│   ├── train/           # YOLO format: class x y w h
│   └── val/
└── data.yaml
```

**Label Format:**
```
# panel_001.txt
0 0.5 0.5 0.8 0.6
# class_id center_x center_y width height (normalized 0-1)
```

**Annotation Tools:**
- LabelImg: `pip install labelImg`
- Roboflow: https://roboflow.com
- CVAT: https://cvat.org

---

## Training Models

### Via GUI (Recommended)

1. **Buka Training App**
   ```bash
   python run_app.bat
   ```

2. **Go to Training Tab**
   - Select training mode:
     - **Single-Stage**: Classification 4 kelas
     - **Stage 1**: Panel detection saja
     - **Stage 2**: Dirt classification saja
     - **Two-Stage**: Train kedua model

3. **Set Parameters**
   - Epochs: 50-150 (default: 100)
   - Batch size: 8-16 (default: 8)
   - Image size: 640 (default)

4. **Start Training**
   - Click "Start Training"
   - Monitor progress di log panel
   - Training akan auto-stop jika converged

5. **View Results**
   - Go to Analytics tab
   - Select training result
   - View metrics, plots, confusion matrix

### Via Command Line

```bash
# Classification
python train.py --mode single --epochs 100 --batch 8

# Detection
python train.py --mode stage1 --epochs 100 --batch 8

# Both
python train.py --mode two-stage --epochs 100 --batch 8
```

**Training Time:**
- Classification: 2-3 hours (GPU RTX 3060)
- Detection: 2-3 hours (GPU RTX 3060)

**Output:**
```
runs/
├── classify/
│   └── model_name/
│       └── weights/
│           ├── best.pt
│           └── best.onnx
└── detect/
    └── model_name/
        └── weights/
            ├── best.pt
            └── best.onnx
```

---

## Testing Models

### Via GUI

1. **Go to Model Tester Tab**

2. **Select Mode:**
   - **Single Model**: Test 1 model saja
   - **Two-Stage**: Test detection + classification

3. **Load Model(s)**
   - Single: Click "Pilih Model"
   - Two-Stage: Load detection & classification models

4. **Load Test Image**
   - Click "Pilih Foto Panel Surya"
   - Browse ke test image

5. **Run Test**
   - Click "Test Detection"
   - View results di panel kanan

### Via Command Line

```bash
# Test on images
python test.py --mode single --source images
python test.py --mode two-stage --source images

# Test on webcam
python test.py --mode single --source webcam
python test.py --mode two-stage --source webcam
```

### Interpretasi Hasil

**Confidence Score:**
- **>90%**: Excellent - Sangat yakin
- **70-90%**: Good - Cukup yakin
- **50-70%**: Fair - Perlu review
- **<50%**: Poor - Tidak reliable

**Dirt Level:**
- **0-30**: Bersih - No cleaning
- **30-120**: Kotor ringan - Optional
- **120-220**: Kotor sedang - Recommended
- **≥220**: Kotor berat - Required

---

## Two-Stage Detection

### Overview

```
Input Image
     ↓
[Stage 1: Panel Detection]
     ↓ (If panel detected)
[Crop Panel Region]
     ↓
[Stage 2: Dirt Classification]
     ↓
Decision: Clean or Trigger Cleaning
```

### Keuntungan

- ✅ Lebih akurat (95-97% vs 92-94%)
- ✅ Robust terhadap background noise
- ✅ Tidak salah deteksi objek lain
- ✅ Industry standard approach

### Training Two-Stage

**Step 1: Train Detection Model**
```bash
python train.py --mode stage1 --epochs 100
```

**Step 2: Train Classification Model**
```bash
python train.py --mode stage2 --epochs 100
```

**Or train both:**
```bash
python train.py --mode two-stage --epochs 100
```

### Testing Two-Stage

**Via GUI:**
1. Go to Model Tester
2. Select "Two-Stage" mode
3. Load detection model
4. Load classification model
5. Test image

**Via CLI:**
```bash
python test.py --mode two-stage --source images
```

### Deployment

**Copy models ke Raspberry Pi:**
```bash
scp runs/detect/panel_detection/weights/best.onnx \
    pi@raspberrypi.local:~/image-processing/raspberry-pi/models/panel_detection.onnx

scp runs/classify/dirt_classification/weights/best.onnx \
    pi@raspberrypi.local:~/image-processing/raspberry-pi/models/dirt_classification.onnx
```

**Update config di Raspberry Pi:**
```yaml
# raspberry-pi/config/settings.yaml
detection:
  use_two_stage: true
  panel_model_path: "models/panel_detection.onnx"
  dirt_model_path: "models/dirt_classification.onnx"
```

---

## Troubleshooting

### Training Issues

**Problem: CUDA out of memory**
```bash
# Reduce batch size
python train.py --mode single --batch 4
```

**Problem: Low accuracy (<80%)**
- Collect more data (minimum 600 images)
- Check data quality (blur, overexposed?)
- Balance classes (sama banyak per class)
- Increase epochs (100-150)
- Try different augmentation

**Problem: Overfitting (val loss > train loss)**
- Add more validation data
- Reduce model complexity
- Add data augmentation
- Early stopping (automatic)

### Testing Issues

**Problem: "No panel detected"**
- Detection model belum trained dengan baik
- Test image berbeda dari training data
- Lower confidence threshold (0.3)
- Retrain dengan more data

**Problem: Wrong classification**
- Classification model perlu more data
- Check crop dari detection benar
- Review training data quality
- Retrain dengan balanced dataset

**Problem: Slow inference (>200ms)**
- Use ONNX format (bukan .pt)
- Reduce image size (320x320)
- Use INT8 quantization
- Upgrade hardware (Pi 5 recommended)

### Dataset Issues

**Problem: Imbalanced classes**
```bash
# Check class distribution
python -c "
import os
for cls in ['bersih', 'kotor_ringan', 'kotor_sedang', 'kotor_berat']:
    path = f'dataset/classification/train/{cls}'
    count = len(os.listdir(path))
    print(f'{cls}: {count} images')
"
```

**Solution:**
- Collect more data untuk class yang kurang
- Use data augmentation
- Use class weights saat training

---

## Performance Targets

| Metric | Target | Acceptable |
|--------|--------|------------|
| Classification Accuracy | >95% | >90% |
| Detection mAP50 | >95% | >90% |
| Inference Time (Pi 5) | <100ms | <150ms |
| False Positive Rate | <3% | <5% |

---

## Next Steps

1. ✅ Prepare dataset (600-800 images)
2. ✅ Train model (2-3 hours)
3. ✅ Validate performance (>90% accuracy)
4. ✅ Test on sample images
5. ✅ Generate analysis reports (evaluasi model)
6. ✅ Deploy to Raspberry Pi
7. ✅ Monitor production performance

---

**Need Help?**
- Check [ANALYSIS.md](ANALYSIS.md) untuk generate laporan analisis & evaluasi model
- Check [README.md](README.md) untuk overview
- Contact: Muhammad Ridho Assidiqi
