"""
Model Utilities - Logic for Model Testing

Utilitas untuk memuat dan menjalankan prediksi model YOLO.
Mendukung model classification (.pt, .onnx) dan detection (.pt, .onnx).

Author: Muhammad Ridho Assidiqi
Institution: Universitas Gadjah Mada
"""

import cv2
import numpy as np
from pathlib import Path


class ModelUtils:
    """Utility class for model operations"""
    
    @staticmethod
    def load_model(model_path):
        """Load YOLO model"""
        try:
            # Check if file exists
            if not Path(model_path).exists():
                return None, f"Model file not found: {model_path}"
            
            # Check file extension
            ext = Path(model_path).suffix.lower()
            if ext not in ['.pt', '.onnx']:
                return None, f"Invalid model format: {ext}. Expected .pt or .onnx"
            
            from ultralytics import YOLO
            model = YOLO(model_path)
            return model, None
            
        except ImportError:
            return None, "Ultralytics not installed. Please run: pip install ultralytics"
        except Exception as e:
            return None, f"Failed to load model: {str(e)}"
    
    @staticmethod
    def predict(model, image_path):
        """
        Run prediction on image
        
        Args:
            model: YOLO model
            image_path: Path to image
        
        Returns:
            dict: Prediction results
        """
        try:
            # Load image
            image = cv2.imread(str(image_path))
            if image is None:
                return {'success': False, 'error': 'Failed to load image'}
            
            print(f"Image loaded: {image.shape}")
            
            # Run prediction
            results = model(image, verbose=False)
            
            if not results or len(results) == 0:
                return {'success': False, 'error': 'No results from model'}
            
            result = results[0]
            
            if result is None:
                return {'success': False, 'error': 'Model returned None result'}
            
            print(f"Result type: {type(result)}")
            print(f"Has probs: {hasattr(result, 'probs')}")
            print(f"Has boxes: {hasattr(result, 'boxes')}")
            
            # Get annotated image
            try:
                annotated_image = result.plot()
            except Exception as e:
                return {'success': False, 'error': f'Failed to plot results: {str(e)}'}
            
            # Parse results
            predictions = {}
            
            # Check if it's classification model
            if hasattr(result, 'probs') and result.probs is not None:
                print("Classification model detected")
                # Classification
                probs = result.probs
                top_class = probs.top1
                confidence = probs.top1conf.item()
                class_name = result.names[top_class]
                
                predictions['type'] = 'classification'
                predictions['class'] = class_name
                predictions['confidence'] = confidence
                
                # Top 3 predictions
                top3 = []
                top3_indices = probs.top5[:3] if len(probs.top5) >= 3 else probs.top5
                for idx in top3_indices:
                    name = result.names[idx]
                    conf = probs.data[idx].item()
                    top3.append({'class': name, 'confidence': conf})
                
                predictions['top3'] = top3
                
            # Check if it's detection model
            elif hasattr(result, 'boxes') and result.boxes is not None:
                print("Detection model detected")
                # Detection
                boxes = result.boxes
                print(f"Number of boxes: {len(boxes)}")
                
                detections = []
                
                for box in boxes:
                    cls = int(box.cls[0])
                    conf = float(box.conf[0])
                    class_name = result.names[cls]
                    bbox = box.xyxy[0].tolist()
                    
                    print(f"Detection: {class_name} ({conf:.2f})")
                    
                    detections.append({
                        'class': class_name,
                        'confidence': conf,
                        'bbox': bbox
                    })
                
                predictions['type'] = 'detection'
                predictions['detections'] = detections
                predictions['count'] = len(detections)
            else:
                return {'success': False, 'error': 'Unknown model type (not classification or detection)'}
            
            return {
                'success': True,
                'predictions': predictions,
                'annotated_image': annotated_image
            }
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e)
            }
