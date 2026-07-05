"""
Training Page - Halaman Training Model

Halaman GUI untuk konfigurasi dan menjalankan training model YOLO11.
Mendukung 3 mode training:
- Stage 1 saja (Deteksi Panel)
- Stage 2 saja (Klasifikasi Kotoran)
- Two-Stage (Gabungan Stage 1 + Stage 2)

Author: Muhammad Ridho Assidiqi
Institution: Universitas Gadjah Mada
"""

import tkinter as tk
import threading
from pathlib import Path

from components.button import Button
from components.input import Input
from components.dialog import Dialog
from utils.dataset_utils import DatasetUtils
from utils.training_utils import TrainingUtils


class TrainingPage(tk.Frame):
    """Model Training Page"""
    
    def __init__(self, parent, app):
        super().__init__(parent, bg='#f5f5f5')
        
        self.app = app
        self.dataset_utils = DatasetUtils(Path(__file__).parent.parent / "dataset" / "classification")
        
        # UI References
        self.epochs_input = None
        self.imgsz_input = None
        self.batch_input = None
        self.training_mode_var = None
        self.info_text = None
        self.log_text = None
        self.train_btn = None
        self.device_label = None
        
        # Detect GPU/CPU
        self.device_info = self.detect_device()
        
        self.setup_ui()
    
    def detect_device(self):
        """Detect if GPU is available for training"""
        try:
            import torch
            
            if torch.cuda.is_available():
                gpu_name = torch.cuda.get_device_name(0)
                gpu_memory = torch.cuda.get_device_properties(0).total_memory / (1024**3)
                
                return {
                    'is_gpu': True,
                    'name': f'GPU: {gpu_name}',
                    'detail': f'✅ Training akan menggunakan GPU ({gpu_memory:.1f} GB VRAM)\n'
                             f'   Estimasi waktu: 35-50 menit untuk 100 epochs',
                    'device': 'cuda',
                    'full_name': gpu_name,
                    'memory_gb': gpu_memory
                }
            else:
                return {
                    'is_gpu': False,
                    'name': 'CPU Mode',
                    'detail': '⚠️ Training akan menggunakan CPU (lebih lambat)\n'
                             '   Estimasi waktu: 3-5 jam untuk 50 epochs\n'
                             '   Tip: Install Python 3.11 + PyTorch CUDA untuk GPU training',
                    'device': 'cpu',
                    'full_name': 'CPU',
                    'memory_gb': 0
                }
        except ImportError:
            return {
                'is_gpu': False,
                'name': 'CPU Mode',
                'detail': '⚠️ PyTorch tidak terdeteksi. Training akan menggunakan CPU.',
                'device': 'cpu',
                'full_name': 'CPU',
                'memory_gb': 0
            }
    
    def setup_ui(self):
        """Setup UI"""
        # Main container
        main = tk.Frame(self, bg='#f5f5f5')
        main.pack(fill='both', expand=True, padx=30, pady=25)
        
        # Left panel - Configuration & Dataset Info
        self.setup_left_panel(main)
        
        # Right panel - Training Log
        self.setup_right_panel(main)
        
        # Status bar
        status_frame = tk.Frame(self, bg='#003d7a')
        status_frame.pack(fill='x', side='bottom')
        
        self.status_var = tk.StringVar(value=f"Ready - {self.device_info['name']}")
        status_bar = tk.Label(status_frame, textvariable=self.status_var,
                            bg='#003d7a', fg='white', anchor='w',
                            font=('Segoe UI', 9), padx=15, pady=8)
        status_bar.pack(side='left', fill='x', expand=True)
    
    def setup_left_panel(self, parent):
        """Setup left panel with configuration and dataset info"""
        left_container = tk.Frame(parent, bg='#f5f5f5', width=350)
        left_container.pack(side='left', fill='y', padx=(0, 20))
        left_container.pack_propagate(False)
        
        # Canvas for scrolling
        self.left_canvas = tk.Canvas(left_container, bg='#f5f5f5', bd=0, 
                                     highlightthickness=0)
        self.left_scrollbar = tk.Scrollbar(left_container, orient='vertical', 
                                          command=self.left_canvas.yview)
        
        self.left_canvas.pack(side='left', fill='both', expand=True)
        
        left_panel = tk.Frame(self.left_canvas, bg='#f5f5f5')
        
        def update_scrollbar(event=None):
            # Update scroll region
            self.left_canvas.update_idletasks()
            self.left_canvas.configure(scrollregion=self.left_canvas.bbox('all'))
            
            # Get actual heights
            canvas_height = self.left_canvas.winfo_height()
            content_height = left_panel.winfo_reqheight()
            
            # Check if scrollbar is needed
            if content_height > canvas_height and canvas_height > 1:
                # Show scrollbar
                if not self.left_scrollbar.winfo_ismapped():
                    self.left_scrollbar.pack(side='right', fill='y', before=self.left_canvas)
                # Adjust canvas width when scrollbar is visible
                self.left_canvas.itemconfig(self.left_canvas_window, width=330)
            else:
                # Hide scrollbar
                if self.left_scrollbar.winfo_ismapped():
                    self.left_scrollbar.pack_forget()
                    self.left_canvas.yview_moveto(0)
                # Full width when scrollbar is hidden
                self.left_canvas.itemconfig(self.left_canvas_window, width=350)
        
        # Store update function for external calls
        self.update_left_scrollbar = update_scrollbar
        
        left_panel.bind('<Configure>', update_scrollbar)
        self.left_canvas.bind('<Configure>', update_scrollbar)
        
        # Bind to main window resize
        self.bind('<Configure>', lambda e: self.after_idle(update_scrollbar))
        
        self.left_canvas_window = self.left_canvas.create_window((0, 0), window=left_panel, anchor='nw', width=350)
        self.left_canvas.configure(yscrollcommand=self.left_scrollbar.set)
        
        # Mouse wheel scrolling with enter/leave events
        self.left_mousewheel_bound = False
        
        def on_left_mousewheel(event):
            if self.left_scrollbar.winfo_ismapped():
                self.left_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def on_left_enter(event):
            if not self.left_mousewheel_bound:
                self.bind_all("<MouseWheel>", on_left_mousewheel)
                self.left_mousewheel_bound = True
        
        def on_left_leave(event):
            if self.left_mousewheel_bound:
                self.unbind_all("<MouseWheel>")
                self.left_mousewheel_bound = False
        
        left_container.bind("<Enter>", on_left_enter)
        left_container.bind("<Leave>", on_left_leave)
        
        # Training Configuration
        self.setup_configuration(left_panel)
        
        # Dataset Info
        self.setup_dataset_info(left_panel)
        
        # Start Training Button
        self.train_btn = Button(left_panel, text="Mulai Training", style='success',
                               command=self.start_training)
        self.train_btn.pack(fill='x', pady=(20, 0))
        
        # Initial update after a short delay to ensure proper sizing
        self.after(100, update_scrollbar)
    
    def setup_right_panel(self, parent):
        """Setup right panel with training log"""
        right_panel = tk.Frame(parent, bg='#f5f5f5')
        right_panel.pack(side='right', fill='both', expand=True)
        
        # Training Log
        self.setup_training_log(right_panel)
    
    def setup_configuration(self, parent):
        """Setup training configuration section"""
        # Header
        tk.Label(parent, text="KONFIGURASI TRAINING", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        # Device indicator with selector
        device_color = '#28a745' if self.device_info['is_gpu'] else '#ffc107'
        device_icon = '🎮' if self.device_info['is_gpu'] else '💻'
        
        device_frame = tk.Frame(parent, bg='#f5f5f5')
        device_frame.pack(fill='x', pady=(0, 5))
        
        self.device_label = tk.Label(device_frame, 
                                     text=f"{device_icon} {self.device_info['name']}", 
                                     font=('Segoe UI', 9, 'bold'),
                                     bg=device_color, fg='white',
                                     padx=10, pady=3, relief='flat')
        self.device_label.pack(side='left')
        
        # Device selector (if GPU available)
        if self.device_info['is_gpu']:
            self.force_cpu_var = tk.BooleanVar(value=False)
            
            device_selector = tk.Checkbutton(device_frame,
                                            text="Force CPU",
                                            variable=self.force_cpu_var,
                                            command=self.on_device_change,
                                            bg='#f5f5f5', fg='#666',
                                            font=('Segoe UI', 8),
                                            selectcolor='#f5f5f5')
            device_selector.pack(side='left', padx=(5, 0))
        
        # Device info tooltip
        self.device_detail_label = tk.Label(parent,
                                text=self.device_info['detail'],
                                font=('Segoe UI', 8),
                                bg='#f5f5f5', fg='#666',
                                justify='left')
        self.device_detail_label.pack(anchor='w', pady=(0, 15))
        
        # Training Mode Selection
        tk.Label(parent, text="Mode Training:", font=('Segoe UI', 9, 'bold'),
                bg='#f5f5f5', fg='#333').pack(anchor='w', pady=(0, 5))
        
        self.training_mode_var = tk.StringVar(value="two_stage")
        
        mode_frame = tk.Frame(parent, bg='#f5f5f5')
        mode_frame.pack(fill='x', pady=(0, 15))
        
        # Radio buttons for training modes
        tk.Radiobutton(mode_frame, text="Stage 1 Saja (Deteksi Panel)", 
                      variable=self.training_mode_var, value="stage1",
                      bg='#f5f5f5', fg='#333', font=('Segoe UI', 9),
                      command=self.on_mode_change).pack(anchor='w')
        
        tk.Radiobutton(mode_frame, text="Stage 2 Saja (Klasifikasi Kotoran)", 
                      variable=self.training_mode_var, value="stage2",
                      bg='#f5f5f5', fg='#333', font=('Segoe UI', 9),
                      command=self.on_mode_change).pack(anchor='w')
        
        tk.Radiobutton(mode_frame, text="Two-Stage (Gabungan)", 
                      variable=self.training_mode_var, value="two_stage",
                      bg='#f5f5f5', fg='#333', font=('Segoe UI', 9),
                      command=self.on_mode_change).pack(anchor='w')
        
        # Info text
        self.mode_info_label = tk.Label(parent, 
                             text="Training Two-Stage Detection:\n"
                                  "1. Deteksi Panel Surya (YOLO11 Detection)\n"
                                  "2. Klasifikasi Kotoran (YOLO11 Classification)",
                             font=('Segoe UI', 9),
                             bg='#f5f5f5', fg='#666',
                             justify='left')
        self.mode_info_label.pack(anchor='w', pady=(0, 15))
        
        # Epochs (min: 1, max: 1000)
        self.epochs_input = Input(parent, label="Epochs:", hint="(50-100)", width=15, 
                                 min_value=1, max_value=1000)
        self.epochs_input.set("50")
        self.epochs_input.pack(fill='x', pady=(0, 15))
        
        # Image size (min: 32, max: 1280)
        self.imgsz_input = Input(parent, label="Ukuran Gambar:", hint="(224/640)", width=15,
                                min_value=32, max_value=1280)
        self.imgsz_input.set("640")
        self.imgsz_input.pack(fill='x', pady=(0, 15))
        
        # Batch size (min: 1, max: 128)
        self.batch_input = Input(parent, label="Batch Size:", hint="(8/16/32)", width=15,
                                min_value=1, max_value=128)
        self.batch_input.set("16")
        self.batch_input.pack(fill='x', pady=(0, 0))
    
    def on_device_change(self):
        """Handle device change (GPU/CPU toggle)"""
        if hasattr(self, 'force_cpu_var') and self.force_cpu_var.get():
            # Force CPU mode
            self.device_label.config(text="💻 CPU Mode (Forced)", bg='#ffc107')
            self.device_detail_label.config(
                text="⚠️ Training akan menggunakan CPU (dipaksa)\n"
                     "   Estimasi waktu: 3-5 jam untuk 50 epochs\n"
                     "   Uncheck 'Force CPU' untuk kembali ke GPU mode"
            )
            self.status_var.set("Ready - CPU Mode (Forced)")
        else:
            # Use GPU
            device_icon = '🎮' if self.device_info['is_gpu'] else '💻'
            self.device_label.config(
                text=f"{device_icon} {self.device_info['name']}", 
                bg='#28a745' if self.device_info['is_gpu'] else '#ffc107'
            )
            self.device_detail_label.config(text=self.device_info['detail'])
            self.status_var.set(f"Ready - {self.device_info['name']}")
    
    def on_mode_change(self):
        """Handle training mode change"""
        mode = self.training_mode_var.get()
        
        if mode == "stage1":
            info_text = "Training Stage 1 (Deteksi Panel):\n" \
                       "Melatih model YOLO11 Detection untuk\n" \
                       "mendeteksi lokasi panel surya dalam gambar."
            self.imgsz_input.set("640")  # Detection works better with 640
        elif mode == "stage2":
            info_text = "Training Stage 2 (Klasifikasi Kotoran):\n" \
                       "Melatih model YOLO11 Classification untuk\n" \
                       "mengklasifikasi tingkat kotoran panel."
            self.imgsz_input.set("640")  # Classification uses 640 (same as detection)
        else:  # two_stage
            info_text = "Training Two-Stage Detection:\n" \
                       "1. Deteksi Panel Surya (YOLO11 Detection)\n" \
                       "2. Klasifikasi Kotoran (YOLO11 Classification)"
            self.imgsz_input.set("640")  # Default for two-stage
        
        self.mode_info_label.config(text=info_text)
        self.update_dataset_info()
    
    def setup_dataset_info(self, parent):
        """Setup dataset info section"""
        tk.Label(parent, text="INFO DATASET", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(25, 10))
        
        info_frame = tk.Frame(parent, bg='white', bd=1, relief='solid')
        info_frame.pack(fill='both', expand=True, pady=(0, 0))
        
        self.info_text = tk.Text(info_frame, height=12, font=('Consolas', 9),
                                bg='white', fg='#333', bd=0, padx=15, pady=15,
                                wrap='word')
        self.info_text.pack(fill='both', expand=True)
        
        # Load dataset stats
        self.update_dataset_info()
    
    def update_dataset_info(self):
        """Update dataset info based on selected training mode"""
        self.info_text.config(state='normal')
        self.info_text.delete('1.0', 'end')
        
        mode = self.training_mode_var.get()
        
        if mode == "stage1":
            # Stage 1 only: Panel Detection
            self.info_text.insert('end', "STAGE 1: DETEKSI PANEL\n")
            self.info_text.insert('end', "="*40 + "\n\n")
            
            dataset_path1 = Path(__file__).parent.parent / "dataset" / "detection" / "images"
            if dataset_path1.exists():
                detection_utils = DatasetUtils(dataset_path1)
                stats1 = detection_utils.get_statistics()
                train1 = stats1.get('train', {}).get('all', 0)
                val1 = stats1.get('val', {}).get('all', 0)
                self.info_text.insert('end', f"Dataset Deteksi Panel:\n")
                self.info_text.insert('end', f"  Train: {train1} gambar\n")
                self.info_text.insert('end', f"  Val: {val1} gambar\n")
                self.info_text.insert('end', f"  Total: {train1 + val1} gambar\n")
                if train1 == 0 and val1 == 0:
                    self.info_text.insert('end', "  ⚠ Dataset kosong!\n")
                    self.info_text.insert('end', "  Buat di Dataset Manager (Detection)\n")
            else:
                self.info_text.insert('end', "Dataset Deteksi Panel:\n")
                self.info_text.insert('end', "  ✗ Dataset tidak ditemukan!\n")
                self.info_text.insert('end', "  Buat di Dataset Manager (Detection)\n")
        
        elif mode == "stage2":
            # Stage 2 only: Dirt Classification
            self.info_text.insert('end', "STAGE 2: KLASIFIKASI KOTORAN\n")
            self.info_text.insert('end', "="*40 + "\n\n")
            
            stats2 = self.dataset_utils.get_statistics()
            train2 = sum(stats2.get('train', {}).values())
            val2 = sum(stats2.get('val', {}).values())
            
            self.info_text.insert('end', f"Dataset Klasifikasi Kotoran:\n")
            for category, count in stats2.get('train', {}).items():
                val_count = stats2.get('val', {}).get(category, 0)
                self.info_text.insert('end', f"  {category}: {count + val_count} gambar\n")
            
            self.info_text.insert('end', f"\nTotal:\n")
            self.info_text.insert('end', f"  Train: {train2} gambar\n")
            self.info_text.insert('end', f"  Val: {val2} gambar\n")
            self.info_text.insert('end', f"  Total: {train2 + val2} gambar\n")
            
            if train2 == 0 and val2 == 0:
                self.info_text.insert('end', "  ⚠ Dataset kosong!\n")
                self.info_text.insert('end', "  Buat di Dataset Manager (Classification)\n")
        
        else:  # two_stage
            # Two-Stage: Both stages
            self.info_text.insert('end', "TWO-STAGE DETECTION\n")
            self.info_text.insert('end', "="*40 + "\n\n")
            
            # Stage 1: Panel Detection
            dataset_path1 = Path(__file__).parent.parent / "dataset" / "detection" / "images"
            if dataset_path1.exists():
                detection_utils = DatasetUtils(dataset_path1)
                stats1 = detection_utils.get_statistics()
                train1 = stats1.get('train', {}).get('all', 0)
                val1 = stats1.get('val', {}).get('all', 0)
                self.info_text.insert('end', f"Stage 1 (Deteksi Panel):\n")
                self.info_text.insert('end', f"  Train: {train1} gambar\n")
                self.info_text.insert('end', f"  Val: {val1} gambar\n")
                if train1 == 0 and val1 == 0:
                    self.info_text.insert('end', "  ⚠ Dataset kosong!\n")
            else:
                self.info_text.insert('end', "Stage 1 (Deteksi Panel):\n")
                self.info_text.insert('end', "  ✗ Dataset tidak ditemukan!\n")
                self.info_text.insert('end', "  Buat di Dataset Manager (Detection)\n")
            
            self.info_text.insert('end', "\n")
            
            # Stage 2: Dirt Classification
            stats2 = self.dataset_utils.get_statistics()
            train2 = sum(stats2.get('train', {}).values())
            val2 = sum(stats2.get('val', {}).values())
            self.info_text.insert('end', f"Stage 2 (Klasifikasi Kotoran):\n")
            self.info_text.insert('end', f"  Train: {train2} gambar\n")
            self.info_text.insert('end', f"  Val: {val2} gambar\n")
            if train2 == 0 and val2 == 0:
                self.info_text.insert('end', "  ⚠ Dataset kosong!\n")
                self.info_text.insert('end', "  Buat di Dataset Manager (Classification)\n")
            
            self.info_text.insert('end', "\n")
            self.info_text.insert('end', "="*40 + "\n")
            self.info_text.insert('end', f"Total: {train1+train2+val1+val2} gambar\n")
        
        self.info_text.config(state='disabled')
    
    def setup_training_log(self, parent):
        """Setup training log section"""
        tk.Label(parent, text="LOG TRAINING", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        log_container = tk.Frame(parent, bg='white', bd=1, relief='solid')
        log_container.pack(fill='both', expand=True)
        
        # Canvas for scrolling
        self.log_canvas = tk.Canvas(log_container, bg='white', bd=0, highlightthickness=0)
        self.log_scrollbar = tk.Scrollbar(log_container, orient='vertical', 
                                         command=self.log_canvas.yview)
        
        self.log_canvas.pack(side='left', fill='both', expand=True)
        
        log_frame = tk.Frame(self.log_canvas, bg='white')
        
        def update_log_scrollbar(event=None):
            # Update scroll region
            self.log_canvas.update_idletasks()
            self.log_canvas.configure(scrollregion=self.log_canvas.bbox('all'))
            
            # Get actual heights
            canvas_height = self.log_canvas.winfo_height()
            content_height = log_frame.winfo_reqheight()
            
            # Check if scrollbar is needed
            if content_height > canvas_height and canvas_height > 1:
                # Show scrollbar
                if not self.log_scrollbar.winfo_ismapped():
                    self.log_scrollbar.pack(side='right', fill='y', before=self.log_canvas)
            else:
                # Hide scrollbar
                if self.log_scrollbar.winfo_ismapped():
                    self.log_scrollbar.pack_forget()
                    self.log_canvas.yview_moveto(0)
        
        # Store update function
        self.update_log_scrollbar = update_log_scrollbar
        
        log_frame.bind('<Configure>', update_log_scrollbar)
        self.log_canvas.bind('<Configure>', update_log_scrollbar)
        
        # Bind to main window resize
        self.bind('<Configure>', lambda e: self.after_idle(update_log_scrollbar))
        
        self.log_canvas_window = self.log_canvas.create_window((0, 0), window=log_frame, anchor='nw')
        self.log_canvas.configure(yscrollcommand=self.log_scrollbar.set)
        
        # Mouse wheel scrolling
        self.log_mousewheel_bound = False
        
        def on_log_mousewheel(event):
            if self.log_scrollbar.winfo_ismapped():
                self.log_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def on_log_enter(event):
            if not self.log_mousewheel_bound:
                self.bind_all("<MouseWheel>", on_log_mousewheel)
                self.log_mousewheel_bound = True
        
        def on_log_leave(event):
            if self.log_mousewheel_bound:
                self.unbind_all("<MouseWheel>")
                self.log_mousewheel_bound = False
        
        log_container.bind("<Enter>", on_log_enter)
        log_container.bind("<Leave>", on_log_leave)
        
        # Text widget inside frame
        self.log_text = tk.Text(log_frame, font=('Consolas', 9),
                               bg='white', fg='#333', bd=0, padx=15, pady=15,
                               wrap='word')
        self.log_text.pack(fill='both', expand=True)
        
        self.log_text.insert('end', 'Siap untuk memulai training...\n')
        self.log_text.insert('end', '\n')
        self.log_text.insert('end', 'Tips:\n')
        self.log_text.insert('end', '- Pastikan dataset memiliki cukup gambar (min 100 per kategori)\n')
        self.log_text.insert('end', '- Training membutuhkan waktu 30 menit - 2 jam\n')
        self.log_text.insert('end', '- GPU disarankan untuk training lebih cepat\n')
        
        # Update canvas window width when canvas resizes
        def on_canvas_configure(event):
            self.log_canvas.itemconfig(self.log_canvas_window, width=event.width)
            update_log_scrollbar()
        
        self.log_canvas.bind('<Configure>', on_canvas_configure)
    
    def start_training(self):
        """Start training process"""
        try:
            epochs = int(self.epochs_input.get())
            imgsz = int(self.imgsz_input.get())
            batch = int(self.batch_input.get())
            
            # Validate
            if epochs < 1 or epochs > 1000:
                Dialog.show_error(self, "Error", "Epochs must be between 1 and 1000")
                return
            
            if imgsz not in [224, 640]:
                Dialog.show_warning(self, "Warning", 
                                  "Image size should be 224 or 640 for best results")
            
            if batch not in [8, 16, 32]:
                Dialog.show_warning(self, "Warning", 
                                  "Batch size should be 8, 16, or 32 for best results")
            
            # Validate dataset based on mode
            if not self.validate_dataset_for_mode():
                return
            
            # Disable button
            self.train_btn.config(state='disabled', text='Training sedang berjalan...',
                                bg='#6c757d', fg='white')
            self.update()
            
            # Clear log
            self.log_text.delete('1.0', 'end')
            
            # Run training in thread based on mode
            thread = threading.Thread(
                target=self.run_training_by_mode,
                args=(epochs, imgsz, batch)
            )
            thread.daemon = True
            thread.start()
            
        except ValueError:
            Dialog.show_error(self, "Error", "Nilai konfigurasi tidak valid!")
    
    def validate_dataset_for_mode(self):
        """Validate dataset exists based on selected training mode"""
        mode = self.training_mode_var.get()
        
        if mode == "stage1":
            # Validate Stage 1: Panel detection dataset only
            dataset_path1 = Path(__file__).parent.parent / "dataset" / "detection"
            if not dataset_path1.exists():
                Dialog.show_error(self, "Error", 
                                "Dataset deteksi panel tidak ditemukan!\n\n"
                                "Path: dataset/detection/\n\n"
                                "Silakan buat dataset Stage 1 terlebih dahulu\n"
                                "menggunakan Dataset Manager (mode Detection).")
                return False
            
            data_yaml1 = dataset_path1 / "data.yaml"
            if not data_yaml1.exists():
                Dialog.show_error(self, "Error", 
                                "data.yaml tidak ditemukan di dataset deteksi panel!")
                return False
            
            # Count detection dataset images
            detection_utils = DatasetUtils(dataset_path1 / "images")
            stats1 = detection_utils.get_statistics()
            total_detection = sum(stats1.get('train', {}).values()) + sum(stats1.get('val', {}).values())
            
            if total_detection == 0:
                Dialog.show_error(self, "Error", 
                                "Dataset deteksi panel kosong!\n\n"
                                "Stage 1 membutuhkan gambar panel surya dengan label.\n\n"
                                "Silakan tambahkan gambar dan labeling di\n"
                                "Dataset Manager (mode Detection).")
                return False
            
            if total_detection < 20:
                warning_msg = f"Dataset deteksi panel terlalu kecil: {total_detection} gambar\n\n"
                warning_msg += "Minimum yang disarankan: 100+ gambar dengan label\n\n"
                warning_msg += "Lanjutkan training?"
                
                result = Dialog.show_confirm(self, "Peringatan", warning_msg)
                if not result:
                    return False
        
        elif mode == "stage2":
            # Validate Stage 2: Dirt classification dataset only
            stats2 = self.dataset_utils.get_statistics()
            total_classification = sum(stats2['train'].values()) + sum(stats2['val'].values())
            
            if total_classification == 0:
                Dialog.show_error(self, "Error", 
                                "Dataset klasifikasi kotoran kosong!\n\n"
                                "Stage 2 membutuhkan gambar untuk klasifikasi.\n\n"
                                "Silakan tambahkan gambar ke dataset\n"
                                "menggunakan Dataset Manager (mode Classification).")
                return False
            
            # Check data.yaml for classification
            dataset_path2 = Path(__file__).parent.parent / "dataset" / "classification"
            data_yaml2 = dataset_path2 / "data.yaml"
            if not data_yaml2.exists():
                Dialog.show_error(self, "Error", 
                                "data.yaml tidak ditemukan di dataset klasifikasi!\n\n"
                                "Pastikan struktur dataset sudah benar.")
                return False
            
            if total_classification < 20:
                warning_msg = f"Dataset klasifikasi terlalu kecil: {total_classification} gambar\n\n"
                warning_msg += "Minimum yang disarankan: 100+ gambar per kategori\n\n"
                warning_msg += "Lanjutkan training?"
                
                result = Dialog.show_confirm(self, "Peringatan", warning_msg)
                if not result:
                    return False
        
        else:  # two_stage
            # Validate both datasets for two-stage training
            # Check Stage 1: Panel detection dataset
            dataset_path1 = Path(__file__).parent.parent / "dataset" / "detection"
            if not dataset_path1.exists():
                Dialog.show_error(self, "Error", 
                                "Dataset deteksi panel tidak ditemukan!\n\n"
                                "Path: dataset/detection/\n\n"
                                "Silakan buat dataset Stage 1 terlebih dahulu\n"
                                "menggunakan Dataset Manager (mode Detection).")
                return False
            
            data_yaml1 = dataset_path1 / "data.yaml"
            if not data_yaml1.exists():
                Dialog.show_error(self, "Error", 
                                "data.yaml tidak ditemukan di dataset deteksi panel!")
                return False
            
            # Count detection dataset images
            detection_utils = DatasetUtils(dataset_path1 / "images")
            stats1 = detection_utils.get_statistics()
            total_detection = sum(stats1.get('train', {}).values()) + sum(stats1.get('val', {}).values())
            
            # Check Stage 2: Dirt classification dataset
            stats2 = self.dataset_utils.get_statistics()
            total_classification = sum(stats2['train'].values()) + sum(stats2['val'].values())
            
            # Check if both datasets are empty
            if total_detection == 0 and total_classification == 0:
                Dialog.show_error(self, "Error", 
                                "Kedua dataset kosong!\n\n"
                                "Stage 1 (Deteksi Panel): 0 gambar\n"
                                "Stage 2 (Klasifikasi): 0 gambar\n\n"
                                "Silakan tambahkan gambar ke dataset\n"
                                "menggunakan Dataset Manager.")
                return False
            
            # Check if detection dataset is empty
            if total_detection == 0:
                Dialog.show_error(self, "Error", 
                                "Dataset deteksi panel kosong!\n\n"
                                "Stage 1 membutuhkan gambar panel surya dengan label.\n\n"
                                "Silakan tambahkan gambar dan labeling di\n"
                                "Dataset Manager (mode Detection).")
                return False
            
            # Check if classification dataset is empty
            if total_classification == 0:
                Dialog.show_error(self, "Error", 
                                "Dataset klasifikasi kotoran kosong!\n\n"
                                "Stage 2 membutuhkan gambar untuk klasifikasi.\n\n"
                                "Silakan tambahkan gambar ke dataset\n"
                                "menggunakan Dataset Manager (mode Classification).")
                return False
            
            # Warning if datasets are too small
            warnings = []
            if total_detection < 20:
                warnings.append(f"Stage 1 (Deteksi Panel): {total_detection} gambar")
            if total_classification < 20:
                warnings.append(f"Stage 2 (Klasifikasi): {total_classification} gambar")
            
            if warnings:
                warning_msg = "Dataset terlalu kecil:\n\n" + "\n".join(warnings)
                warning_msg += "\n\nMinimum yang disarankan:\n"
                warning_msg += "- Stage 1: 100+ gambar panel (dengan label)\n"
                warning_msg += "- Stage 2: 100+ gambar per kategori\n\n"
                warning_msg += "Lanjutkan training?"
                
                result = Dialog.show_confirm(self, "Peringatan", warning_msg)
                if not result:
                    return False
            
            # Check data.yaml for classification
            dataset_path2 = Path(__file__).parent.parent / "dataset" / "classification"
            data_yaml2 = dataset_path2 / "data.yaml"
            if not data_yaml2.exists():
                Dialog.show_error(self, "Error", 
                                "data.yaml tidak ditemukan di dataset klasifikasi!\n\n"
                                "Pastikan struktur dataset sudah benar.")
                return False
        
        return True
    
    def run_training_by_mode(self, epochs, imgsz, batch):
        """Run training based on selected mode"""
        def log(msg):
            """Log message to UI"""
            self.log_text.insert('end', msg + '\n')
            self.log_text.see('end')
            self.update()
        
        try:
            mode = self.training_mode_var.get()
            
            # Determine device
            device = 'cpu' if (hasattr(self, 'force_cpu_var') and self.force_cpu_var.get()) else self.device_info['device']
            
            log(f"Memulai training mode: {mode}")
            log(f"Device: {device.upper()}")
            log(f"Epochs: {epochs}, Ukuran Gambar: {imgsz}, Batch: {batch}")
            log("="*60 + "\n")
            
            # Import TrainingUtils
            from utils.training_utils import TrainingUtils
            
            if mode == "stage1":
                # Train Stage 1 only: Panel Detection
                log("--- STAGE 1: DETEKSI PANEL ---\n")
                TrainingUtils.train_stage1_panel_detection(epochs, imgsz, batch, device=device)
                log("\n✓ Stage 1 selesai!")
                
                log("\n" + "="*60)
                log("✓ Training Stage 1 selesai!")
                log("="*60)
                log("\nModel siap untuk deployment:")
                log("  runs/detect/<nama_run>/weights/best.pt")
                
                # Show success dialog
                self.after(100, lambda: Dialog.show_info(
                    self, "Training Selesai",
                    "Training Stage 1 (Deteksi Panel) berhasil!\n\n"
                    "Model panel detection telah dibuat.\n\n"
                    "Lihat tab Analytics untuk melihat hasil.\n"
                    "Model siap untuk di-deploy ke Raspberry Pi."
                ))
            
            elif mode == "stage2":
                # Train Stage 2 only: Dirt Classification
                log("--- STAGE 2: KLASIFIKASI KOTORAN ---\n")
                TrainingUtils.train_stage2_dirt_classification(epochs, imgsz, batch, device=device)
                log("\n✓ Stage 2 selesai!")
                
                log("\n" + "="*60)
                log("✓ Training Stage 2 selesai!")
                log("="*60)
                log("\nModel siap untuk deployment:")
                log("  runs/classify/<nama_run>/weights/best.pt")
                
                # Show success dialog
                self.after(100, lambda: Dialog.show_info(
                    self, "Training Selesai",
                    "Training Stage 2 (Klasifikasi Kotoran) berhasil!\n\n"
                    "Model dirt classification telah dibuat.\n\n"
                    "Lihat tab Analytics untuk melihat hasil.\n"
                    "Model siap untuk di-deploy ke Raspberry Pi."
                ))
            
            else:  # two_stage
                # Train both stages
                log("--- STAGE 1: DETEKSI PANEL ---\n")
                TrainingUtils.train_stage1_panel_detection(epochs, imgsz, batch, device=device)
                log("\n✓ Stage 1 selesai!")
                
                log("\n" + "="*60)
                log("--- STAGE 2: KLASIFIKASI KOTORAN ---\n")
                TrainingUtils.train_stage2_dirt_classification(epochs, imgsz, batch, device=device)
                log("\n✓ Stage 2 selesai!")
                
                log("\n" + "="*60)
                log("✓ Training Two-Stage selesai!")
                log("="*60)
                log("\nModel siap untuk deployment:")
                log("  1. runs/detect/<nama_run>/weights/best.pt")
                log("  2. runs/classify/<nama_run>/weights/best.pt")
                
                # Show success dialog
                self.after(100, lambda: Dialog.show_info(
                    self, "Training Selesai",
                    "Training Two-Stage berhasil diselesaikan!\n\n"
                    "2 model telah dibuat:\n"
                    "1. Panel Detection (Stage 1)\n"
                    "2. Dirt Classification (Stage 2)\n\n"
                    "Lihat tab Analytics untuk melihat hasil.\n"
                    "Model siap untuk di-deploy ke Raspberry Pi."
                ))
        
        except Exception as e:
            error_msg = str(e)
            log(f"\n✗ Error: {error_msg}")
            self.after(100, lambda: Dialog.show_error(
                self, "Training Gagal",
                f"Training gagal:\n{error_msg}"
            ))
        
        finally:
            # Re-enable button
            self.train_btn.config(state='normal', text='Mulai Training',
                                bg='#28a745', fg='white')
