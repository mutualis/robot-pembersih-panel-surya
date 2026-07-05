"""
Tester Page - Halaman Testing Model

Halaman GUI untuk menguji model YOLO yang sudah di-training.
Mendukung:
- Single model testing (classification atau detection)
- Two-stage testing (detection + classification)
- Input dari gambar, video, atau kamera webcam

Author: Muhammad Ridho Assidiqi
Institution: Universitas Gadjah Mada
"""

import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageTk
import cv2
from pathlib import Path

from components.button import Button
from components.dialog import Dialog
from utils.model_utils import ModelUtils


class TesterPage(tk.Frame):
    """Model Tester Page"""
    
    def __init__(self, parent, app):
        super().__init__(parent, bg='#f5f5f5')
        
        self.app = app
        
        # State
        self.model = None
        self.detection_model = None
        self.classification_model = None
        self.testing_mode = "single"  # single, two_stage
        self.current_mode = "image"  # image, video, camera
        self.current_image_path = None
        self.current_video_path = None
        self.current_image = None
        self.video_capture = None
        self.is_playing = False
        self.run_detection = False  # True = overlay deteksi pada feed live
        
        # UI References
        self.testing_mode_var = None
        self.model_path_var = None
        self.detection_model_path_var = None
        self.classification_model_path_var = None
        self.result_text = None
        self.canvas = None
        self.test_btn = None
        self.mode_buttons = {}
        self.model_section = None
        self.two_stage_section = None
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup UI"""
        # Status bar (create first so it's available for other methods)
        self.status_var = tk.StringVar(value="Ready")
        status_bar = tk.Label(self, textvariable=self.status_var,
                            bg='#003d7a', fg='white', anchor='w',
                            font=('Segoe UI', 9), padx=15, pady=8)
        status_bar.pack(fill='x', side='bottom')
        
        # Main container
        main = tk.Frame(self, bg='#f5f5f5')
        main.pack(fill='both', expand=True, padx=30, pady=25)
        
        # Left panel - Controls
        self.setup_left_panel(main)
        
        # Right panel - Preview
        self.setup_right_panel(main)
        
        # Initialize testing mode display (after all UI is created)
        self.on_testing_mode_change()
    
    def setup_left_panel(self, parent):
        """Setup left panel"""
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
        
        # Model section
        tk.Label(left_panel, text="MODEL", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        # Testing mode selection
        testing_mode_frame = tk.Frame(left_panel, bg='#f5f5f5')
        testing_mode_frame.pack(fill='x', pady=(0, 10))
        
        self.testing_mode_var = tk.StringVar(value="single")
        
        tk.Radiobutton(testing_mode_frame, text="Single Model", 
                      variable=self.testing_mode_var, value="single",
                      bg='#f5f5f5', fg='#333', font=('Segoe UI', 9),
                      command=self.on_testing_mode_change).pack(anchor='w')
        
        tk.Radiobutton(testing_mode_frame, text="Two-Stage (Detection + Classification)", 
                      variable=self.testing_mode_var, value="two_stage",
                      bg='#f5f5f5', fg='#333', font=('Segoe UI', 9),
                      command=self.on_testing_mode_change).pack(anchor='w')
        
        # Single model section
        self.model_section = tk.Frame(left_panel, bg='#f5f5f5')
        self.model_section.pack(fill='x', pady=(0, 10))
        
        model_info_frame = tk.Frame(self.model_section, bg='white', bd=1, relief='solid')
        model_info_frame.pack(fill='x', pady=(0, 10))
        
        self.model_path_var = tk.StringVar(value="Belum dipilih")
        tk.Label(model_info_frame, textvariable=self.model_path_var, 
                bg='white', wraplength=280, font=('Segoe UI', 9),
                padx=10, pady=10).pack(fill='x')
        
        Button(self.model_section, text="Pilih Model (.pt/.onnx)", style='primary',
              command=self.load_model).pack(fill='x', pady=(0, 0))
        
        # Two-stage section
        self.two_stage_section = tk.Frame(left_panel, bg='#f5f5f5')
        
        # Detection model
        tk.Label(self.two_stage_section, text="Stage 1 - Detection Model:", 
                font=('Segoe UI', 9, 'bold'),
                bg='#f5f5f5', fg='#333').pack(anchor='w', pady=(0, 5))
        
        detection_info_frame = tk.Frame(self.two_stage_section, bg='white', bd=1, relief='solid')
        detection_info_frame.pack(fill='x', pady=(0, 5))
        
        self.detection_model_path_var = tk.StringVar(value="Belum dipilih")
        tk.Label(detection_info_frame, textvariable=self.detection_model_path_var, 
                bg='white', wraplength=280, font=('Segoe UI', 8),
                padx=10, pady=8).pack(fill='x')
        
        Button(self.two_stage_section, text="Pilih Detection Model", style='primary',
              command=self.load_detection_model).pack(fill='x', pady=(0, 10))
        
        # Classification model
        tk.Label(self.two_stage_section, text="Stage 2 - Classification Model:", 
                font=('Segoe UI', 9, 'bold'),
                bg='#f5f5f5', fg='#333').pack(anchor='w', pady=(0, 5))
        
        classification_info_frame = tk.Frame(self.two_stage_section, bg='white', bd=1, relief='solid')
        classification_info_frame.pack(fill='x', pady=(0, 5))
        
        self.classification_model_path_var = tk.StringVar(value="Belum dipilih")
        tk.Label(classification_info_frame, textvariable=self.classification_model_path_var, 
                bg='white', wraplength=280, font=('Segoe UI', 8),
                padx=10, pady=8).pack(fill='x')
        
        Button(self.two_stage_section, text="Pilih Classification Model", style='primary',
              command=self.load_classification_model).pack(fill='x', pady=(0, 10))
        
        # Mode section
        tk.Label(left_panel, text="MODE", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        mode_frame = tk.Frame(left_panel, bg='#f5f5f5')
        mode_frame.pack(fill='x', pady=(0, 20))
        
        for idx, mode in enumerate(["image", "video", "camera"]):
            btn = Button(mode_frame, text=mode.upper(), 
                        style='outline',
                        command=lambda m=mode: self.select_mode(m))
            btn.config(bd=1, relief='solid')
            btn.pack(side='left', expand=True, fill='x', padx=(0, 5) if idx < 2 else 0)
            self.mode_buttons[mode] = btn
        
        # Set initial active mode
        self.mode_buttons['image'].config(bg='#003d7a', fg='white',
                                         activebackground='#002a5c', activeforeground='white')
        
        # Input section
        tk.Label(left_panel, text="INPUT", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        self.input_btn = Button(left_panel, text="Pilih Foto Panel Surya", style='primary',
              command=self.load_input)
        self.input_btn.pack(fill='x', pady=(0, 10))

        # Pemilih kamera (mode CAMERA): switch webcam USB vs kamera laptop.
        # Ditampilkan/disembunyikan di select_mode().
        self.camera_select_frame = tk.Frame(left_panel, bg='#f5f5f5')
        tk.Label(self.camera_select_frame, text="Kamera:", font=('Segoe UI', 9),
                 bg='#f5f5f5', fg='#333').pack(side='left', padx=(0, 6))
        self.camera_index_var = tk.StringVar(value="0")
        self.camera_menu = tk.OptionMenu(self.camera_select_frame, self.camera_index_var,
                                         "0", "1", "2", "3", command=self.on_camera_change)
        self.camera_menu.config(bg='white', relief='solid', bd=1, highlightthickness=0,
                                font=('Segoe UI', 9))
        self.camera_menu.pack(side='left', fill='x', expand=True)
        
        self.test_btn = Button(left_panel, text="Test Detection", style='success',
                              command=self.test_detection)
        self.test_btn.pack(fill='x', pady=(0, 10))

        self.bench_btn = Button(left_panel, text="Benchmark Kecepatan (100x)", style='outline',
                              command=self.benchmark_speed)
        self.bench_btn.config(bd=1, relief='solid')
        self.bench_btn.pack(fill='x', pady=(0, 20))
        
        # Results section
        tk.Label(left_panel, text="HASIL DETEKSI", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        result_frame = tk.Frame(left_panel, bg='white', bd=1, relief='solid')
        result_frame.pack(fill='both', expand=True)
        
        self.result_text = tk.Text(result_frame, font=('Consolas', 9), 
                                  bg='white', fg='#333', bd=0,
                                  padx=10, pady=10, wrap='word')
        self.result_text.pack(fill='both', expand=True)
        
        # Initial update after a short delay to ensure proper sizing
        self.after(100, update_scrollbar)
    
    def setup_right_panel(self, parent):
        """Setup right panel - Preview"""
        right_panel = tk.Frame(parent, bg='#f5f5f5')
        right_panel.pack(side='right', fill='both', expand=True)
        
        tk.Label(right_panel, text="PREVIEW", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        canvas_frame = tk.Frame(right_panel, bg='#f5f5f5', bd=1, relief='solid')
        canvas_frame.pack(fill='both', expand=True)
        
        self.canvas = tk.Canvas(canvas_frame, bg='#f5f5f5', bd=0, highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
    
    def on_testing_mode_change(self):
        """Handle testing mode change"""
        mode = self.testing_mode_var.get()
        
        if mode == "single":
            # Show single model section
            self.model_section.pack(fill='x', pady=(0, 10))
            self.two_stage_section.pack_forget()
        else:  # two_stage
            # Show two-stage section
            self.model_section.pack_forget()
            self.two_stage_section.pack(fill='x', pady=(0, 10))
        
        self.testing_mode = mode
        self.status_var.set(f"Testing mode: {mode}")
    
    def select_mode(self, mode):
        """Select input mode"""
        # Stop any running video/camera
        self.stop_video()
        
        # Update button styles
        for m, btn in self.mode_buttons.items():
            if m == mode:
                btn.config(bg='#003d7a', fg='white',
                          activebackground='#002a5c', activeforeground='white')
            else:
                btn.config(bg='white', fg='#003d7a',
                          activebackground='#e6f2ff', activeforeground='#003d7a')
        
        self.current_mode = mode
        
        # Update input button text
        if mode == "image":
            self.input_btn.config(text="Pilih Foto Panel Surya")
            self.test_btn.config(text="Test Detection")
            self.camera_select_frame.pack_forget()
        elif mode == "video":
            self.input_btn.config(text="Pilih Video")
            self.test_btn.config(text="Play Video")
            self.camera_select_frame.pack_forget()
        else:  # camera
            self.input_btn.config(text="Buka Kamera")
            self.test_btn.config(text="Start Camera")
            # Tampilkan pemilih kamera tepat di bawah tombol input
            self.camera_select_frame.pack(fill='x', pady=(0, 10), after=self.input_btn)
        
        # Clear canvas
        self.canvas.delete("all")
        self.status_var.set(f"Mode: {mode.upper()}")
    
    def load_input(self):
        """Load input based on current mode"""
        if self.current_mode == "image":
            self.load_image()
        elif self.current_mode == "video":
            self.load_video()
        else:  # camera
            self.open_camera()
    
    def load_video(self):
        """Load video file"""
        file_path = filedialog.askopenfilename(
            title="Pilih Video",
            filetypes=[("Video files", "*.mp4 *.avi *.mov *.mkv"), ("All files", "*.*")]
        )
        
        if file_path:
            self.current_video_path = file_path
            self.status_var.set(f"Video loaded: {Path(file_path).name}")
            self.log_result(f"\nVideo loaded: {file_path}\n")
    
    def on_camera_change(self, *_):
        """Ganti kamera (index) saat dropdown diubah pada mode CAMERA."""
        if self.current_mode != 'camera':
            return
        # Lepas kamera lama lalu buka kamera baru sesuai index terpilih
        self.stop_video()
        self.open_camera()

    def open_camera(self):
        """Open webcam (index dipilih dari dropdown; fallback ke index lain)."""
        try:
            if self.video_capture is None:
                import sys
                use_dshow = sys.platform.startswith('win')
                try:
                    sel = int(self.camera_index_var.get())
                except Exception:
                    sel = 0
                # Coba index terpilih dulu, lalu fallback ke index lain
                order = [sel] + [i for i in (0, 1, 2, 3) if i != sel]
                cap = None
                opened_idx = None
                for idx in order:
                    c = cv2.VideoCapture(idx, cv2.CAP_DSHOW) if use_dshow else cv2.VideoCapture(idx)
                    if c is not None and c.isOpened():
                        cap = c
                        opened_idx = idx
                        break
                    if c is not None:
                        c.release()
                if cap is None or not cap.isOpened():
                    Dialog.show_error(self, "Error",
                                      "Tidak dapat membuka kamera.\n"
                                      "Pastikan webcam terpasang dan tidak sedang dipakai aplikasi lain.")
                    self.video_capture = None
                    return
                self.video_capture = cap
                # Minta resolusi penuh agar FOV tidak terpotong (webcam sering
                # default ke mode ter-crop / resolusi rendah).
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
                # Sinkronkan dropdown bila yang terbuka ternyata index fallback
                if opened_idx is not None:
                    self.camera_index_var.set(str(opened_idx))
                # Tampilkan satu frame sebagai konfirmasi preview hidup
                ret, frame = cap.read()
                if ret and frame is not None:
                    self.display_image(frame)
                actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
                actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
                self.status_var.set(f"Kamera live (index {opened_idx}, {actual_w}x{actual_h})")
                self.log_result(f"\nKamera live (index {opened_idx}, {actual_w}x{actual_h}). "
                                f"Klik 'Mulai Deteksi' untuk overlay deteksi.\n")
                # Mulai LIVE preview otomatis (tanpa deteksi). Deteksi via tombol.
                self.run_detection = False
                self.test_btn.config(text='Mulai Deteksi', bg='#28a745')
                if not self.is_playing:
                    self.is_playing = True
                    self.process_video_frame()
        except Exception as e:
            Dialog.show_error(self, "Error", f"Error membuka kamera:\n{str(e)}")
    
    def stop_video(self):
        """Stop video/camera playback"""
        self.is_playing = False
        self.run_detection = False
        if self.video_capture is not None:
            self.video_capture.release()
            self.video_capture = None
    
    def load_detection_model(self):
        """Load detection model for two-stage"""
        training_dir = Path(__file__).parent.parent
        runs_dir = training_dir / "runs" / "detect"
        
        file_path = filedialog.askopenfilename(
            title="Pilih Detection Model",
            filetypes=[("Model files", "*.pt *.onnx"), ("All files", "*.*")],
            initialdir=str(runs_dir) if runs_dir.exists() else str(training_dir)
        )
        
        if file_path:
            model, error = ModelUtils.load_model(file_path)
            
            if error:
                Dialog.show_error(self, "Error", f"Failed to load detection model:\n{error}")
                return
            
            self.detection_model = model
            model_name = Path(file_path).name
            self.detection_model_path_var.set(f"✓ {model_name}")
            self.status_var.set(f"Detection model loaded: {model_name}")
            self.log_result(f"Detection model loaded: {file_path}\n")
    
    def load_classification_model(self):
        """Load classification model for two-stage"""
        training_dir = Path(__file__).parent.parent
        runs_dir = training_dir / "runs" / "classify"
        
        file_path = filedialog.askopenfilename(
            title="Pilih Classification Model",
            filetypes=[("Model files", "*.pt *.onnx"), ("All files", "*.*")],
            initialdir=str(runs_dir) if runs_dir.exists() else str(training_dir)
        )
        
        if file_path:
            model, error = ModelUtils.load_model(file_path)
            
            if error:
                Dialog.show_error(self, "Error", f"Failed to load classification model:\n{error}")
                return
            
            self.classification_model = model
            model_name = Path(file_path).name
            self.classification_model_path_var.set(f"✓ {model_name}")
            self.status_var.set(f"Classification model loaded: {model_name}")
            self.log_result(f"Classification model loaded: {file_path}\n")
    
    def load_model(self):
        """Load YOLO model"""
        # Get training directory for initialdir
        training_dir = Path(__file__).parent.parent
        runs_dir = training_dir / "runs"
        
        file_path = filedialog.askopenfilename(
            title="Pilih Model",
            filetypes=[("Model files", "*.pt *.onnx"), ("All files", "*.*")],
            initialdir=str(runs_dir) if runs_dir.exists() else str(training_dir)
        )
        
        if file_path:
            model, error = ModelUtils.load_model(file_path)
            
            if error:
                Dialog.show_error(self, "Error", f"Failed to load model:\n{error}")
                return
            
            self.model = model
            model_name = Path(file_path).name
            self.model_path_var.set(f"✓ {model_name}")
            self.status_var.set(f"Model loaded: {model_name}")
            self.log_result(f"Model loaded: {file_path}\n")
    
    def load_image(self):
        """Load image for testing"""
        # Get training directory for initialdir
        training_dir = Path(__file__).parent.parent
        dataset_dir = training_dir / "dataset"
        
        file_path = filedialog.askopenfilename(
            title="Pilih Foto Panel Surya",
            filetypes=[("Image files", "*.jpg *.jpeg *.png"), ("All files", "*.*")],
            initialdir=str(dataset_dir) if dataset_dir.exists() else str(training_dir)
        )
        
        if file_path:
            try:
                self.current_image_path = file_path
                self.current_image = cv2.imread(file_path)
                
                if self.current_image is None:
                    Dialog.show_error(self, "Error", "Failed to load image")
                    return
                
                self.display_image(self.current_image)
                self.status_var.set(f"Image loaded: {Path(file_path).name}")
                self.log_result(f"\nImage loaded: {file_path}\n")
            except Exception as e:
                Dialog.show_error(self, "Error", f"Error loading image:\n{str(e)}")
    
    def display_image(self, img):
        """Display image on canvas"""
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width > 1 and canvas_height > 1:
            h, w = img_rgb.shape[:2]
            scale = min(canvas_width/w, canvas_height/h) * 0.95
            new_w, new_h = int(w*scale), int(h*scale)
            img_resized = cv2.resize(img_rgb, (new_w, new_h))
            
            img_pil = Image.fromarray(img_resized)
            img_tk = ImageTk.PhotoImage(img_pil)
            
            self.canvas.delete("all")
            self.canvas.create_image(canvas_width//2, canvas_height//2, 
                                    image=img_tk, anchor='center')
            self.canvas.image = img_tk
    
    def test_detection(self):
        """Run detection based on current mode"""
        # Validation based on testing mode
        if self.testing_mode == "single":
            if self.model is None:
                Dialog.show_warning(self, "Warning", "Pilih model terlebih dahulu!")
                return
        else:  # two_stage
            if self.detection_model is None or self.classification_model is None:
                Dialog.show_warning(self, "Warning", 
                                  "Pilih kedua model (detection dan classification) terlebih dahulu!")
                return
        
        if self.current_mode == "image":
            self.test_image_detection()
        elif self.current_mode == "video":
            self.test_video_detection()
        else:  # camera
            self.test_camera_detection()

    def _bench_two_stage_once(self, image):
        """Satu iterasi two-stage: ukur waktu Stage 1 (deteksi) & Stage 2 (klasifikasi)."""
        import time
        t0 = time.perf_counter()
        det = self.detection_model(image, conf=0.7, verbose=False)[0]
        s1 = (time.perf_counter() - t0) * 1000.0
        s2 = 0.0
        boxes = det.boxes
        if len(boxes) > 0:
            bbox = boxes[0].xyxy[0].cpu().numpy()
            x1, y1, x2, y2 = map(int, bbox)
            crop = image[y1:y2, x1:x2]
            if crop.size > 0:
                t1 = time.perf_counter()
                self.classification_model(crop, conf=0.7, verbose=False)
                s2 = (time.perf_counter() - t1) * 1000.0
        return s1, s2

    def benchmark_speed(self):
        """Benchmark kecepatan inferensi (100x) untuk pengukuran kinerja model.

        - Mode single: mengukur 1 model (mis. model deteksi panel) → kecepatan model itu.
        - Mode two-stage: mengukur Stage 1 (deteksi panel) + Stage 2 (klasifikasi).
        Menyimpan CSV (per-iterasi) + TXT (ringkasan) ke folder analysis_output/.
        """
        import time, statistics, csv, os
        from datetime import datetime

        # Tentukan citra untuk benchmark: dari foto (IMAGE) atau frame kamera (CAMERA)
        bench_image = None
        if self.current_mode == "image":
            bench_image = self.current_image
        elif self.current_mode == "camera" and self.video_capture is not None:
            ret, frm = self.video_capture.read()
            if ret and frm is not None:
                bench_image = frm
        if bench_image is None:
            Dialog.show_warning(self, "Benchmark",
                                "Muat foto (mode IMAGE) atau buka kamera (mode CAMERA) dulu.")
            return
        if self.testing_mode == "single":
            if self.model is None:
                Dialog.show_warning(self, "Benchmark", "Pilih model dulu.")
                return
        else:
            if self.detection_model is None or self.classification_model is None:
                Dialog.show_warning(self, "Benchmark",
                                    "Pilih kedua model (detection + classification) dulu.")
                return

        runs, warmup = 100, 5
        image = bench_image

        # Pause live loop kamera selama benchmark agar tidak bentrok baca frame
        prev_playing = self.is_playing
        self.is_playing = False

        # Info perangkat (GPU/CPU)
        try:
            import torch
            device = (torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU")
        except Exception:
            device = "tidak diketahui"

        self.bench_btn.config(state='disabled', text='Benchmarking...')
        self.test_btn.config(state='disabled')
        self.update()
        try:
            s1_times, s2_times, tot_times = [], [], []

            # Warmup
            for _ in range(warmup):
                if self.testing_mode == "single":
                    self.model(image, verbose=False)
                else:
                    self._bench_two_stage_once(image)

            # Pengukuran
            for i in range(runs):
                if self.testing_mode == "single":
                    t0 = time.perf_counter()
                    self.model(image, verbose=False)
                    tot = (time.perf_counter() - t0) * 1000.0
                    s1_times.append(tot); s2_times.append(0.0); tot_times.append(tot)
                else:
                    s1, s2 = self._bench_two_stage_once(image)
                    s1_times.append(s1); s2_times.append(s2); tot_times.append(s1 + s2)
                if (i + 1) % 10 == 0:
                    self.status_var.set(f"Benchmark: {i + 1}/{runs}")
                    self.update()

            def _st(v):
                return {
                    'mean': statistics.mean(v),
                    'median': statistics.median(v),
                    'std': statistics.pstdev(v) if len(v) > 1 else 0.0,
                    'min': min(v), 'max': max(v),
                }

            s1s, s2s, tots = _st(s1_times), _st(s2_times), _st(tot_times)
            fps = round(1000.0 / tots['mean'], 2) if tots['mean'] > 0 else 0

            # Simpan CSV (per-iterasi) + TXT (ringkasan)
            out_dir = os.path.abspath('analysis_output')
            os.makedirs(out_dir, exist_ok=True)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            tag = "single" if self.testing_mode == "single" else "twostage"
            csv_path = os.path.join(out_dir, f"inference_benchmark_gpu_{tag}_{ts}.csv")
            txt_path = os.path.join(out_dir, f"inference_benchmark_gpu_{tag}_{ts}.txt")

            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["iterasi", "stage1_ms", "stage2_ms", "total_ms", "fps"])
                for i in range(runs):
                    tot_i = tot_times[i]
                    fps_i = round(1000.0 / tot_i, 2) if tot_i > 0 else 0
                    w.writerow([i + 1, round(s1_times[i], 3), round(s2_times[i], 3),
                                round(tot_i, 3), fps_i])

            with open(txt_path, "w", encoding="utf-8") as f:
                f.write("=" * 60 + "\n")
                f.write("BENCHMARK INFERENSI (LAPTOP) — Model Tester\n")
                f.write(f"Waktu   : {datetime.now().isoformat()}\n")
                f.write(f"Device  : {device}\n")
                f.write(f"Mode    : {self.testing_mode}\n")
                f.write(f"Sumber  : {self.current_image_path}\n")
                f.write(f"Iterasi : {runs} (warmup {warmup})\n")
                f.write("=" * 60 + "\n\n")
                if self.testing_mode == "two_stage":
                    f.write(f"Stage 1 (Deteksi panel) : mean {s1s['mean']:.2f} ms, "
                            f"median {s1s['median']:.2f}, std {s1s['std']:.2f}, "
                            f"min {s1s['min']:.2f}, max {s1s['max']:.2f}\n")
                    f.write(f"Stage 2 (Klasifikasi)   : mean {s2s['mean']:.2f} ms, "
                            f"median {s2s['median']:.2f}, std {s2s['std']:.2f}, "
                            f"min {s2s['min']:.2f}, max {s2s['max']:.2f}\n")
                f.write(f"Total                   : mean {tots['mean']:.2f} ms, "
                        f"median {tots['median']:.2f}, std {tots['std']:.2f}, "
                        f"min {tots['min']:.2f}, max {tots['max']:.2f}\n")
                f.write(f"FPS (rata-rata)         : {fps}\n")

            # Tampilkan ke panel hasil
            self.result_text.delete('1.0', 'end')
            self.log_result("=" * 40 + "\n")
            self.log_result("BENCHMARK KECEPATAN INFERENSI\n")
            self.log_result("=" * 40 + "\n\n")
            self.log_result(f"Device : {device}\n")
            self.log_result(f"Mode   : {self.testing_mode}\n")
            self.log_result(f"Iterasi: {runs} (warmup {warmup})\n\n")
            if self.testing_mode == "two_stage":
                self.log_result(f"Stage 1 (Deteksi): {s1s['mean']:.2f} ms\n")
                self.log_result(f"   median {s1s['median']:.2f} | std {s1s['std']:.2f}\n")
                self.log_result(f"   min {s1s['min']:.2f} | max {s1s['max']:.2f}\n\n")
                self.log_result(f"Stage 2 (Klasifikasi): {s2s['mean']:.2f} ms\n")
                self.log_result(f"   median {s2s['median']:.2f} | std {s2s['std']:.2f}\n")
                self.log_result(f"   min {s2s['min']:.2f} | max {s2s['max']:.2f}\n\n")
            self.log_result(f"TOTAL: {tots['mean']:.2f} ms ({fps} FPS)\n")
            self.log_result(f"   median {tots['median']:.2f} | std {tots['std']:.2f}\n")
            self.log_result(f"   min {tots['min']:.2f} | max {tots['max']:.2f}\n\n")
            self.log_result(f"Tersimpan:\n{os.path.basename(csv_path)}\n{os.path.basename(txt_path)}\n")

            self.status_var.set("Benchmark selesai!")
            Dialog.show_info(self, "Benchmark Selesai",
                             f"Device: {device}\n"
                             f"Total: {tots['mean']:.2f} ms ({fps} FPS)\n\n"
                             f"File bukti disimpan di:\n{out_dir}")
        except Exception as e:
            Dialog.show_error(self, "Benchmark", f"Gagal benchmark:\n{e}")
            self.status_var.set("Benchmark gagal!")
        finally:
            self.bench_btn.config(state='normal', text='Benchmark Kecepatan (100x)')
            # Pulihkan tombol & resume live loop kamera sesuai mode
            if self.current_mode == 'camera':
                self.test_btn.config(
                    state='normal',
                    text='Stop Deteksi' if self.run_detection else 'Mulai Deteksi',
                    bg='#dc3545' if self.run_detection else '#28a745', fg='white')
                if prev_playing and self.video_capture is not None:
                    self.is_playing = True
                    self.process_video_frame()
            else:
                self.test_btn.config(state='normal', text='Test Detection',
                                     bg='#28a745', fg='white')
    
    def test_image_detection(self):
        """Run detection on image"""
        if self.current_image is None:
            Dialog.show_warning(self, "Warning", "Pilih foto terlebih dahulu!")
            return
        
        try:
            self.status_var.set("Running detection...")
            self.test_btn.config(state='disabled', text='Processing...',
                               bg='#6c757d', fg='white')
            self.update()
            
            # Clear results
            self.result_text.delete('1.0', 'end')
            
            if self.testing_mode == "single":
                # Single model prediction
                result = ModelUtils.predict(self.model, self.current_image_path)
                
                if not result['success']:
                    Dialog.show_error(self, "Error", f"Detection failed:\n{result['error']}")
                    self.test_btn.config(state='normal', text='Test Detection',
                                       bg='#28a745', fg='white')
                    return
                
                # Display annotated image
                self.display_image(result['annotated_image'])
                
                # Display results
                self.display_detection_results(result['predictions'])
            
            else:  # two_stage
                # Two-stage prediction
                result = self.run_two_stage_prediction(self.current_image)
                
                if not result['success']:
                    Dialog.show_error(self, "Error", f"Detection failed:\n{result.get('error', 'Unknown error')}")
                    self.test_btn.config(state='normal', text='Test Detection',
                                       bg='#28a745', fg='white')
                    return
                
                # Display annotated image
                self.display_image(result['annotated_image'])
                
                # Display two-stage results
                self.display_two_stage_results(result)
            
            self.status_var.set("Detection completed!")
            self.test_btn.config(state='normal', text='Test Detection',
                               bg='#28a745', fg='white')
            
        except Exception as e:
            Dialog.show_error(self, "Error", f"Error during detection:\n{str(e)}")
            self.status_var.set("Detection failed!")
            self.test_btn.config(state='normal', text='Test Detection',
                               bg='#28a745', fg='white')
    
    def run_two_stage_prediction(self, image):
        """Run two-stage prediction (detection + classification)"""
        result = {
            'success': True,
            'detections': [],  # Support multiple panels
            'annotated_image': image.copy()
        }
        
        try:
            import cv2
            
            # Stage 1: Panel Detection
            detection_results = self.detection_model(image, conf=0.7, verbose=False)
            detection_result = detection_results[0]
            
            boxes = detection_result.boxes
            
            if len(boxes) == 0:
                result['detections'] = []
                # Draw "No panel detected" on image
                cv2.putText(result['annotated_image'], 'No panel detected', 
                           (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
                return result
            
            # Process ALL detected panels
            for idx, box in enumerate(boxes):
                bbox = box.xyxy[0].cpu().numpy()
                conf = box.conf[0].item()
                
                x1, y1, x2, y2 = map(int, bbox)
                
                detection_info = {
                    'panel_id': idx + 1,
                    'bbox': [x1, y1, x2, y2],
                    'confidence': conf,
                    'stage2': None
                }
                
                # Draw bounding box with thicker line (BLUE like YOLO default)
                cv2.rectangle(result['annotated_image'], (x1, y1), (x2, y2), (255, 0, 0), 4)
                
                # Draw panel label at TOP with background box
                label = f'Panel {idx+1}: {conf*100:.0f}%'
                font = cv2.FONT_HERSHEY_SIMPLEX
                font_scale = 1.8  # Increased from 1.5
                thickness = 4  # Increased from 3
                
                # Get text size
                (text_width, text_height), baseline = cv2.getTextSize(label, font, font_scale, thickness)
                
                # Draw background rectangle for text (at top) - BLUE
                cv2.rectangle(result['annotated_image'], 
                            (x1, y1 - text_height - 20), 
                            (x1 + text_width + 10, y1),
                            (255, 0, 0), -1)  # Filled rectangle (BLUE)
                
                # Draw text on top of background (WHITE TEXT)
                cv2.putText(result['annotated_image'], label, 
                           (x1 + 5, y1 - 10), font, font_scale, (255, 255, 255), thickness)
                
                # Stage 2: Dirt Classification
                # Crop panel region
                panel_crop = image[y1:y2, x1:x2]
                
                if panel_crop.size == 0:
                    detection_info['stage2'] = {'error': 'Invalid crop region'}
                    result['detections'].append(detection_info)
                    continue
                
                # Run classification
                classification_results = self.classification_model(panel_crop, conf=0.7, verbose=False)
                classification_result = classification_results[0]
                
                # Parse classification results
                probs = classification_result.probs
                top_class_idx = probs.top1
                top_class_name = classification_result.names[top_class_idx]
                top_confidence = probs.top1conf.item()
                
                # Get top 3 predictions
                top3 = []
                top3_indices = probs.top5[:3] if len(probs.top5) >= 3 else probs.top5
                for top_idx in top3_indices:
                    class_name = classification_result.names[top_idx]
                    confidence = probs.data[top_idx].item()
                    top3.append({
                        'class': class_name,
                        'confidence': confidence
                    })
                
                # Calculate dirt percentage
                class_percentages = {
                    'bersih': 5,
                    'kotor_ringan': 20,
                    'kotor_sedang': 45,
                    'kotor_berat': 75
                }
                dirt_percentage = class_percentages.get(top_class_name, 50) * top_confidence
                
                # Calculate weighted score (hybrid formula)
                weighted_score = self.calculate_weighted_score(top_class_name, top_confidence)
                
                # Determine cleaning strategy
                cleaning_strategy = self.get_cleaning_strategy(weighted_score)
                
                detection_info['stage2'] = {
                    'class': top_class_name,
                    'confidence': top_confidence,
                    'dirt_percentage': dirt_percentage,
                    'weighted_score': weighted_score,
                    'cleaning_strategy': cleaning_strategy,
                    'top3': top3
                }
                
                # Draw classification result at BOTTOM with background
                # ALL BLUE background (no color-coding)
                color = (255, 0, 0)  # BLUE for all
                
                # Prepare classification texts
                texts = [
                    f'Class: {top_class_name}',
                    f'Dirt: {dirt_percentage:.1f}%',
                    f'Score: {weighted_score:.1f}',
                    f'Conf: {top_confidence*100:.0f}%'
                ]
                
                font_scale = 1.6  # Increased from 1.3
                thickness = 4  # Increased from 3
                line_spacing = 45  # Increased from 38
                
                # Calculate total height needed for background box
                max_text_width = 0
                total_height = 0
                for text in texts:
                    (tw, th), _ = cv2.getTextSize(text, font, font_scale, thickness)
                    max_text_width = max(max_text_width, tw)
                    total_height += th
                
                # Add spacing between lines (not after each line)
                total_height += line_spacing * (len(texts) - 1)
                
                # Draw background rectangle for classification (at bottom) - BLUE
                bg_y1 = y2 + 10
                bg_y2 = bg_y1 + total_height + 20
                cv2.rectangle(result['annotated_image'], 
                            (x1, bg_y1), 
                            (x1 + max_text_width + 20, bg_y2),
                            color, -1)  # Filled rectangle (BLUE)
                
                # Draw classification texts on background (WHITE TEXT)
                text_y = bg_y1 + 35  # Adjusted for larger font
                for text in texts:
                    cv2.putText(result['annotated_image'], text, 
                               (x1 + 10, text_y), font, font_scale, (255, 255, 255), thickness)
                    text_y += line_spacing
                
                result['detections'].append(detection_info)
            
        except Exception as e:
            result['success'] = False
            result['error'] = str(e)
        
        return result
    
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
    
    def display_two_stage_results(self, result):
        """Display two-stage detection results"""
        self.result_text.delete('1.0', 'end')
        self.log_result("="*40 + "\n")
        self.log_result("TWO-STAGE DETECTION RESULTS\n")
        self.log_result("="*40 + "\n\n")
        
        if not result.get('detections') or len(result['detections']) == 0:
            self.log_result("✗ No panel detected\n")
            return
        
        # Display results for each detected panel
        for detection in result['detections']:
            panel_id = detection['panel_id']
            bbox = detection['bbox']
            conf = detection['confidence']
            
            self.log_result(f"PANEL {panel_id}\n")
            self.log_result("-"*40 + "\n")
            
            # Stage 1 results
            self.log_result("STAGE 1: PANEL DETECTION\n")
            self.log_result(f"  ✓ Panel detected\n")
            self.log_result(f"  Location: [{bbox[0]}, {bbox[1]}, {bbox[2]}, {bbox[3]}]\n")
            self.log_result(f"  Confidence: {conf*100:.2f}%\n\n")
            
            # Stage 2 results
            self.log_result("STAGE 2: DIRT CLASSIFICATION\n")
            
            if detection.get('stage2'):
                if 'error' in detection['stage2']:
                    self.log_result(f"  ✗ Error: {detection['stage2']['error']}\n")
                else:
                    stage2 = detection['stage2']
                    self.log_result(f"  Class: {stage2['class']}\n")
                    self.log_result(f"  Dirt Level: {stage2['dirt_percentage']:.1f}%\n")
                    self.log_result(f"  Confidence: {stage2['confidence']*100:.2f}%\n")
                    self.log_result(f"  Weighted Score: {stage2['weighted_score']:.2f}\n")
                    self.log_result(f"  Cleaning Strategy: {stage2['cleaning_strategy']}\n\n")
                    
                    self.log_result("  Top 3 Predictions:\n")
                    for i, pred in enumerate(stage2['top3'], 1):
                        self.log_result(f"    {i}. {pred['class']}: {pred['confidence']*100:.2f}%\n")
                    
                    # Decision based on weighted score
                    self.log_result("\n")
                    weighted_score = stage2['weighted_score']
                    if weighted_score >= 70:
                        self.log_result(f"  DECISION: Cleaning needed! ⚠\n")
                        self.log_result(f"  Weighted score ({weighted_score:.2f}) exceeds threshold (70)\n")
                        self.log_result(f"  Strategy: {stage2['cleaning_strategy']}\n")
                    else:
                        self.log_result(f"  DECISION: Panel is clean ✓\n")
                        self.log_result(f"  Weighted score ({weighted_score:.2f}) below threshold (70)\n")
            
            self.log_result("\n")
        
        self.log_result("="*40 + "\n")
        self.log_result(f"Total panels detected: {len(result['detections'])}\n")
    
    def test_video_detection(self):
        """Run detection on video"""
        if self.current_video_path is None:
            Dialog.show_warning(self, "Warning", "Pilih video terlebih dahulu!")
            return
        
        if not self.is_playing:
            self.is_playing = True
            self.run_detection = True
            self.test_btn.config(text='Stop Video', bg='#dc3545')
            self.video_capture = cv2.VideoCapture(self.current_video_path)
            self.process_video_frame()
        else:
            self.is_playing = False
            self.run_detection = False
            self.test_btn.config(text='Play Video', bg='#28a745')
            self.stop_video()
    
    def test_camera_detection(self):
        """Toggle overlay deteksi pada feed kamera live (feed sudah jalan sejak Buka Kamera)."""
        if self.video_capture is None:
            Dialog.show_warning(self, "Warning", "Buka kamera terlebih dahulu!")
            return
        
        if not self.run_detection:
            # Mulai deteksi — perlu model (validasi sudah dilakukan di test_detection)
            self.run_detection = True
            self.test_btn.config(text='Stop Deteksi', bg='#dc3545')
            if not self.is_playing:
                self.is_playing = True
                self.process_video_frame()
        else:
            # Hentikan deteksi; live preview tetap jalan
            self.run_detection = False
            self.test_btn.config(text='Mulai Deteksi', bg='#28a745')
    
    def process_video_frame(self):
        """Process video/camera frame — selalu tampilkan live; deteksi hanya bila run_detection."""
        if not self.is_playing or self.video_capture is None:
            return
        
        ret, frame = self.video_capture.read()
        
        if not ret:
            # Video/stream berakhir
            self.is_playing = False
            self.run_detection = False
            self.test_btn.config(text='Play Video' if self.current_mode == 'video' else 'Mulai Deteksi',
                               bg='#28a745')
            if self.current_mode == 'video':
                self.stop_video()
            return
        
        try:
            if self.run_detection:
                if (self.testing_mode == 'two_stage'
                        and self.detection_model is not None
                        and self.classification_model is not None):
                    # Two-stage: deteksi panel + klasifikasi
                    res = self.run_two_stage_prediction(frame)
                    self.display_image(res.get('annotated_image', frame))
                elif self.model is not None:
                    # Single model
                    results = self.model(frame, verbose=False)
                    result = results[0]
                    self.display_image(result.plot())
                    if hasattr(result, 'probs') and result.probs is not None:
                        self.display_detection_results(self.parse_classification_result(result))
                else:
                    # Tidak ada model → tampilkan live tanpa deteksi
                    self.display_image(frame)
            else:
                # Live preview tanpa deteksi
                self.display_image(frame)
        except Exception as e:
            print(f"Error processing frame: {e}")
            self.display_image(frame)
        
        # Schedule next frame
        if self.is_playing:
            self.after(30, self.process_video_frame)  # ~30 FPS
    
    def parse_classification_result(self, result):
        """Parse classification result"""
        probs = result.probs
        top_class = probs.top1
        confidence = probs.top1conf.item()
        class_name = result.names[top_class]
        
        predictions = {
            'type': 'classification',
            'class': class_name,
            'confidence': confidence,
            'top3': []
        }
        
        # Top 3 predictions
        top3_indices = probs.top5[:3]
        for idx in top3_indices:
            name = result.names[idx]
            conf = probs.data[idx].item()
            predictions['top3'].append({'class': name, 'confidence': conf})
        
        return predictions
    
    def display_detection_results(self, predictions):
        """Display detection results"""
        self.result_text.delete('1.0', 'end')
        self.log_result("="*40 + "\n")
        self.log_result("HASIL DETEKSI\n")
        self.log_result("="*40 + "\n\n")
        
        if predictions['type'] == 'classification':
            # Classification results
            self.log_result(f"Klasifikasi: {predictions['class']}\n")
            self.log_result(f"Confidence: {predictions['confidence']*100:.2f}%\n\n")
            
            self.log_result("Top 3 Predictions:\n")
            for pred in predictions['top3']:
                self.log_result(f"  {pred['class']}: {pred['confidence']*100:.2f}%\n")
        
        elif predictions['type'] == 'detection':
            # Detection results
            self.log_result(f"Jumlah deteksi: {predictions['count']}\n\n")
            
            if predictions['count'] > 0:
                for i, det in enumerate(predictions['detections']):
                    self.log_result(f"Deteksi {i+1}:\n")
                    self.log_result(f"  Class: {det['class']}\n")
                    self.log_result(f"  Confidence: {det['confidence']*100:.2f}%\n")
                    bbox = det['bbox']
                    self.log_result(f"  BBox: [{bbox[0]:.1f}, {bbox[1]:.1f}, {bbox[2]:.1f}, {bbox[3]:.1f}]\n\n")
            else:
                self.log_result("Tidak ada objek terdeteksi.\n\n")
                self.log_result("Kemungkinan penyebab:\n")
                self.log_result("- Model belum di-train dengan cukup data\n")
                self.log_result("- Confidence threshold terlalu tinggi\n")
                self.log_result("- Objek tidak sesuai dengan training data\n\n")
                self.log_result("Saran:\n")
                self.log_result("- Train model dengan minimal 100+ gambar\n")
                self.log_result("- Pastikan gambar test mirip dengan training data\n")
    
    def log_result(self, text):
        """Log result to text widget"""
        self.result_text.insert('end', text)
        self.result_text.see('end')
