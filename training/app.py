"""
Main Application - Solar Panel Training Tool

Aplikasi GUI (Tkinter) untuk training model YOLO11 deteksi kotoran panel surya.
Terdiri dari 4 halaman:
1. Dataset Manager: Kelola dataset gambar (classification & detection)
2. Training: Konfigurasi dan jalankan training model
3. Tester: Test model dengan gambar, video, atau kamera
4. Analytics: Visualisasi hasil training (loss, accuracy, mAP)

Mendukung:
- Single-stage: Klasifikasi kotoran langsung
- Two-stage: Deteksi panel → Klasifikasi kotoran

Author: Muhammad Ridho Assidiqi
Institution: Universitas Gadjah Mada
"""

import warnings
# Suppress FutureWarning from PyTorch
warnings.filterwarnings('ignore', category=FutureWarning, module='ultralytics')

import tkinter as tk
from tkinter import messagebox
import sys
import os
from pathlib import Path

from components.header import Header
from components.button import Button
from components.dialog import Dialog


def check_and_offer_gpu_restart():
    """Check GPU availability and display info (no auto-restart)"""
    print("=" * 60)
    print("GPU STATUS CHECK")
    print("=" * 60)
    try:
        import torch
        
        # If CUDA is available, we're good
        if torch.cuda.is_available():
            print("✓ GPU (CUDA) detected and ready!")
            print(f"  Device: {torch.cuda.get_device_name(0)}")
            print(f"  Memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
            print("=" * 60)
            return True
        else:
            print("⚠ Running in CPU mode (no CUDA detected)")
            print("  Note: Training will be slower in CPU mode")
            print("=" * 60)
            return False
        
    except ImportError as e:
        print(f"⚠ PyTorch not installed: {e}")
        print("=" * 60)
        return False
    except Exception as e:
        print(f"⚠ Error during GPU check: {e}")
        print("=" * 60)
        return False


def check_and_restart_with_gpu():
    """DISABLED - run_app.bat sudah handle pemilihan Python venv311.
    Fungsi ini sengaja dikosongkan untuk mencegah spawn multiple window."""
    pass


# Auto-switch DISABLED - run_app.bat sudah handle venv311 selection


class TrainingApp:
    """Main application with tab navigation"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Solar Panel Training Tool - Muhammad Ridho Assidiqi")
        self.root.geometry("1400x800")
        self.root.configure(bg='#f5f5f5')
        
        self.current_page = None
        self.pages = {}
        
        self.setup_ui()
        self.show_page('dataset')
    
    def setup_ui(self):
        """Setup main UI structure"""
        # Header (shared across all pages)
        self.header = Header(self.root, title="Solar Panel Training Tool", 
                           on_tab_click=self.show_page)
        self.header.pack(fill='x')
        
        # Yellow border
        tk.Frame(self.root, bg='#f4b41a', height=3).pack(fill='x')
        
        # Content container (pages will be loaded here)
        self.content = tk.Frame(self.root, bg='#f5f5f5')
        self.content.pack(fill='both', expand=True)
    
    def show_page(self, page_name):
        """Show specific page"""
        # Hide current page
        if self.current_page:
            self.current_page.pack_forget()
        
        # Load page if not exists
        if page_name not in self.pages:
            if page_name == 'dataset':
                from pages.dataset_page import DatasetPage
                self.pages[page_name] = DatasetPage(self.content, self)
            elif page_name == 'training':
                from pages.training_page import TrainingPage
                self.pages[page_name] = TrainingPage(self.content, self)
            elif page_name == 'tester':
                from pages.tester_page import TesterPage
                self.pages[page_name] = TesterPage(self.content, self)
            elif page_name == 'analytics':
                from pages.analytics_page import AnalyticsPage
                self.pages[page_name] = AnalyticsPage(self.content, self)
        
        # Show page
        self.current_page = self.pages[page_name]
        self.current_page.pack(fill='both', expand=True)


def main():
    print("Starting application...")
    
    # Just check GPU status (no restart dialog)
    # run_app.bat already handles venv311 selection
    try:
        check_and_offer_gpu_restart()
    except Exception as e:
        print(f"GPU check error (ignoring): {e}")
    
    print("Creating UI...")
    root = tk.Tk()
    app = TrainingApp(root)
    print("UI created, starting mainloop...")
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")
