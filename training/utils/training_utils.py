"""
Training Utilities - Logic for Model Training

Utilitas untuk training model YOLO11 dengan dua mode:
- Stage 1: Panel Detection (YOLO11n Detection)
- Stage 2: Dirt Classification (YOLO11n Classification)

Mendukung GPU (CUDA) dan CPU training.
Model otomatis di-export ke format ONNX setelah training.

Author: Muhammad Ridho Assidiqi
Institution: Universitas Gadjah Mada
"""

from pathlib import Path
from ultralytics import YOLO
import torch


class TrainingUtils:
    """Utility class for training operations"""
    
    @staticmethod
    def train_two_stage():
        """
        Train two-stage detection system
        Stage 1: Panel Detection (YOLO11 Detection)
        Stage 2: Dirt Classification (YOLO11 Classification)
        """
        print("\n" + "="*60)
        print("TWO-STAGE DETECTION TRAINING PIPELINE (YOLO11)")
        print("Solar Panel Dirt Detection System")
        print("="*60)
        
        # Train Stage 1
        print("\nMemulai Stage 1 training...")
        TrainingUtils.train_stage1_panel_detection()
        
        # Train Stage 2
        print("\nMemulai Stage 2 training...")
        TrainingUtils.train_stage2_dirt_classification()
        
        print("\n" + "="*60)
        print("SEMUA TRAINING SELESAI!")
        print("="*60)
        print("\nLangkah selanjutnya:")
        print("1. Validasi model: python validate.py")
        print("2. Test model: python test.py")
        print("3. Deploy ke Raspberry Pi")
    
    @staticmethod
    def clear_gpu_memory():
        """Clear GPU memory cache"""
        try:
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                torch.cuda.synchronize()
                print("GPU memory cleared")
        except Exception as e:
            print(f"Warning: Could not clear GPU memory: {e}")
    
    @staticmethod
    def train_stage1_panel_detection(epochs=100, imgsz=640, batch=16, device=None):
        """
        Stage 1: Train panel detection model
        Detects whether there is a solar panel in the image
        Uses YOLO11 for better accuracy and efficiency
        
        Args:
            epochs: Number of training epochs
            imgsz: Image size
            batch: Batch size
            device: Device to use ('cuda', 'cpu', or None for auto-detect)
        """
        print("\n" + "="*60)
        print("STAGE 1: PANEL DETECTION TRAINING (YOLO11)")
        print("="*60)
        
        # Clear GPU memory before training
        TrainingUtils.clear_gpu_memory()
        
        # Check GPU (use provided device or auto-detect)
        if device is None:
            device = 'cuda' if torch.cuda.is_available() else 'cpu'
        print(f"Using device: {device}")
        
        # Load pretrained detection model (YOLO11)
        model = YOLO('yolo11n.pt')  # YOLO11 Nano detection model
        
        # Get absolute path to dataset folder
        dataset_dir = Path(__file__).parent.parent / "dataset" / "detection"
        dataset_dir = dataset_dir.resolve()
        print(f"Dataset directory: {dataset_dir}")
        
        if not dataset_dir.exists():
            raise FileNotFoundError(f"Dataset folder not found: {dataset_dir}")
        
        # Create a temporary data.yaml with absolute paths
        import yaml
        data_yaml_path = dataset_dir / "data.yaml"
        
        # Read original data.yaml
        with open(data_yaml_path, 'r') as f:
            data_config = yaml.safe_load(f)
        
        # Update with absolute paths
        data_config['path'] = str(dataset_dir)
        
        # Write temporary data.yaml
        temp_yaml_path = dataset_dir / "data_temp.yaml"
        with open(temp_yaml_path, 'w') as f:
            yaml.dump(data_config, f, default_flow_style=False)
        
        print(f"Using dataset config: {temp_yaml_path}")
        
        # Get training output directory
        training_dir = Path(__file__).parent.parent  # training folder
        runs_dir = training_dir / "runs" / "detect"
        runs_dir.mkdir(parents=True, exist_ok=True)
        
        # Training parameters
        results = model.train(
            data=str(temp_yaml_path),  # Dataset config
            epochs=epochs,
            imgsz=imgsz,
            batch=batch,
            device=device,
            
            # Optimization
            optimizer='AdamW',
            lr0=0.001,
            lrf=0.01,
            momentum=0.937,
            weight_decay=0.0005,
            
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
            
            # Logging
            project=str(runs_dir),
            name='panel_detection_yolo11_v1',
            exist_ok=False,
            verbose=True,
            
            # Validation
            val=True,
            patience=20,
            save=True,
            save_period=10,
            
            # Performance
            workers=2,  # Reduced from 8 to prevent RAM overflow
            cache=False,
        )
        
        print("\n" + "="*60)
        print("Stage 1 Training Selesai!")
        print("="*60)
        print(f"Best model: {results.save_dir / 'weights' / 'best.pt'}")
        
        # Clean up temporary file
        if temp_yaml_path.exists():
            temp_yaml_path.unlink()
        
        # Export to ONNX (optional, for reference) - DISABLED due to Python env conflict
        # print("\nExporting to ONNX...")
        # model_best = YOLO(results.save_dir / 'weights' / 'best.pt')
        # model_best.export(format='onnx', imgsz=imgsz, optimize=True, simplify=True, opset=12)
        # print("Stage 1 exported to ONNX")
        print("\nONNX export skipped (not required for testing)")
        
        # Copy .pt model ke folder deploy (Raspberry Pi uses PyTorch format)
        import shutil
        pt_src = results.save_dir / 'weights' / 'best.pt'
        deploy_dir = Path(__file__).parent.parent.parent / 'raspberry-pi' / 'models'
        deploy_dir.mkdir(parents=True, exist_ok=True)
        
        if pt_src.exists():
            deploy_path = deploy_dir / 'panel_detection_best.pt'
            shutil.copy2(str(pt_src), str(deploy_path))
            print(f"Copied to: {deploy_path}")
        
        return results
    
    @staticmethod
    def train_stage2_dirt_classification(epochs=100, imgsz=640, batch=16, device=None):
        """
        Stage 2: Train dirt classification model
        Classifies dirt level: bersih, kotor_ringan, kotor_sedang, kotor_berat
        Uses YOLO11 for better accuracy and efficiency
        
        Args:
            epochs: Number of training epochs
            imgsz: Image size
            batch: Batch size
            device: Device to use ('cuda', 'cpu', or None for auto-detect)
        """
        print("\n" + "="*60)
        print("STAGE 2: DIRT CLASSIFICATION TRAINING (YOLO11)")
        print("="*60)
        
        # Clear GPU memory before training
        TrainingUtils.clear_gpu_memory()
        
        # Check GPU (use provided device or auto-detect)
        if device is None:
            device = 'cuda' if torch.cuda.is_available() else 'cpu'
        print(f"Using device: {device}")
        
        # Load pretrained classification model (YOLO11)
        model = YOLO('yolo11n-cls.pt')  # YOLO11 Nano classification model
        
        # Get absolute path to dataset
        dataset_path = Path(__file__).parent.parent / "dataset" / "classification"
        dataset_path = dataset_path.resolve()
        print(f"Dataset path: {dataset_path}")
        
        if not dataset_path.exists():
            raise FileNotFoundError(f"Dataset folder not found: {dataset_path}")
        
        # Get training output directory
        training_dir = Path(__file__).parent.parent  # training folder
        runs_dir = training_dir / "runs" / "classify"
        runs_dir.mkdir(parents=True, exist_ok=True)
        
        # Training parameters
        results = model.train(
            data=str(dataset_path),  # Dataset folder
            epochs=epochs,
            imgsz=imgsz,
            batch=batch,
            device=device,
            
            # Optimization
            optimizer='AdamW',
            lr0=0.001,
            lrf=0.01,
            momentum=0.937,
            weight_decay=0.0005,
            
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
            
            # Regularization
            dropout=0.0,
            
            # Logging
            project=str(runs_dir),
            name='dirt_classification_yolo11_v1',
            exist_ok=False,
            verbose=True,
            
            # Validation
            val=True,
            patience=20,
            save=True,
            save_period=10,
            
            # Performance
            workers=2,  # Reduced from 8 to prevent RAM overflow
            cache=False,
        )
        
        print("\n" + "="*60)
        print("Stage 2 Training Selesai!")
        print("="*60)
        print(f"Best model: {results.save_dir / 'weights' / 'best.pt'}")
        
        # Export to ONNX (optional, for reference) - DISABLED due to Python env conflict
        # print("\nExporting to ONNX...")
        # model_best = YOLO(results.save_dir / 'weights' / 'best.pt')
        # model_best.export(format='onnx', imgsz=imgsz, optimize=True, simplify=True, opset=12)
        # print("Stage 2 exported to ONNX")
        print("\nONNX export skipped (not required for testing)")
        
        # Copy .pt model ke folder deploy (Raspberry Pi uses PyTorch format)
        import shutil
        pt_src = results.save_dir / 'weights' / 'best.pt'
        deploy_dir = Path(__file__).parent.parent.parent / 'raspberry-pi' / 'models'
        deploy_dir.mkdir(parents=True, exist_ok=True)
        
        if pt_src.exists():
            deploy_path = deploy_dir / 'dirt_classification_best.pt'
            shutil.copy2(str(pt_src), str(deploy_path))
            print(f"Copied to: {deploy_path}")
        
        return results
    
    @staticmethod
    def train_model(dataset_path, epochs=50, imgsz=224, batch=16, callback=None):
        """
        Train YOLO classification model (legacy method for backward compatibility)
        
        Args:
            dataset_path: Path to dataset
            epochs: Number of training epochs
            imgsz: Image size
            batch: Batch size
            callback: Callback function for logging (optional)
        
        Returns:
            dict: Training results
        """
        try:
            from ultralytics import YOLO
            import os
            
            def log(msg):
                if callback:
                    callback(msg)
                print(msg)
            
            log("="*50)
            log("Starting training...")
            log(f"Epochs: {epochs}, Image Size: {imgsz}, Batch: {batch}")
            log(f"Dataset: {dataset_path}")
            log("="*50)
            log("")
            
            # Validate dataset
            data_yaml = Path(dataset_path) / "data.yaml"
            if not data_yaml.exists():
                raise FileNotFoundError(f"data.yaml not found at {data_yaml}")
            
            # Check if yolo11n-cls.pt exists
            model_file = Path('yolo11n-cls.pt')
            if not model_file.exists():
                log("WARNING: yolo11n-cls.pt not found in current directory")
                log("Ultralytics will download it automatically...")
                log("")
            
            # Load model
            log("Loading YOLO11 model...")
            model = YOLO('yolo11n-cls.pt')
            log("Model loaded successfully!")
            log("")
            
            # Train
            log("Training started...")
            log("This may take a while. Please wait...")
            log("")
            
            # Get absolute path for project (training folder)
            training_dir = Path(__file__).parent.parent.resolve()
            runs_dir = training_dir / 'runs' / 'classify'
            runs_dir.mkdir(parents=True, exist_ok=True)
            
            log(f"Training directory: {training_dir}")
            log(f"Runs directory: {runs_dir}")
            log("")
            
            results = model.train(
                data=str(dataset_path),
                epochs=epochs,
                imgsz=imgsz,
                batch=batch,
                project=str(runs_dir.resolve()),
                name='train',
                exist_ok=True,
                verbose=True,
                save=True,
                plots=True
            )
            
            log("")
            log("="*50)
            log("Training completed successfully!")
            log("="*50)
            log("")
            
            # Verify output files with correct path
            model_path = runs_dir / 'train' / 'weights' / 'best.pt'
            results_csv = runs_dir / 'train' / 'results.csv'
            
            if model_path.exists():
                log(f"✓ Model saved: {model_path}")
            else:
                log(f"✗ WARNING: Model not found at {model_path}")
            
            if results_csv.exists():
                log(f"✓ Results CSV: {results_csv}")
            else:
                log(f"✗ WARNING: Results CSV not found at {results_csv}")
            
            log("")
            log("You can now:")
            log("1. Test the model using Model Tester")
            log("2. View analytics in Analytics tab")
            log("3. Export model to ONNX format")
            
            return {
                'success': True,
                'model_path': str(model_path),
                'results_csv': str(results_csv) if results_csv.exists() else None
            }
            
        except ImportError as e:
            log("")
            log("="*50)
            log("ERROR: Required package not installed!")
            log("="*50)
            log("")
            log(f"Details: {str(e)}")
            log("")
            log("Please install ultralytics:")
            log("  pip install ultralytics")
            log("")
            log("Or install all requirements:")
            log("  pip install -r requirements.txt")
            
            return {
                'success': False,
                'error': f'Package not installed: {str(e)}'
            }
        
        except FileNotFoundError as e:
            log("")
            log("="*50)
            log("ERROR: File not found!")
            log("="*50)
            log("")
            log(f"Details: {str(e)}")
            log("")
            log("Please check:")
            log("1. Dataset structure is correct")
            log("2. data.yaml exists in dataset folder")
            log("3. Images exist in train/ and val/ folders")
            
            return {
                'success': False,
                'error': f'File not found: {str(e)}'
            }
            
        except Exception as e:
            log("")
            log("="*50)
            log(f"ERROR: {str(e)}")
            log("="*50)
            log("")
            log("Please check:")
            log("1. Dataset has enough images")
            log("2. Image files are valid")
            log("3. Enough disk space available")
            log("4. GPU drivers installed (if using GPU)")
            
            return {
                'success': False,
                'error': str(e)
            }
