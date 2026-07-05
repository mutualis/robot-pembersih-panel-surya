"""
Crop Dataset Tool - Auto-crop panels for classification training
"""

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from ultralytics import YOLO
import cv2
import threading
import shutil


class CropDatasetDialog:
    """Dialog for auto-cropping classification dataset using detection model"""
    
    def __init__(self, parent, dataset_utils):
        self.parent = parent
        self.dataset_utils = dataset_utils
        self.is_processing = False
        
        # Create dialog
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Auto-Crop Dataset dengan Model Detection")
        self.dialog.geometry("750x700")
        self.dialog.configure(bg='#f5f5f5')
        self.dialog.transient(parent)
        self.dialog.grab_set()
        self.dialog.resizable(True, True)  # Allow resize
        
        self.setup_ui()
        
        # Center dialog
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
    
    def setup_ui(self):
        """Setup UI"""
        # Header
        header = tk.Frame(self.dialog, bg='#003d7a', height=60)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(header, text="Auto-Crop Dataset untuk Classification",
                font=('Segoe UI', 14, 'bold'), bg='#003d7a', fg='white').pack(pady=15)
        
        # Content with padding
        content = tk.Frame(self.dialog, bg='#f5f5f5')
        content.pack(fill='both', expand=True, padx=20, pady=15)
        
        # Info
        info_frame = tk.Frame(content, bg='white', bd=1, relief='solid')
        info_frame.pack(fill='x', pady=(0, 10))
        
        info_text = (
            "Tool ini akan:\n"
            "1. Mendeteksi panel surya di setiap gambar\n"
            "2. Crop area panel saja\n"
            "3. Replace/backup gambar sesuai mode\n\n"
            "⚠️ Pilih mode crop terlebih dahulu!"
        )
        tk.Label(info_frame, text=info_text, bg='white', fg='#333',
                font=('Segoe UI', 9), justify='left', anchor='w').pack(padx=10, pady=10)
        
        # Model selection
        tk.Label(content, text="Model Detection (.pt):",
                font=('Segoe UI', 10, 'bold'), bg='#f5f5f5').pack(anchor='w', pady=(5, 3))
        
        model_input_frame = tk.Frame(content, bg='#f5f5f5')
        model_input_frame.pack(fill='x', pady=(0, 10))
        
        self.model_path_var = tk.StringVar()
        model_entry = tk.Entry(model_input_frame, textvariable=self.model_path_var,
                              font=('Segoe UI', 9), bd=1, relief='solid')
        model_entry.pack(side='left', fill='x', expand=True, padx=(0, 5))
        
        tk.Button(model_input_frame, text="Browse", command=self.browse_model,
                 bg='#003d7a', fg='white', font=('Segoe UI', 9),
                 bd=0, padx=10, pady=3, cursor='hand2').pack(side='right')
        
        # Crop mode selection
        tk.Label(content, text="Mode Crop:",
                font=('Segoe UI', 10, 'bold'), bg='#f5f5f5').pack(anchor='w', pady=(5, 3))
        
        mode_container = tk.Frame(content, bg='#f5f5f5')
        mode_container.pack(fill='x', pady=(0, 10))
        
        self.crop_mode_var = tk.StringVar(value="backup_replace")
        
        tk.Radiobutton(mode_container, text="Replace Original",
                      variable=self.crop_mode_var, value="replace",
                      bg='#f5f5f5', fg='#333', font=('Segoe UI', 9),
                      command=self.on_mode_change).pack(anchor='w', pady=1)
        
        tk.Radiobutton(mode_container, text="Backup & Replace (RECOMMENDED)",
                      variable=self.crop_mode_var, value="backup_replace",
                      bg='#f5f5f5', fg='#003d7a', font=('Segoe UI', 9, 'bold'),
                      command=self.on_mode_change).pack(anchor='w', pady=1)
        
        tk.Radiobutton(mode_container, text="Create New Folder",
                      variable=self.crop_mode_var, value="new_folder",
                      bg='#f5f5f5', fg='#333', font=('Segoe UI', 9),
                      command=self.on_mode_change).pack(anchor='w', pady=1)
        
        # Warning label
        self.warning_label = tk.Label(mode_container,
                                     text="✓ Backup otomatis sebelum replace",
                                     bg='#d1ecf1', fg='#0c5460',
                                     font=('Segoe UI', 8), padx=8, pady=4,
                                     anchor='w', justify='left')
        self.warning_label.pack(fill='x', pady=(3, 0))
        
        # Log
        tk.Label(content, text="Progress Log:",
                font=('Segoe UI', 10, 'bold'), bg='#f5f5f5').pack(anchor='w', pady=(10, 3))
        
        log_frame = tk.Frame(content, bg='#f5f5f5')
        log_frame.pack(fill='both', expand=True, pady=(0, 10))
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=12,
                                                  font=('Consolas', 8),
                                                  bg='white', fg='#333',
                                                  bd=1, relief='solid', wrap='word')
        self.log_text.pack(fill='both', expand=True)
        
        # Auto-detect best model AFTER log_text is created
        self.auto_detect_best_model()
        
        # Buttons
        btn_frame = tk.Frame(content, bg='#f5f5f5')
        btn_frame.pack(fill='x', pady=(5, 0))
        
        self.btn_start = tk.Button(btn_frame, text="Mulai Crop Dataset",
                                   command=self.start_cropping,
                                   bg='#28a745', fg='white',
                                   font=('Segoe UI', 10, 'bold'),
                                   bd=0, padx=15, pady=8, cursor='hand2')
        self.btn_start.pack(side='left', padx=(0, 5))
        
        tk.Button(btn_frame, text="Tutup", command=self.dialog.destroy,
                 bg='#6c757d', fg='white', font=('Segoe UI', 10),
                 bd=0, padx=15, pady=8, cursor='hand2').pack(side='right')
    
    def on_mode_change(self, *args):
        """Update warning label based on selected mode"""
        mode = self.crop_mode_var.get()
        
        if mode == "replace":
            self.warning_label.config(
                text="⚠️ Gambar original akan ditimpa!",
                bg='#fff3cd', fg='#856404'
            )
        elif mode == "backup_replace":
            self.warning_label.config(
                text="✓ Backup otomatis sebelum replace",
                bg='#d1ecf1', fg='#0c5460'
            )
        else:  # new_folder
            self.warning_label.config(
                text="✓ Gambar original tetap aman",
                bg='#d4edda', fg='#155724'
            )
    
    def auto_detect_best_model(self):
        """Auto-detect best trained detection model"""
        try:
            runs_dir = Path(__file__).parent.parent / "runs" / "detect"
            if not runs_dir.exists():
                return
            
            # Find all best.pt files
            best_models = list(runs_dir.glob("*/weights/best.pt"))
            if not best_models:
                return
            
            # Get the most recent one
            best_model = max(best_models, key=lambda p: p.stat().st_mtime)
            self.model_path_var.set(str(best_model))
            self.log(f"Auto-detected model: {best_model.parent.parent.name}")
        except Exception as e:
            self.log(f"Could not auto-detect model: {e}")
    
    def browse_model(self):
        """Browse for model file"""
        filename = filedialog.askopenfilename(
            title="Pilih Model Detection",
            filetypes=[("PyTorch Model", "*.pt"), ("All Files", "*.*")]
        )
        if filename:
            self.model_path_var.set(filename)
    
    def log(self, message):
        """Add message to log"""
        # Check if log_text exists before trying to log
        if hasattr(self, 'log_text'):
            self.log_text.insert('end', message + '\n')
            self.log_text.see('end')
            self.log_text.update()
        else:
            # Fallback to print if log_text not ready yet
            print(message)
    
    def start_cropping(self):
        """Start cropping process"""
        if self.is_processing:
            return
        
        model_path = self.model_path_var.get()
        crop_mode = self.crop_mode_var.get()
        
        if not model_path:
            messagebox.showerror("Error", "Pilih model detection terlebih dahulu!")
            return
        
        if not Path(model_path).exists():
            messagebox.showerror("Error", f"Model tidak ditemukan: {model_path}")
            return
        
        # Confirm based on mode
        if crop_mode == "replace":
            confirm_msg = (
                "⚠️ PERINGATAN: Gambar original akan DITIMPA!\n\n"
                f"Model: {Path(model_path).name}\n"
                f"Mode: Replace Original\n\n"
                "Pastikan sudah backup dataset!\n\n"
                "Lanjutkan?"
            )
        elif crop_mode == "backup_replace":
            confirm_msg = (
                "Backup & Replace Dataset?\n\n"
                f"Model: {Path(model_path).name}\n"
                f"Mode: Backup & Replace\n\n"
                "Dataset akan di-backup ke 'classification_backup'\n"
                "lalu gambar original akan ditimpa dengan hasil crop.\n\n"
                "Lanjutkan?"
            )
        else:  # new_folder
            confirm_msg = (
                "Crop ke Folder Baru?\n\n"
                f"Model: {Path(model_path).name}\n"
                f"Mode: Create New Folder\n\n"
                "Hasil crop akan disimpan di 'classification_cropped'.\n"
                "Gambar original tetap aman.\n\n"
                "Lanjutkan?"
            )
        
        result = messagebox.askyesno("Konfirmasi", confirm_msg)
        
        if not result:
            return
        
        # Disable button
        self.is_processing = True
        self.btn_start.config(state='disabled', text="Processing...")
        
        # Clear log
        self.log_text.delete('1.0', 'end')
        
        # Run in thread
        thread = threading.Thread(target=self.run_cropping, args=(model_path, crop_mode))
        thread.daemon = True
        thread.start()
    
    def run_cropping(self, model_path, crop_mode):
        """Run cropping in background thread"""
        try:
            stats = self.crop_panels(model_path, crop_mode)
            
            if stats:
                success_msg = (
                    f"Cropping selesai!\n\n"
                    f"Total: {stats['total']}\n"
                    f"Berhasil: {stats['cropped']}\n"
                    f"Tidak terdeteksi: {stats['no_detection']}\n"
                    f"Error: {stats['errors']}\n"
                )
                
                if crop_mode == "new_folder":
                    success_msg += f"\nDataset tersimpan di:\n{stats['output_path']}"
                elif crop_mode == "backup_replace":
                    success_msg += f"\nBackup tersimpan di:\n{stats['backup_path']}"
                else:
                    success_msg += "\nGambar original telah ditimpa."
                
                self.dialog.after(0, lambda: messagebox.showinfo("Selesai!", success_msg))
            
        except Exception as e:
            self.log(f"\nERROR: {str(e)}")
            import traceback
            self.log(traceback.format_exc())
            self.dialog.after(0, lambda: messagebox.showerror("Error", str(e)))
        
        finally:
            # Re-enable button
            self.is_processing = False
            self.dialog.after(0, lambda: self.btn_start.config(state='normal', text="Mulai Crop Dataset"))
    
    def crop_panels(self, model_path, crop_mode):
        """Crop panels from classification dataset"""
        self.log(f"Loading detection model: {model_path}")
        model = YOLO(model_path)
        self.log("Model loaded successfully!\n")
        
        stats = {
            'total': 0,
            'cropped': 0,
            'no_detection': 0,
            'errors': 0
        }
        
        dataset_path = self.dataset_utils.dataset_path
        
        # Handle backup if needed
        if crop_mode == "backup_replace":
            backup_path = dataset_path.parent / "classification_backup"
            self.log(f"Creating backup: {backup_path}")
            if backup_path.exists():
                shutil.rmtree(backup_path)
            shutil.copytree(dataset_path, backup_path)
            self.log("Backup created!\n")
            stats['backup_path'] = str(backup_path)
            output_path = dataset_path  # Replace original
        elif crop_mode == "new_folder":
            output_path = dataset_path.parent / "classification_cropped"
            self.log(f"Output path: {output_path}\n")
            stats['output_path'] = str(output_path)
        else:  # replace
            output_path = dataset_path  # Replace original directly
        
        # Process each split and category
        for split in ["train", "val"]:
            for category in self.dataset_utils.categories:
                self.log(f"Processing {split}/{category}...")
                
                # Get images
                images = self.dataset_utils.get_images(split, category)
                if not images:
                    self.log(f"  No images found\n")
                    continue
                
                self.log(f"  Found {len(images)} images")
                
                # Create output directory if new folder mode
                if crop_mode == "new_folder":
                    output_dir = output_path / split / category
                    output_dir.mkdir(parents=True, exist_ok=True)
                
                # Process each image
                for idx, img_path in enumerate(images, 1):
                    stats['total'] += 1
                    
                    try:
                        # Read image
                        img = cv2.imread(str(img_path))
                        if img is None:
                            self.log(f"  [{idx}/{len(images)}] Error reading: {img_path.name}")
                            stats['errors'] += 1
                            continue
                        
                        # Detect panel
                        results = model(img, verbose=False)
                        
                        if len(results[0].boxes) == 0:
                            self.log(f"  [{idx}/{len(images)}] No panel detected: {img_path.name}")
                            stats['no_detection'] += 1
                            continue
                        
                        # Get first detection (highest confidence)
                        box = results[0].boxes[0]
                        x1, y1, x2, y2 = map(int, box.xyxy[0].cpu().numpy())
                        
                        # Crop panel
                        panel_crop = img[y1:y2, x1:x2]
                        
                        # Determine save path
                        if crop_mode == "new_folder":
                            save_path = output_dir / img_path.name
                        else:  # replace or backup_replace
                            save_path = img_path  # Overwrite original
                        
                        # Save cropped image
                        cv2.imwrite(str(save_path), panel_crop)
                        
                        stats['cropped'] += 1
                        
                        if idx % 10 == 0 or idx == len(images):
                            self.log(f"  [{idx}/{len(images)}] Processed")
                    
                    except Exception as e:
                        self.log(f"  [{idx}/{len(images)}] Error: {img_path.name} - {str(e)}")
                        stats['errors'] += 1
                
                self.log("")  # Empty line after each category
        
        # Summary
        self.log("="*60)
        self.log("CROPPING COMPLETED!")
        self.log("="*60)
        self.log(f"Total images: {stats['total']}")
        self.log(f"Successfully cropped: {stats['cropped']}")
        self.log(f"No detection: {stats['no_detection']}")
        self.log(f"Errors: {stats['errors']}")
        
        if crop_mode == "new_folder":
            self.log(f"\nCropped dataset saved to: {output_path}")
        elif crop_mode == "backup_replace":
            self.log(f"\nBackup saved to: {stats['backup_path']}")
            self.log("Original dataset replaced with cropped images")
        else:
            self.log("\nOriginal dataset replaced with cropped images")
        
        return stats


def show_crop_dialog(parent, dataset_utils):
    """Show crop dataset dialog"""
    CropDatasetDialog(parent, dataset_utils)
