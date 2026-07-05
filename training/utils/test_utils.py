"""
Test Utilities - Testing functions for two-stage detection models
Author: Muhammad Ridho Assidiqi
"""

import sys
from pathlib import Path

# Add raspberry-pi to path
raspberry_pi_path = Path(__file__).parent.parent.parent / 'raspberry-pi'
if str(raspberry_pi_path) not in sys.path:
    sys.path.insert(0, str(raspberry_pi_path))

import cv2
import time


class TestUtils:
    """Utility class for testing two-stage detection models"""
    
    @staticmethod
    def test_on_images(detector, test_images_dir='test_images'):
        """
        Test detector on sample images
        
        Args:
            detector: TwoStageDetector instance
            test_images_dir: Directory containing test images
        """
        test_dir = Path(test_images_dir)
        
        if not test_dir.exists():
            print(f"Test images directory not found: {test_dir}")
            print("Please create 'test_images' folder and add some test images")
            return
        
        # Get all images
        image_files = list(test_dir.glob('*.jpg')) + list(test_dir.glob('*.png'))
        
        if not image_files:
            print(f"No images found in {test_dir}")
            return
        
        print(f"\nTesting on {len(image_files)} images...")
        print("="*60)
        
        for img_path in image_files:
            print(f"\nTesting: {img_path.name}")
            
            # Load image
            image = cv2.imread(str(img_path))
            if image is None:
                print(f"  ✗ Failed to load image")
                continue
            
            # Detect
            start_time = time.time()
            result = detector.detect(image)
            inference_time = (time.time() - start_time) * 1000
            
            # Print results
            print(f"  Inference time: {inference_time:.1f} ms")
            print(f"  Panel detected: {result['panel_detected']}")
            
            if result['panel_detected']:
                print(f"  Panel confidence: {result['panel_confidence']:.2f}")
                print(f"  Panel bbox: {result['panel_bbox']}")
                print(f"  Dirt level: {result['dirt_level']}")
                print(f"  Dirt confidence: {result['dirt_confidence']:.2f}")
                print(f"  Weighted score: {result['weighted_score']:.2f}")
                print(f"  Clean: {result['clean']}")
                
                # Draw bbox on image
                if result['panel_bbox']:
                    x1, y1, x2, y2 = result['panel_bbox']
                    cv2.rectangle(image, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    
                    # Add text
                    text = f"{result['dirt_level']} ({result['dirt_confidence']:.2f})"
                    cv2.putText(image, text, (x1, y1-10), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
                # Show image
                cv2.imshow('Detection Result', image)
                cv2.waitKey(1000)  # Show for 1 second
            else:
                print(f"  Message: {result.get('message', 'Unknown')}")
        
        cv2.destroyAllWindows()
        print("\n" + "="*60)
        print("Testing completed!")
    
    @staticmethod
    def test_on_webcam(detector):
        """
        Test detector on webcam
        
        Args:
            detector: TwoStageDetector instance
        """
        print("\nTesting on webcam...")
        print("Press 'q' to quit")
        print("="*60)
        
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            print("✗ Failed to open webcam")
            return
        
        frame_count = 0
        total_time = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Detect
            start_time = time.time()
            result = detector.detect(frame)
            inference_time = (time.time() - start_time) * 1000
            
            frame_count += 1
            total_time += inference_time
            
            # Draw results
            if result['panel_detected']:
                # Draw bbox
                if result['panel_bbox']:
                    x1, y1, x2, y2 = result['panel_bbox']
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    
                    # Add text
                    text = f"{result['dirt_level']} ({result['dirt_confidence']:.2f})"
                    cv2.putText(frame, text, (x1, y1-10), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
                # Add info
                info_text = f"Score: {result['weighted_score']:.1f} | Clean: {result['clean']}"
                cv2.putText(frame, info_text, (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            else:
                cv2.putText(frame, "No panel detected", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            
            # Add FPS
            fps = 1000 / inference_time if inference_time > 0 else 0
            cv2.putText(frame, f"FPS: {fps:.1f}", (10, 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Show frame
            cv2.imshow('Two-Stage Detection', frame)
            
            # Quit on 'q'
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        # Print stats
        avg_time = total_time / frame_count if frame_count > 0 else 0
        avg_fps = 1000 / avg_time if avg_time > 0 else 0
        
        print("\n" + "="*60)
        print("Webcam testing completed!")
        print(f"Frames processed: {frame_count}")
        print(f"Average inference time: {avg_time:.1f} ms")
        print(f"Average FPS: {avg_fps:.1f}")
    
    @staticmethod
    def create_detector(panel_model_path=None, dirt_model_path=None):
        """
        Create TwoStageDetector instance with default or custom model paths
        
        Args:
            panel_model_path: Path to panel detection model (optional)
            dirt_model_path: Path to dirt classification model (optional)
        
        Returns:
            TwoStageDetector instance
        """
        # Import here to avoid import errors when module is imported
        from app.two_stage_detector import TwoStageDetector
        
        if panel_model_path is None:
            panel_model_path = 'runs/detect/panel_detection_yolo11_v16/weights/best.pt'
        
        if dirt_model_path is None:
            dirt_model_path = 'runs/classify/dirt_classification_yolo11_v13/weights/best.pt'
        
        print("\nInitializing detector...")
        print(f"Panel model: {panel_model_path}")
        print(f"Dirt model: {dirt_model_path}")
        
        detector = TwoStageDetector(
            panel_model_path=panel_model_path,
            dirt_model_path=dirt_model_path,
            panel_confidence=0.7,
            dirt_confidence=0.7
        )
        
        print("✓ Detector initialized")
        return detector


# For backward compatibility and direct script execution
def test_on_images(detector, test_images_dir='test_images'):
    """Wrapper for TestUtils.test_on_images"""
    return TestUtils.test_on_images(detector, test_images_dir)

def test_on_webcam(detector):
    """Wrapper for TestUtils.test_on_webcam"""
    return TestUtils.test_on_webcam(detector)

def main():
    """Main testing function for direct script execution"""
    print("\n" + "="*60)
    print("TWO-STAGE DETECTION TESTING")
    print("="*60)
    
    # Initialize detector
    detector = TestUtils.create_detector()
    
    # Test menu
    print("\nSelect test mode:")
    print("1. Test on images (test_images folder)")
    print("2. Test on webcam")
    print("3. Both")
    
    choice = input("\nEnter choice (1/2/3): ").strip()
    
    if choice == '1':
        TestUtils.test_on_images(detector)
    elif choice == '2':
        TestUtils.test_on_webcam(detector)
    elif choice == '3':
        TestUtils.test_on_images(detector)
        TestUtils.test_on_webcam(detector)
    else:
        print("Invalid choice")

if __name__ == '__main__':
    main()
