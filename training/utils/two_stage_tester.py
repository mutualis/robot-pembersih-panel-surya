"""
Two-Stage Testing Utilities

Utilitas untuk testing two-stage detection:
Stage 1: Deteksi lokasi panel surya (bounding box)
Stage 2: Klasifikasi tingkat kotoran pada panel yang terdeteksi

Mendukung testing pada gambar tunggal dan batch.

Author: Muhammad Ridho Assidiqi
Institution: Universitas Gadjah Mada
"""

import cv2
import numpy as np
from pathlib import Path
from ultralytics import YOLO


class TwoStageTester:
    """Two-stage detection tester"""
    
    def __init__(self, detection_model_path=None, classification_model_path=None):
        """
        Initialize two-stage tester
        
        Args:
            detection_model_path: Path to panel detection model (.pt or .onnx)
            classification_model_path: Path to dirt classification model (.pt or .onnx)
        """
        self.detection_model = None
        self.classification_model = None
        
        if detection_model_path:
            self.load_detection_model(detection_model_path)
        
        if classification_model_path:
            self.load_classification_model(classification_model_path)
    
    def load_detection_model(self, model_path):
        """Load panel detection model"""
        try:
            self.detection_model = YOLO(model_path)
            return True, None
        except Exception as e:
            return False, str(e)
    
    def load_classification_model(self, model_path):
        """Load dirt classification model"""
        try:
            self.classification_model = YOLO(model_path)
            return True, None
        except Exception as e:
            return False, str(e)
    
    def predict(self, image_path_or_array, conf_threshold=0.7):
        """
        Run two-stage prediction
        
        Args:
            image_path_or_array: Path to image or numpy array
            conf_threshold: Confidence threshold for detection
        
        Returns:
            dict: Prediction results
        """
        # Load image
        if isinstance(image_path_or_array, str):
            image = cv2.imread(image_path_or_array)
            if image is None:
                return {
                    'success': False,
                    'error': 'Failed to load image'
                }
        else:
            image = image_path_or_array
        
        result = {
            'success': True,
            'stage1': None,
            'stage2': None,
            'annotated_image': image.copy()
        }
        
        # Stage 1: Panel Detection
        if self.detection_model is None:
            result['success'] = False
            result['error'] = 'Detection model not loaded'
            return result
        
        try:
            detection_results = self.detection_model(image, conf=conf_threshold, verbose=False)
            detection_result = detection_results[0]
            
            # Parse detection results
            boxes = detection_result.boxes
            
            if len(boxes) == 0:
                result['stage1'] = {
                    'detected': False,
                    'message': 'No panel detected'
                }
                # Draw "No panel detected" on image
                cv2.putText(result['annotated_image'], 'No panel detected', 
                           (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                return result
            
            # Get first detection (highest confidence)
            box = boxes[0]
            bbox = box.xyxy[0].cpu().numpy()
            conf = box.conf[0].item()
            
            x1, y1, x2, y2 = map(int, bbox)
            
            result['stage1'] = {
                'detected': True,
                'bbox': [x1, y1, x2, y2],
                'confidence': conf
            }
            
            # Draw bounding box
            cv2.rectangle(result['annotated_image'], (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(result['annotated_image'], f'Panel: {conf*100:.1f}%', 
                       (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # Stage 2: Dirt Classification
            if self.classification_model is None:
                result['stage2'] = {
                    'error': 'Classification model not loaded'
                }
                return result
            
            # Crop panel region
            panel_crop = image[y1:y2, x1:x2]
            
            if panel_crop.size == 0:
                result['stage2'] = {
                    'error': 'Invalid crop region'
                }
                return result
            
            # Run classification
            classification_results = self.classification_model(panel_crop, verbose=False)
            classification_result = classification_results[0]
            
            # Parse classification results
            probs = classification_result.probs
            top_class_idx = probs.top1
            top_class_name = classification_result.names[top_class_idx]
            top_confidence = probs.top1conf.item()
            
            # Get top 3 predictions
            top3 = []
            top3_indices = probs.top5[:3] if len(probs.top5) >= 3 else probs.top5
            for idx in top3_indices:
                class_name = classification_result.names[idx]
                confidence = probs.data[idx].item()
                top3.append({
                    'class': class_name,
                    'confidence': confidence
                })
            
            # Calculate dirt percentage
            dirt_percentage = self.calculate_dirt_percentage(top_class_name, top_confidence)
            
            # Calculate weighted score (hybrid formula)
            weighted_score = self.calculate_weighted_score(top_class_name, top_confidence)
            
            # Determine if panel is clean
            is_clean = weighted_score < 70
            
            # Determine cleaning strategy
            cleaning_strategy = self.get_cleaning_strategy(weighted_score)
            
            result['stage2'] = {
                'class': top_class_name,
                'confidence': top_confidence,
                'dirt_percentage': dirt_percentage,
                'weighted_score': weighted_score,
                'is_clean': is_clean,
                'cleaning_strategy': cleaning_strategy,
                'top3': top3
            }
            
            # Draw classification result
            # Determine color based on dirt level
            if dirt_percentage < 10:
                color = (0, 255, 0)  # Green - Clean
            elif dirt_percentage < 30:
                color = (0, 255, 255)  # Yellow - Light
            elif dirt_percentage < 60:
                color = (0, 165, 255)  # Orange - Medium
            else:
                color = (0, 0, 255)  # Red - Heavy
            
            # Draw classification text
            text_y = y2 + 25
            cv2.putText(result['annotated_image'], f'Dirt: {top_class_name}', 
                       (x1, text_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            cv2.putText(result['annotated_image'], f'Level: {dirt_percentage:.1f}%', 
                       (x1, text_y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            cv2.putText(result['annotated_image'], f'Conf: {top_confidence*100:.1f}%', 
                       (x1, text_y + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # Draw weighted score and strategy
            cv2.putText(result['annotated_image'], f'Score: {result["stage2"]["weighted_score"]:.1f}', 
                       (x1, text_y + 75), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            cv2.putText(result['annotated_image'], f'Strategy: {result["stage2"]["cleaning_strategy"]}', 
                       (x1, text_y + 100), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
        except Exception as e:
            result['success'] = False
            result['error'] = str(e)
        
        return result
    
    def calculate_dirt_percentage(self, class_name, confidence):
        """
        Calculate dirt percentage based on class name
        
        Args:
            class_name: Dirt class name
            confidence: Classification confidence
        
        Returns:
            float: Dirt percentage (0-100)
        """
        # Base percentages for each class
        class_percentages = {
            'bersih': 5,
            'kotor_ringan': 20,
            'kotor_sedang': 45,
            'kotor_berat': 75
        }
        
        base_percentage = class_percentages.get(class_name, 50)
        
        # Adjust based on confidence
        # Higher confidence = closer to base percentage
        # Lower confidence = more uncertainty
        adjusted_percentage = base_percentage * confidence
        
        return adjusted_percentage
    
    def calculate_weighted_score(self, class_name, confidence):
        """
        Calculate weighted score using hybrid formula
        Formula: S = 100 × w × (0.7 + 0.3 × conf)
        
        Args:
            class_name: Dirt class name
            confidence: Classification confidence (0-1)
        
        Returns:
            float: Weighted score (0-300)
        """
        # Category weights
        weights = {
            'bersih': 0,
            'kotor_ringan': 1.0,
            'kotor_sedang': 2.0,
            'kotor_berat': 3.0
        }
        
        weight = weights.get(class_name, 0)
        
        # Hybrid formula: 70% deterministic + 30% confidence-based
        weighted_score = 100 * weight * (0.7 + 0.3 * confidence)
        
        return round(weighted_score, 2)
    
    def get_cleaning_strategy(self, weighted_score):
        """
        Determine cleaning strategy based on weighted score
        
        Args:
            weighted_score: Weighted score (0-300)
        
        Returns:
            str: Cleaning strategy
        """
        if weighted_score < 70:
            return "None (Clean)"
        elif weighted_score < 170:
            return "Light (Wiper)"
        elif weighted_score < 270:
            return "Medium (Wiper+Brush)"
        else:
            return "Heavy (2x Pass)"
    
    def predict_batch(self, image_paths, conf_threshold=0.7):
        """
        Run two-stage prediction on multiple images
        
        Args:
            image_paths: List of image paths
            conf_threshold: Confidence threshold
        
        Returns:
            list: List of prediction results
        """
        results = []
        
        for image_path in image_paths:
            result = self.predict(image_path, conf_threshold)
            result['image_path'] = image_path
            results.append(result)
        
        return results
    
    def get_summary_statistics(self, results):
        """
        Get summary statistics from batch results
        
        Args:
            results: List of prediction results
        
        Returns:
            dict: Summary statistics
        """
        total = len(results)
        detected = sum(1 for r in results if r.get('stage1', {}).get('detected', False))
        
        dirt_classes = {}
        avg_dirt_percentage = 0
        classified_count = 0
        
        for result in results:
            if result.get('stage2'):
                class_name = result['stage2'].get('class')
                if class_name:
                    dirt_classes[class_name] = dirt_classes.get(class_name, 0) + 1
                    avg_dirt_percentage += result['stage2'].get('dirt_percentage', 0)
                    classified_count += 1
        
        if classified_count > 0:
            avg_dirt_percentage /= classified_count
        
        return {
            'total_images': total,
            'panels_detected': detected,
            'detection_rate': detected / total * 100 if total > 0 else 0,
            'dirt_distribution': dirt_classes,
            'average_dirt_percentage': avg_dirt_percentage
        }


# Example usage
if __name__ == "__main__":
    # Initialize tester
    tester = TwoStageTester(
        detection_model_path='runs/detect/panel_detection_v1/weights/best.pt',
        classification_model_path='runs/classify/dirt_classification_v1/weights/best.pt'
    )
    
    # Test single image
    result = tester.predict('test_image.jpg')
    
    if result['success']:
        print("Stage 1 (Detection):")
        print(f"  Panel detected: {result['stage1']['detected']}")
        if result['stage1']['detected']:
            print(f"  BBox: {result['stage1']['bbox']}")
            print(f"  Confidence: {result['stage1']['confidence']*100:.2f}%")
        
        if result.get('stage2'):
            print("\nStage 2 (Classification):")
            print(f"  Class: {result['stage2']['class']}")
            print(f"  Dirt level: {result['stage2']['dirt_percentage']:.1f}%")
            print(f"  Confidence: {result['stage2']['confidence']*100:.2f}%")
            print(f"  Weighted Score: {result['stage2']['weighted_score']:.2f}")
            print(f"  Clean: {result['stage2']['is_clean']}")
            print(f"  Cleaning Strategy: {result['stage2']['cleaning_strategy']}")
            print(f"  Top 3:")
            for pred in result['stage2']['top3']:
                print(f"    {pred['class']}: {pred['confidence']*100:.2f}%")
        
        # Save annotated image
        cv2.imwrite('result_annotated.jpg', result['annotated_image'])
        print("\nAnnotated image saved: result_annotated.jpg")
    else:
        print(f"Error: {result['error']}")
