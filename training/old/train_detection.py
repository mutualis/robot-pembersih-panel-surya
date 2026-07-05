"""
Training YOLO Object Detection Model
Jalankan di laptop/PC dengan GPU atau Google Colab
"""

from ultralytics import YOLO
import os
from pathlib import Path

def train():
    print("=" * 60)
    print("YOLO Object Detection Training - Solar Panel Dirt Detection")
    print("=" * 60)
    
    # Check dataset
    data_yaml = Path("dataset/data.yaml")
    if not data_yaml.exists():
        print("\n❌ File data.yaml tidak ditemukan!")
        print("Buat file 'dataset/data.yaml' dengan format:")
        print("""
path: ../dataset
train: images/train
val: images/val

names:
  0: dust
  1: bird_dropping
  2: leaf
  3: mud
        """)
        return
    
    # Load pretrained model
    print("\n📦 Loading YOLO11n pretrained model...")
    model = YOLO('yolo11n.pt')
    
    # Training configuration
    print("\n🚀 Starting training...")
    print(f"Dataset config: {data_yaml.absolute()}")
    
    results = model.train(
        data=str(data_yaml),
        epochs=100,
        imgsz=640,               # Image size untuk detection
        batch=16,
        device=0,
        project='runs/detect',
        name='solar_panel',
        patience=20,
        save=True,
        plots=True,
        
        # Augmentation
        augment=True,
        hsv_h=0.015,
        hsv_s=0.7,
        hsv_v=0.4,
        degrees=10,
        translate=0.1,
        scale=0.5,
        flipud=0.5,
        fliplr=0.5,
        mosaic=1.0,
        mixup=0.1,
    )
    
    print("\n✅ Training completed!")
    print(f"Results saved to: runs/detect/solar_panel")
    
    # Export to ONNX
    print("\n📤 Exporting to ONNX format...")
    best_model = YOLO('runs/detect/solar_panel/weights/best.pt')
    best_model.export(format='onnx', simplify=True)
    
    print("\n✅ Model exported!")
    print(f"ONNX model: runs/detect/solar_panel/weights/best.onnx")
    print("\n📋 Next steps:")
    print("1. Copy best.onnx ke raspberry-pi/models/yolo11n_solar.onnx")
    print("2. Test model di Raspberry Pi")

if __name__ == "__main__":
    train()
