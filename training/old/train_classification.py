"""
Training YOLO Classification Model
Jalankan di laptop/PC dengan GPU atau Google Colab
"""

from ultralytics import YOLO
import os
from pathlib import Path

def train():
    print("=" * 60)
    print("YOLO Classification Training - Solar Panel Dirt Detection")
    print("=" * 60)
    
    # Check dataset
    dataset_path = Path("dataset")
    if not dataset_path.exists():
        print("\n❌ Dataset folder tidak ditemukan!")
        print("Buat folder 'dataset' dengan struktur:")
        print("  dataset/")
        print("    ├── train/")
        print("    │   ├── bersih/")
        print("    │   ├── kotor_ringan/")
        print("    │   ├── kotor_sedang/")
        print("    │   └── kotor_berat/")
        print("    └── val/")
        return
    
    # Load pretrained model
    print("\n📦 Loading YOLO11n-cls pretrained model...")
    model = YOLO('yolo11n-cls.pt')
    
    # Training configuration
    print("\n🚀 Starting training...")
    print(f"Dataset: {dataset_path.absolute()}")
    
    results = model.train(
        data=str(dataset_path),
        epochs=100,              # Jumlah epoch
        imgsz=224,               # Image size (224x224 untuk classification)
        batch=16,                # Batch size (sesuaikan dengan VRAM)
        device=0,                # GPU 0, atau 'cpu' untuk CPU
        project='runs/classify',
        name='solar_panel',
        patience=15,             # Early stopping
        save=True,
        plots=True,
        augment=True,            # Data augmentation
        
        # Augmentation parameters
        hsv_h=0.015,
        hsv_s=0.7,
        hsv_v=0.4,
        degrees=10,
        translate=0.1,
        scale=0.5,
        flipud=0.5,
        fliplr=0.5,
    )
    
    print("\n✅ Training completed!")
    print(f"Results saved to: runs/classify/solar_panel")
    
    # Export to ONNX
    print("\n📤 Exporting to ONNX format...")
    best_model = YOLO('runs/classify/solar_panel/weights/best.pt')
    best_model.export(format='onnx', simplify=True)
    
    print("\n✅ Model exported!")
    print(f"ONNX model: runs/classify/solar_panel/weights/best.onnx")
    print("\n📋 Next steps:")
    print("1. Copy best.onnx ke raspberry-pi/models/yolo11n_solar.onnx")
    print("2. Test model di Raspberry Pi")

if __name__ == "__main__":
    train()
