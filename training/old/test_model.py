"""
Model Tester - GUI untuk test YOLO model
Jalankan di laptop/PC sebelum deploy ke Raspberry Pi
"""

import tkinter as tk
from tkinter import filedialog, ttk
from PIL import Image, ImageTk
import cv2
import numpy as np
from pathlib import Path
import os

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False

class ModelTester:
    def __init__(self, root):
        self.root = root
        self.root.title("Solar Panel Model Tester - UGM")
        self.root.geometry("1200x700")
        self.root.configure(bg='#f5f5f5')
        
        self.model = None
        self.current_image = None
        self.current_image_path = None
        self.logo_image = None
        self.logo_label = None  # Keep label reference too!
        
        self.setup_ui()
        
        # Load logo AFTER UI is setup
        self.root.after(100, self.load_logo)
        
    def setup_ui(self):
        # Header with logo
        self.header = tk.Frame(self.root, bg='#003d7a', height=100)
        self.header.pack(fill='x')
        self.header.pack_propagate(False)
        
        # Configure grid
        self.header.grid_columnconfigure(0, weight=0)  # Logo column
        self.header.grid_columnconfigure(1, weight=1)  # Title column
        self.header.grid_columnconfigure(2, weight=0)  # Menu column
        self.header.grid_rowconfigure(0, weight=1)
        
        # Placeholder for logo (will be loaded later)
        self.logo_label = tk.Label(self.header, bg='#003d7a', bd=0)
        self.logo_label.grid(row=0, column=0, padx=(40, 20), pady=15, sticky='w')
        
        # Title and subtitle frame
        title_frame = tk.Frame(self.header, bg='#003d7a')
        title_frame.grid(row=0, column=1, sticky='w', pady=15, padx=(0, 40))
        
        # Menu button
        menu_btn = tk.Button(self.header, text="☰ Menu", command=self.show_menu,
                            bg='#f4b41a', fg='#003d7a', font=('Segoe UI', 10, 'bold'),
                            cursor='hand2', bd=0, padx=15, pady=8)
        menu_btn.grid(row=0, column=2, padx=(0, 40), sticky='e')
        
        title = tk.Label(title_frame, text="Solar Panel Model Tester", 
                        font=('Segoe UI', 18, 'bold'), 
                        bg='#003d7a', fg='white')
        title.pack(anchor='w')
        
        subtitle = tk.Label(title_frame, text="Muhammad Ridho Assidiqi - 22/505759/SV/21913", 
                           font=('Segoe UI', 10), 
                           bg='#003d7a', fg='#f4b41a')
        subtitle.pack(anchor='w')
        
        # Yellow border
        border = tk.Frame(self.root, bg='#f4b41a', height=3)
        border.pack(fill='x')
        
        # Main container
        main = tk.Frame(self.root, bg='#f5f5f5')
        main.pack(fill='both', expand=True, padx=30, pady=25)
        
        # Left panel - Controls (flat design, no card)
        left_panel = tk.Frame(main, bg='#f5f5f5', width=320)
        left_panel.pack(side='left', fill='y', padx=(0, 20))
        left_panel.pack_propagate(False)
        
        # Model section
        tk.Label(left_panel, text="MODEL", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        model_info_frame = tk.Frame(left_panel, bg='white', bd=0, highlightthickness=1,
                                    highlightbackground='#003d7a')
        model_info_frame.pack(fill='x', pady=(0, 10))
        
        self.model_path_var = tk.StringVar(value="Belum dipilih")
        tk.Label(model_info_frame, textvariable=self.model_path_var, 
                bg='white', wraplength=280, font=('Segoe UI', 9),
                padx=10, pady=10).pack(fill='x')
        
        btn_load_model = tk.Button(left_panel, text="Pilih Model (.pt/.onnx)", 
                 command=self.load_model, bg='#003d7a', fg='white',
                 font=('Segoe UI', 10), cursor='hand2', bd=0,
                 activebackground='#002a5c', activeforeground='white',
                 padx=15, pady=10)
        btn_load_model.pack(fill='x', pady=(0, 20))
        
        # Image section
        tk.Label(left_panel, text="IMAGE", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        btn_load_image = tk.Button(left_panel, text="Pilih Foto Panel Surya", 
                 command=self.load_image, bg='#003d7a', fg='white',
                 font=('Segoe UI', 10), cursor='hand2', bd=0,
                 activebackground='#002a5c', activeforeground='white',
                 padx=15, pady=10)
        btn_load_image.pack(fill='x', pady=(0, 10))
        
        btn_test = tk.Button(left_panel, text="Test Detection", 
                 command=self.test_detection, bg='#28a745', fg='white',
                 font=('Segoe UI', 11, 'bold'), cursor='hand2', bd=0,
                 activebackground='#218838', activeforeground='white',
                 padx=15, pady=12)
        btn_test.pack(fill='x', pady=(0, 20))
        
        # Results section
        tk.Label(left_panel, text="HASIL DETEKSI", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        result_frame = tk.Frame(left_panel, bg='white', bd=0, highlightthickness=1,
                               highlightbackground='#003d7a')
        result_frame.pack(fill='both', expand=True)
        
        self.result_text = tk.Text(result_frame, font=('Consolas', 9), 
                                  bg='white', fg='#333', bd=0,
                                  padx=10, pady=10, wrap='word')
        self.result_text.pack(fill='both', expand=True)
        
        # Right panel - Image display (flat, no card)
        right_panel = tk.Frame(main, bg='#f5f5f5')
        right_panel.pack(side='right', fill='both', expand=True)
        
        tk.Label(right_panel, text="PREVIEW", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        canvas_frame = tk.Frame(right_panel, bg='#000000', bd=0, 
                               highlightthickness=2, highlightbackground='#003d7a')
        canvas_frame.pack(fill='both', expand=True)
        
        self.canvas = tk.Canvas(canvas_frame, bg='#000000', bd=0, highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = tk.Label(self.root, textvariable=self.status_var, 
                            bg='#003d7a', fg='white', anchor='w', 
                            font=('Segoe UI', 9), padx=15, pady=8)
        status_bar.pack(fill='x', side='bottom')
        
    def load_model(self):
        if not YOLO_AVAILABLE:
            self.show_error("Ultralytics tidak terinstall!\nJalankan: pip install ultralytics")
            return
            
        file_path = filedialog.askopenfilename(
            title="Pilih Model",
            filetypes=[("Model files", "*.pt *.onnx"), ("All files", "*.*")],
            initialdir="runs"
        )
        
        if file_path:
            try:
                self.model = YOLO(file_path)
                model_name = Path(file_path).name
                self.model_path_var.set(f"✓ {model_name}")
                self.status_var.set(f"Model loaded: {model_name}")
                self.log_result(f"Model loaded: {file_path}\n")
            except Exception as e:
                self.show_error(f"Error loading model:\n{str(e)}")
    
    def load_image(self):
        file_path = filedialog.askopenfilename(
            title="Pilih Foto Panel Surya",
            filetypes=[("Image files", "*.jpg *.jpeg *.png"), ("All files", "*.*")],
            initialdir="dataset"
        )
        
        if file_path:
            try:
                self.current_image_path = file_path
                self.current_image = cv2.imread(file_path)
                self.display_image(self.current_image)
                self.status_var.set(f"Image loaded: {Path(file_path).name}")
                self.log_result(f"\nImage loaded: {file_path}\n")
            except Exception as e:
                self.show_error(f"Error loading image:\n{str(e)}")
    
    def display_image(self, img):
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
        if self.model is None:
            self.show_error("Pilih model terlebih dahulu!")
            return
        
        if self.current_image is None:
            self.show_error("Pilih foto terlebih dahulu!")
            return
        
        try:
            self.status_var.set("Running detection...")
            self.root.update()
            
            self.result_text.delete('1.0', 'end')
            
            results = self.model(self.current_image, verbose=False)
            result = results[0]
            
            img_result = result.plot()
            self.display_image(img_result)
            
            self.log_result("="*40 + "\n")
            self.log_result("HASIL DETEKSI\n")
            self.log_result("="*40 + "\n\n")
            
            if hasattr(result, 'probs'):
                probs = result.probs
                top_class = probs.top1
                confidence = probs.top1conf.item()
                class_name = result.names[top_class]
                
                self.log_result(f"Klasifikasi: {class_name}\n")
                self.log_result(f"Confidence: {confidence*100:.2f}%\n\n")
                
                self.log_result("Top 3 Predictions:\n")
                top3_indices = probs.top5[:3]
                for idx in top3_indices:
                    name = result.names[idx]
                    conf = probs.data[idx].item()
                    self.log_result(f"  {name}: {conf*100:.2f}%\n")
                
            elif hasattr(result, 'boxes'):
                boxes = result.boxes
                num_detections = len(boxes)
                
                self.log_result(f"Jumlah deteksi: {num_detections}\n\n")
                
                if num_detections > 0:
                    for i, box in enumerate(boxes):
                        cls = int(box.cls[0])
                        conf = float(box.conf[0])
                        class_name = result.names[cls]
                        
                        self.log_result(f"Deteksi {i+1}:\n")
                        self.log_result(f"  Class: {class_name}\n")
                        self.log_result(f"  Confidence: {conf*100:.2f}%\n")
                        self.log_result(f"  BBox: {box.xyxy[0].tolist()}\n\n")
            
            self.status_var.set("Detection completed!")
            
        except Exception as e:
            self.show_error(f"Error during detection:\n{str(e)}")
            self.status_var.set("Detection failed!")
    
    def log_result(self, text):
        self.result_text.insert('end', text)
        self.result_text.see('end')
    
    def show_error(self, message):
        error_window = tk.Toplevel(self.root)
        error_window.title("Error")
        error_window.geometry("400x180")
        error_window.configure(bg='#f5f5f5')
        error_window.resizable(False, False)
        
        header = tk.Frame(error_window, bg='#dc3545', height=50)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(header, text="Error", font=('Segoe UI', 14, 'bold'),
                bg='#dc3545', fg='white').pack(expand=True)
        
        msg_frame = tk.Frame(error_window, bg='#f5f5f5')
        msg_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        tk.Label(msg_frame, text=message, font=('Segoe UI', 10),
                bg='#f5f5f5', wraplength=350, justify='left').pack()
        
        tk.Button(error_window, text="OK", command=error_window.destroy,
                 bg='#003d7a', fg='white', font=('Segoe UI', 10),
                 cursor='hand2', bd=0, padx=30, pady=8,
                 activebackground='#002a5c', activeforeground='white').pack(pady=(0, 15))
    
    def load_logo(self):
        """Load logo after UI is fully initialized"""
        script_dir = Path(__file__).parent
        logo_path = script_dir / "assets" / "logo-ugm.png"
        
        if logo_path.exists():
            try:
                logo_img = Image.open(logo_path)
                # Keep aspect ratio
                logo_img.thumbnail((60, 60), Image.Resampling.LANCZOS)
                self.logo_image = ImageTk.PhotoImage(logo_img)
                
                # Update the existing label
                self.logo_label.configure(image=self.logo_image, width=0, height=0)
                self.logo_label.image = self.logo_image  # Keep reference!
                print("Logo displayed successfully")
            except Exception as e:
                print(f"Error loading logo: {e}")
                import traceback
                traceback.print_exc()
        else:
            print(f"Logo not found at: {logo_path.absolute()}")
    
    def show_menu(self):
        menu = tk.Menu(self.root, tearoff=0, bg='white', fg='#003d7a',
                      activebackground='#003d7a', activeforeground='white')
        menu.add_command(label="Model Tester", command=lambda: None)
        menu.add_command(label="Dataset Manager", command=self.open_dataset_manager)
        menu.add_separator()
        menu.add_command(label="Close", command=self.root.quit)
        
        # Show menu at button position
        menu.post(self.root.winfo_pointerx(), self.root.winfo_pointery())
    
    def open_dataset_manager(self):
        import subprocess
        import sys
        script_dir = Path(__file__).parent
        dataset_manager_path = script_dir / "dataset_manager.py"
        subprocess.Popen([sys.executable, str(dataset_manager_path)])

def main():
    root = tk.Tk()
    app = ModelTester(root)
    root.mainloop()

if __name__ == "__main__":
    main()
