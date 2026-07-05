"""
Dataset Utilities - Logic for Dataset Management

Utilitas untuk mengelola dataset training:
- Tambah, pindah, hapus gambar
- Statistik dataset (jumlah per kategori)
- Auto-crop panel dari gambar menggunakan model deteksi
- Mendukung dataset classification dan detection

Kategori klasifikasi:
- bersih: Panel bersih
- kotor_ringan: Kotoran ringan (debu tipis)
- kotor_sedang: Kotoran sedang (debu tebal, noda)
- kotor_berat: Kotoran berat (lumut, kerak)

Author: Muhammad Ridho Assidiqi
Institution: Universitas Gadjah Mada
"""

from pathlib import Path
import shutil
import cv2
import numpy as np
from ultralytics import YOLO


class DatasetUtils:
    """Utility class for dataset operations"""
    
    def __init__(self, dataset_path):
        self.dataset_path = Path(dataset_path)
        self.categories = ["bersih", "kotor_ringan", "kotor_sedang", "kotor_berat"]
    
    def get_images(self, split, category=None):
        """Get list of images for specific split and category (category optional for detection)"""
        if category is None:
            # Detection dataset - no categories, images directly in split folder
            path = self.dataset_path / split
        else:
            # Classification dataset - images in split/category folder
            path = self.dataset_path / split / category
        
        path.mkdir(parents=True, exist_ok=True)
        
        images = []
        for ext in ['*.jpg', '*.jpeg', '*.png']:
            images.extend(list(path.glob(ext)))
        
        return sorted(images)
    
    def add_images(self, files, split, category=None):
        """Add images to dataset"""
        print(f"\n[DEBUG] add_images called:")
        print(f"  - Files count: {len(files)}")
        print(f"  - Split: {split}")
        print(f"  - Category: {category}")
        
        if category is None:
            # Detection dataset
            dest_path = self.dataset_path / split
        else:
            # Classification dataset
            dest_path = self.dataset_path / split / category
        
        print(f"  - Destination: {dest_path}")
        dest_path.mkdir(parents=True, exist_ok=True)
        
        added_count = 0
        for file in files:
            try:
                dest_file = dest_path / Path(file).name
                print(f"  - Copying: {Path(file).name} -> {dest_file}")
                
                # Handle duplicate names
                if dest_file.exists():
                    print(f"    File exists, renaming...")
                    base = dest_file.stem
                    ext = dest_file.suffix
                    i = 1
                    while dest_file.exists():
                        dest_file = dest_path / f"{base}_{i}{ext}"
                        i += 1
                    print(f"    New name: {dest_file.name}")
                
                shutil.copy2(file, dest_file)
                added_count += 1
                print(f"    ✓ Success!")
            except Exception as e:
                print(f"    ✗ Error copying {file}: {e}")
        
        print(f"  - Total added: {added_count}")
        return added_count
    
    def move_images(self, images, from_split, from_category, to_split, to_category):
        """Move images between categories/splits"""
        dest_path = self.dataset_path / to_split / to_category
        dest_path.mkdir(parents=True, exist_ok=True)
        
        moved_count = 0
        for img_path in images:
            try:
                dest = dest_path / img_path.name
                shutil.move(str(img_path), str(dest))
                moved_count += 1
            except Exception as e:
                print(f"Error moving {img_path}: {e}")
        
        return moved_count
    
    def delete_images(self, images):
        """Delete images"""
        deleted_count = 0
        for img_path in images:
            try:
                img_path.unlink()
                deleted_count += 1
            except Exception as e:
                print(f"Error deleting {img_path}: {e}")
        
        return deleted_count
    
    def get_statistics(self):
        """Get dataset statistics"""
        stats = {}
        for split in ["train", "val"]:
            stats[split] = {}
            
            # Check if this is classification (has category folders) or detection (no categories)
            split_path = self.dataset_path / split
            if not split_path.exists():
                # No data yet
                for cat in self.categories:
                    stats[split][cat] = 0
                continue
            
            # Check if category folders exist
            has_categories = any((split_path / cat).exists() for cat in self.categories)
            
            if has_categories:
                # Classification dataset
                for cat in self.categories:
                    path = split_path / cat
                    if path.exists():
                        count = len(self.get_images(split, cat))
                        stats[split][cat] = count
                    else:
                        stats[split][cat] = 0
            else:
                # Detection dataset - count all images and labeled/unlabeled
                images = self.get_images(split, None)
                stats[split]['all'] = len(images)

                # Count labeled images (check for corresponding .txt files in labels folder)
                labels_dir = self.dataset_path.parent / "labels" / split
                labeled_count = 0
                for img in images:
                    label_file = labels_dir / f"{img.stem}.txt"
                    if label_file.exists():
                        labeled_count += 1

                stats[split]['labeled'] = labeled_count
                stats[split]['unlabeled'] = len(images) - labeled_count

        return stats
    
    def format_statistics(self):
        """Format statistics as string"""
        stats = self.get_statistics()
        lines = []
        
        # Check if detection or classification
        is_detection = 'all' in stats.get('train', {})
        
        if is_detection:
            # Detection dataset statistics
            total_train = stats.get('train', {}).get('all', 0)
            labeled_train = stats.get('train', {}).get('labeled', 0)
            unlabeled_train = stats.get('train', {}).get('unlabeled', 0)

            total_val = stats.get('val', {}).get('all', 0)
            labeled_val = stats.get('val', {}).get('labeled', 0)
            unlabeled_val = stats.get('val', {}).get('unlabeled', 0)

            lines.append("TRAIN:")
            lines.append(f"  Images: {total_train}")
            lines.append(f"  Labeled: {labeled_train}")
            lines.append(f"  Unlabeled: {unlabeled_train}")
            lines.append("")
            lines.append("VAL:")
            lines.append(f"  Images: {total_val}")
            lines.append(f"  Labeled: {labeled_val}")
            lines.append(f"  Unlabeled: {unlabeled_val}")
            lines.append("")
            lines.append("TOTAL:")
            lines.append(f"  Training: {total_train} images")
            lines.append(f"  Validation: {total_val} images")
            lines.append(f"  Total: {total_train + total_val} images")
        else:
            # Classification dataset statistics
            total_train = 0
            total_val = 0
            
            for split in ["train", "val"]:
                lines.append(f"{split.upper()}:")
                for cat in self.categories:
                    count = stats[split][cat]
                    lines.append(f"  {cat}: {count}")
                    if split == "train":
                        total_train += count
                    else:
                        total_val += count
                lines.append("")
            
            lines.append(f"TOTAL:")
            lines.append(f"  Training: {total_train} images")
            lines.append(f"  Validation: {total_val} images")
            lines.append(f"  Total: {total_train + total_val} images")
        
        return '\n'.join(lines)
    
    def crop_panels_for_classification(self, detection_model_path, output_base_path=None, callback=None):
        """
        Auto-crop panels from classification dataset using detection model
        
        Args:
            detection_model_path: Path to trained detection model (.pt file)
            output_base_path: Output path for cropped images (default: dataset/classification_cropped)
            callback: Callback function for progress updates
        
        Returns:
            dict: Statistics of cropping operation
        """
        def log(msg):
            if callback:
                callback(msg)
            print(msg)
        
        try:
            # Load detection model
            log(f"Loading detection model: {detection_model_path}")
            model = YOLO(detection_model_path)
            log("Model loaded successfully!")
            
            # Set output path
            if output_base_path is None:
                output_base_path = self.dataset_path.parent / "classification_cropped"
            else:
                output_base_path = Path(output_base_path)
            
            log(f"Output path: {output_base_path}")
            
            stats = {
                'total': 0,
                'cropped': 0,
                'no_detection': 0,
                'errors': 0
            }
            
            # Process each split and category
            for split in ["train", "val"]:
                for category in self.categories:
                    log(f"\nProcessing {split}/{category}...")
                    
                    # Get images
                    images = self.get_images(split, category)
                    if not images:
                        log(f"  No images found")
                        continue
                    
                    log(f"  Found {len(images)} images")
                    
                    # Create output directory
                    output_dir = output_base_path / split / category
                    output_dir.mkdir(parents=True, exist_ok=True)
                    
                    # Process each image
                    for idx, img_path in enumerate(images, 1):
                        stats['total'] += 1
                        
                        try:
                            # Read image
                            img = cv2.imread(str(img_path))
                            if img is None:
                                log(f"  [{idx}/{len(images)}] Error reading: {img_path.name}")
                                stats['errors'] += 1
                                continue
                            
                            # Detect panel
                            results = model(img, verbose=False)
                            
                            if len(results[0].boxes) == 0:
                                log(f"  [{idx}/{len(images)}] No panel detected: {img_path.name}")
                                stats['no_detection'] += 1
                                continue
                            
                            # Get first detection (highest confidence)
                            box = results[0].boxes[0]
                            x1, y1, x2, y2 = map(int, box.xyxy[0].cpu().numpy())
                            
                            # Crop panel
                            panel_crop = img[y1:y2, x1:x2]
                            
                            # Save cropped image
                            output_path = output_dir / img_path.name
                            cv2.imwrite(str(output_path), panel_crop)
                            
                            stats['cropped'] += 1
                            
                            if idx % 10 == 0 or idx == len(images):
                                log(f"  [{idx}/{len(images)}] Processed")
                        
                        except Exception as e:
                            log(f"  [{idx}/{len(images)}] Error: {img_path.name} - {str(e)}")
                            stats['errors'] += 1
            
            # Summary
            log("\n" + "="*60)
            log("CROPPING COMPLETED!")
            log("="*60)
            log(f"Total images: {stats['total']}")
            log(f"Successfully cropped: {stats['cropped']}")
            log(f"No detection: {stats['no_detection']}")
            log(f"Errors: {stats['errors']}")
            log(f"\nCropped dataset saved to: {output_base_path}")
            
            return stats
            
        except Exception as e:
            log(f"\nERROR: {str(e)}")
            import traceback
            log(traceback.format_exc())
            return None
