"""
Dataset Page - Halaman Manajemen Dataset

Halaman GUI untuk mengelola dataset training:
- Browse gambar per kategori dan split (train/val)
- Tambah gambar baru dari file explorer
- Pindah gambar antar kategori
- Hapus gambar
- Auto-crop panel menggunakan model deteksi
- Mendukung dataset classification dan detection

Author: Muhammad Ridho Assidiqi
Institution: Universitas Gadjah Mada
"""

import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageTk
from pathlib import Path

from components.button import Button
from components.dialog import Dialog
from components.image_viewer import ImageViewer
from components.detection_labeler import DetectionLabeler
from utils.dataset_utils import DatasetUtils
from utils.crop_dataset import show_crop_dialog


class DatasetPage(tk.Frame):
    """Dataset Manager Page"""
    
    def __init__(self, parent, app):
        super().__init__(parent, bg='#f5f5f5')
        
        self.app = app
        
        # Dataset type: 'classification' or 'detection'
        self.dataset_type = 'classification'
        
        # Initialize dataset utils for both types
        self.classification_utils = DatasetUtils(Path(__file__).parent.parent / "dataset" / "classification")
        self.detection_utils = DatasetUtils(Path(__file__).parent.parent / "dataset" / "detection" / "images")
        self.dataset_utils = self.classification_utils  # Default
        
        # State
        self.current_split = "train"
        self.current_category = "bersih"
        self.current_page = 1
        self.images_per_page = 12
        self.selected_images = []
        self.last_selected_index = None
        self.image_list = []
        self.gallery_images = []
        self.click_timer = None  # For handling double-click
        self.preview_mode = False  # Preview mode flag
        self.preview_image = None  # Current preview image path
        
        # Image cache for faster loading
        self.image_cache = {}  # Cache thumbnails
        self.cache_size_limit = 100  # Maximum cached images
        
        # UI References
        self.split_buttons = {}
        self.category_buttons = {}
        self.btn_move = None
        self.btn_delete = None
        self.gallery_frame = None
        self.stats_text = None
        self.category_label = None
        self.page_label = None
        self.status_var = None
        
        self.setup_ui()
        self.load_images()
    
    def setup_ui(self):
        """Setup UI"""
        # Main container
        main = tk.Frame(self, bg='#f5f5f5')
        main.pack(fill='both', expand=True, padx=30, pady=25)
        
        # Left panel with scrollbar
        self.setup_left_panel(main)
        
        # Right panel - Gallery
        self.setup_right_panel(main)
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = tk.Label(self, textvariable=self.status_var,
                            bg='#003d7a', fg='white', anchor='w',
                            font=('Segoe UI', 9), padx=15, pady=8)
        status_bar.pack(fill='x', side='bottom')
    
    def setup_left_panel(self, parent):
        """Setup left panel with scrollbar"""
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
        
        # Content
        self.setup_left_content(left_panel)
        
        # Initial update after a short delay to ensure proper sizing
        self.after(100, update_scrollbar)
    
    def setup_left_content(self, parent):
        """Setup left panel content"""
        # Dataset Type Selection
        tk.Label(parent, text="DATASET TYPE", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        type_frame = tk.Frame(parent, bg='#f5f5f5')
        type_frame.pack(fill='x', pady=(0, 20))
        
        self.type_buttons = {}
        for idx, (dtype, label) in enumerate([('classification', 'Classification'), ('detection', 'Detection')]):
            btn = Button(type_frame, text=label, 
                        style='outline',
                        command=lambda d=dtype: self.select_dataset_type(d))
            btn.config(width=10, bd=1, relief='solid', 
                      highlightbackground='#003d7a', highlightcolor='#003d7a', 
                      highlightthickness=1,
                      activebackground='#e6f2ff', activeforeground='#003d7a')
            btn.pack(side='left', padx=(0, 5) if idx == 0 else 0)
            self.type_buttons[dtype] = btn
        
        # Set initial active type style
        self.type_buttons['classification'].config(bg='#003d7a', fg='white',
                                          activebackground='#002a5c', activeforeground='white')
        
        # Dataset Split
        tk.Label(parent, text="DATASET SPLIT", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        split_frame = tk.Frame(parent, bg='#f5f5f5')
        split_frame.pack(fill='x', pady=(0, 20))
        
        for idx, split in enumerate(["train", "val"]):
            btn = Button(split_frame, text=split.upper(), 
                        style='outline',
                        command=lambda s=split: self.select_split(s))
            btn.config(width=10, bd=1, relief='solid', 
                      highlightbackground='#003d7a', highlightcolor='#003d7a', 
                      highlightthickness=1,
                      activebackground='#e6f2ff', activeforeground='#003d7a')
            btn.pack(side='left', padx=(0, 5) if idx == 0 else 0)
            self.split_buttons[split] = btn
        
        # Set initial active split style
        self.split_buttons['train'].config(bg='#003d7a', fg='white',
                                          activebackground='#002a5c', activeforeground='white')
        
        # Category (only for classification)
        self.category_section = tk.Frame(parent, bg='#f5f5f5')
        self.category_section.pack(fill='x')
        
        self.category_label_widget = tk.Label(self.category_section, text="KATEGORI", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a')
        self.category_label_widget.pack(anchor='w', pady=(0, 10))
        
        self.category_buttons_frame = tk.Frame(self.category_section, bg='#f5f5f5')
        self.category_buttons_frame.pack(fill='x')
        
        for cat in self.dataset_utils.categories:
            btn = Button(self.category_buttons_frame, text=cat.replace('_', ' ').title(),
                        style='outline',
                        command=lambda c=cat: self.select_category(c))
            btn.config(bd=1, relief='solid', 
                      highlightbackground='#003d7a', highlightcolor='#003d7a', 
                      highlightthickness=1,
                      activebackground='#e6f2ff', activeforeground='#003d7a')
            btn.pack(fill='x', pady=(0, 5))
            self.category_buttons[cat] = btn
        
        # Set initial active category style
        self.category_buttons[self.current_category].config(bg='#003d7a', fg='white',
                                                            activebackground='#002a5c', activeforeground='white')
        
        # Actions
        self.actions_section = tk.Frame(parent, bg='#f5f5f5')
        self.actions_section.pack(fill='x', pady=(20, 0))
        
        tk.Label(self.actions_section, text="ACTIONS", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        action_container = tk.Frame(self.actions_section, bg='#f5f5f5')
        action_container.pack(fill='x', pady=(0, 20))
        
        Button(action_container, text="Tambah Gambar", style='success',
              command=self.add_images).pack(fill='x', pady=(0, 5))
        
        # Auto-crop button (only for classification)
        self.btn_auto_crop = Button(action_container, text="Auto-Crop dengan Model Detection",
                                    style='primary', command=self.show_crop_dialog)
        # Pack it initially for classification
        if self.dataset_type == 'classification':
            self.btn_auto_crop.pack(fill='x', pady=(0, 5))
        
        self.btn_move = Button(action_container, text="Pindah ke Kategori Lain",
                              style='warning', command=self.move_images)
        self.btn_delete = Button(action_container, text="Hapus Gambar",
                                style='danger', command=self.delete_images)
        
        # Statistics
        tk.Label(parent, text="STATISTIK", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(20, 10))
        
        stats_frame = tk.Frame(parent, bg='white', bd=0, highlightthickness=1,
                              highlightbackground='#003d7a')
        stats_frame.pack(fill='x')
        
        self.stats_text = tk.Text(stats_frame, height=8, font=('Consolas', 9),
                                 bg='white', fg='#333', bd=0, padx=10, pady=10,
                                 wrap='word')
        self.stats_text.pack(fill='x')
        
        self.update_stats()
    
    def setup_right_panel(self, parent):
        """Setup right panel - Gallery"""
        right_panel = tk.Frame(parent, bg='#f5f5f5')
        right_panel.pack(side='right', fill='both', expand=True)
        
        # Category label
        self.category_label = tk.Label(right_panel, text="BERSIH - TRAIN",
                                      font=('Segoe UI', 11, 'bold'),
                                      bg='#f5f5f5', fg='#003d7a')
        self.category_label.pack(anchor='w', pady=(0, 10))
        
        # Gallery container
        self.gallery_container = tk.Frame(right_panel, bg='white', bd=0,
                                     highlightthickness=1, highlightbackground='#003d7a')
        self.gallery_container.pack(fill='both', expand=True)
        
        # Canvas for scrolling
        self.gallery_canvas = tk.Canvas(self.gallery_container, bg='white', bd=0, highlightthickness=0)
        self.gallery_scrollbar = tk.Scrollbar(self.gallery_container, orient='vertical', command=self.gallery_canvas.yview)
        
        self.gallery_canvas.pack(side='left', fill='both', expand=True)
        
        self.gallery_frame = tk.Frame(self.gallery_canvas, bg='white')
        
        def update_gallery_scrollbar(event=None):
            # Update scroll region
            self.gallery_canvas.update_idletasks()
            self.gallery_canvas.configure(scrollregion=self.gallery_canvas.bbox('all'))
            
            # Get actual heights
            canvas_height = self.gallery_canvas.winfo_height()
            content_height = self.gallery_frame.winfo_reqheight()
            
            # Check if scrollbar is needed
            if content_height > canvas_height and canvas_height > 1:
                # Show scrollbar
                if not self.gallery_scrollbar.winfo_ismapped():
                    self.gallery_scrollbar.pack(side='right', fill='y', before=self.gallery_canvas)
            else:
                # Hide scrollbar
                if self.gallery_scrollbar.winfo_ismapped():
                    self.gallery_scrollbar.pack_forget()
                    self.gallery_canvas.yview_moveto(0)
        
        # Store update function for external calls
        self.update_gallery_scrollbar = update_gallery_scrollbar
        
        self.gallery_frame.bind('<Configure>', update_gallery_scrollbar)
        self.gallery_canvas.bind('<Configure>', lambda e: self.on_gallery_resize(e, update_gallery_scrollbar))
        
        # Bind to main window resize
        self.bind('<Configure>', lambda e: self.after_idle(update_gallery_scrollbar))
        
        self.gallery_canvas_window = self.gallery_canvas.create_window((0, 0), window=self.gallery_frame, anchor='nw')
        self.gallery_canvas.configure(yscrollcommand=self.gallery_scrollbar.set)
        
        # Mouse wheel scrolling with enter/leave events
        self.gallery_mousewheel_bound = False
        
        def on_gallery_mousewheel(event):
            if self.gallery_scrollbar.winfo_ismapped():
                self.gallery_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def on_gallery_enter(event):
            if not self.gallery_mousewheel_bound:
                self.bind_all("<MouseWheel>", on_gallery_mousewheel)
                self.gallery_mousewheel_bound = True
        
        def on_gallery_leave(event):
            if self.gallery_mousewheel_bound:
                self.unbind_all("<MouseWheel>")
                self.gallery_mousewheel_bound = False
        
        self.gallery_container.bind("<Enter>", on_gallery_enter)
        self.gallery_container.bind("<Leave>", on_gallery_leave)

        # Pagination
        self.pagination_frame = tk.Frame(right_panel, bg='#f5f5f5')
        self.pagination_frame.pack(fill='x', pady=(10, 0))

        prev_btn = Button(self.pagination_frame, text="◀ Prev Page", style='primary',
                         command=self.prev_page)
        prev_btn.config(activebackground='#003d7a', activeforeground='white')
        prev_btn.pack(side='left')

        self.page_label = tk.Label(self.pagination_frame, text="Page 1 / 1",
                                   font=('Segoe UI', 11, 'bold'),
                                   bg='#f5f5f5', fg='#003d7a')
        self.page_label.pack(side='left', expand=True)

        next_btn = Button(self.pagination_frame, text="Next Page ▶", style='primary',
                         command=self.next_page)
        next_btn.config(activebackground='#003d7a', activeforeground='white')
        next_btn.pack(side='right')

    def on_gallery_resize(self, event, update_scrollbar_func):
        """Handle gallery canvas resize"""
        # Update canvas window width to match canvas width
        if event.width > 1:
            self.gallery_canvas.itemconfig(self.gallery_canvas_window, width=event.width)
        update_scrollbar_func()
    
    def select_dataset_type(self, dtype):
        """Handle dataset type selection"""
        # Close preview if in preview mode
        if self.preview_mode:
            self.close_preview()
        
        self.dataset_type = dtype
        
        # Switch dataset utils
        if dtype == 'classification':
            self.dataset_utils = self.classification_utils
            # Show category section
            self.category_section.pack(fill='x', before=self.actions_section)
        else:  # detection
            self.dataset_utils = self.detection_utils
            # Hide category section
            self.category_section.pack_forget()
        
        # Reset state
        self.current_page = 1
        self.selected_images = []
        self.last_selected_index = None
        
        # Update button styles
        for d, btn in self.type_buttons.items():
            if d == dtype:
                btn.config(bg='#003d7a', fg='white', font=('Segoe UI', 10), 
                          bd=1, relief='solid', highlightbackground='#003d7a', 
                          highlightcolor='#003d7a', highlightthickness=1,
                          activebackground='#002a5c', activeforeground='white')
            else:
                btn.config(bg='white', fg='#003d7a', font=('Segoe UI', 10), 
                          bd=1, relief='solid', highlightbackground='#003d7a', 
                          highlightcolor='#003d7a', highlightthickness=1,
                          activebackground='#e6f2ff', activeforeground='#003d7a')
        
        self.load_images()
        self.update_action_buttons()
        
        # Update scrollbar after content change
        if hasattr(self, 'update_left_scrollbar'):
            self.after(50, self.update_left_scrollbar)
    
    def select_split(self, split):
        """Handle split selection"""
        # Close preview if in preview mode
        if self.preview_mode:
            self.close_preview()
        
        self.current_split = split
        self.current_page = 1
        self.selected_images = []
        self.last_selected_index = None
        
        # Update button styles - maintain consistent size with border
        for s, btn in self.split_buttons.items():
            if s == split:
                btn.config(bg='#003d7a', fg='white', font=('Segoe UI', 10), 
                          bd=1, relief='solid', highlightbackground='#003d7a', 
                          highlightcolor='#003d7a', highlightthickness=1,
                          activebackground='#002a5c', activeforeground='white')
            else:
                btn.config(bg='white', fg='#003d7a', font=('Segoe UI', 10), 
                          bd=1, relief='solid', highlightbackground='#003d7a', 
                          highlightcolor='#003d7a', highlightthickness=1,
                          activebackground='#e6f2ff', activeforeground='#003d7a')
        
        self.load_images()
        self.update_action_buttons()
        
        # Update scrollbar after content change
        if hasattr(self, 'update_left_scrollbar'):
            self.after(50, self.update_left_scrollbar)
    
    def select_category(self, category):
        """Handle category selection"""
        # Close preview if in preview mode
        if self.preview_mode:
            self.close_preview()
        
        self.current_category = category
        self.current_page = 1
        self.selected_images = []
        self.last_selected_index = None
        
        # Update button styles - maintain consistent size with border
        for cat, btn in self.category_buttons.items():
            if cat == category:
                btn.config(bg='#003d7a', fg='white', font=('Segoe UI', 10), 
                          bd=1, relief='solid', highlightbackground='#003d7a', 
                          highlightcolor='#003d7a', highlightthickness=1,
                          activebackground='#002a5c', activeforeground='white')
            else:
                btn.config(bg='white', fg='#003d7a', font=('Segoe UI', 10), 
                          bd=1, relief='solid', highlightbackground='#003d7a', 
                          highlightcolor='#003d7a', highlightthickness=1,
                          activebackground='#e6f2ff', activeforeground='#003d7a')
        
        self.load_images()
        self.update_action_buttons()
        
        # Update scrollbar after content change
        if hasattr(self, 'update_left_scrollbar'):
            self.after(50, self.update_left_scrollbar)
    
    def load_images(self):
        """Load images for current split and category"""
        if self.dataset_type == 'classification':
            self.image_list = self.dataset_utils.get_images(self.current_split, self.current_category)
        else:  # detection
            # For detection, no category - just get all images in split
            self.image_list = self.dataset_utils.get_images(self.current_split, None)
            # Gambar yang BELUM dilabel ditaruh di depan agar mudah dikerjakan
            # (urutan alfabetis dalam tiap grup dipertahankan karena sort stabil)
            self.image_list = sorted(
                self.image_list,
                key=lambda p: 1 if self._is_labeled(p) else 0
            )
        
        self.update_gallery()
        self.update_stats()

    def _is_labeled(self, img_path):
        """Cek apakah gambar deteksi sudah punya file label .txt"""
        labels_dir = img_path.parent.parent.parent / "labels" / self.current_split
        return (labels_dir / (img_path.stem + ".txt")).exists()
    
    def update_gallery(self):
        """Update gallery display"""
        # Clear gallery
        for widget in self.gallery_frame.winfo_children():
            widget.destroy()

        self.gallery_images = []

        # Update category label based on dataset type
        if self.dataset_type == 'classification':
            self.category_label.config(
                text=f"{self.current_category.upper().replace('_', ' ')} - {self.current_split.upper()}"
            )
        else:  # detection
            self.category_label.config(
                text=f"PANEL DETECTION - {self.current_split.upper()}"
            )

        if not self.image_list:
            # Leave gallery empty when no images
            self.page_label.config(text="Page 0 / 0")
            self.status_var.set("No images")
            # Update scrollbar
            if hasattr(self, 'update_gallery_scrollbar'):
                self.after(50, self.update_gallery_scrollbar)
            return

        # Calculate pagination
        total_pages = (len(self.image_list) - 1) // self.images_per_page + 1
        if self.current_page > total_pages:
            self.current_page = total_pages

        start_idx = (self.current_page - 1) * self.images_per_page
        end_idx = min(start_idx + self.images_per_page, len(self.image_list))

        # Calculate number of columns based on available width
        self.gallery_frame.update_idletasks()
        available_width = self.gallery_canvas.winfo_width()
        if available_width <= 1:
            available_width = 800  # Default width

        card_width = 220  # Card size
        padding = 10  # Padding between cards
        min_columns = 3
        max_columns = 6

        # Calculate optimal columns
        columns = max(min_columns, min(max_columns, (available_width - 20) // (card_width + padding * 2)))

        # Create grid with dynamic columns
        row = 0
        col = 0
        for i in range(start_idx, end_idx):
            img_path = self.image_list[i]
            is_selected = (img_path in self.selected_images)

            # Create card
            self.create_image_card(img_path, i, is_selected, row, col)

            col += 1
            if col >= columns:
                col = 0
                row += 1

        # Configure grid weights for all columns
        for i in range(columns):
            self.gallery_frame.grid_columnconfigure(i, weight=1, uniform="col")

        self.page_label.config(text=f"Page {self.current_page} / {total_pages}")

        # Update status
        if self.selected_images:
            self.status_var.set(
                f"Showing {start_idx + 1}-{end_idx} of {len(self.image_list)} images | "
                f"{len(self.selected_images)} selected"
            )
        else:
            self.status_var.set(f"Showing {start_idx + 1}-{end_idx} of {len(self.image_list)} images")

        # Update scrollbar after gallery content change
        if hasattr(self, 'update_gallery_scrollbar'):
            self.after(50, self.update_gallery_scrollbar)
    
    def load_thumbnail(self, img_path, img_width, img_height):
        """Load and cache thumbnail with optimization"""
        # Create cache key
        cache_key = f"{img_path}_{img_width}x{img_height}"
        
        # Check cache first
        if cache_key in self.image_cache:
            return self.image_cache[cache_key]
        
        try:
            # Load image
            img = Image.open(img_path)
            
            # Calculate crop to fill area while maintaining aspect ratio (like CSS object-fit: cover)
            img_aspect = img.width / img.height
            target_aspect = img_width / img_height
            
            if img_aspect > target_aspect:
                # Image is wider - crop width
                new_height = img.height
                new_width = int(new_height * target_aspect)
                left = (img.width - new_width) // 2
                img = img.crop((left, 0, left + new_width, new_height))
            else:
                # Image is taller - crop height
                new_width = img.width
                new_height = int(new_width / target_aspect)
                top = (img.height - new_height) // 2
                img = img.crop((0, top, new_width, top + new_height))
            
            # Resize to exact dimensions - use BILINEAR for faster loading (LANCZOS is slower but higher quality)
            img = img.resize((img_width, img_height), Image.Resampling.BILINEAR)
            img_tk = ImageTk.PhotoImage(img)
            
            # Cache the thumbnail
            self.image_cache[cache_key] = img_tk
            
            # Limit cache size
            if len(self.image_cache) > self.cache_size_limit:
                # Remove oldest entries (FIFO)
                oldest_key = next(iter(self.image_cache))
                del self.image_cache[oldest_key]
            
            return img_tk
            
        except Exception as e:
            print(f"Error loading thumbnail: {e}")
            return None
    
    def create_image_card(self, img_path, index, is_selected, row, col):
        """Create image card with checkbox"""
        # Card size (square)
        card_size = 220
        padding_x = 5  # Padding left and right
        filename_height = 30  # Space for filename at bottom
        img_width = card_size - (padding_x * 2) - 2  # 208px (5px left + 5px right + 2px for border)
        img_height = card_size - filename_height  # 190px (no top/bottom padding, just filename space)
        
        # Check if image has label (for detection mode)
        has_label = False
        if self.dataset_type == 'detection':
            has_label = self._is_labeled(img_path)
        
        # Frame with fixed size
        img_frame = tk.Frame(self.gallery_frame, 
                           bg='#f4b41a' if is_selected else '#f0f0f0', 
                           bd=1, relief='solid', highlightthickness=0, cursor='hand2',
                           width=card_size, height=card_size)
        img_frame.grid(row=row, column=col, padx=10, pady=10)
        img_frame.grid_propagate(False)  # Prevent frame from resizing
        
        # Bind click
        img_frame.bind('<Button-1>', lambda e: self.on_single_click(e, img_path, index))
        img_frame.bind('<Double-Button-1>', lambda e: self.on_double_click(e, img_path))
        
        # Load thumbnail with caching
        img_tk = self.load_thumbnail(img_path, img_width, img_height)
        
        if img_tk:
            self.gallery_images.append(img_tk)
            
            # Image label - positioned with equal padding from all sides (left, top, right)
            img_label = tk.Label(img_frame, image=img_tk, 
                               bg='#f4b41a' if is_selected else '#f0f0f0', cursor='hand2')
            img_label.place(x=3, y=3)  # Equal padding on left and top
            img_label.bind('<Button-1>', lambda e: self.on_single_click(e, img_path, index))
            img_label.bind('<Double-Button-1>', lambda e: self.on_double_click(e, img_path))
            
            # Label indicator badge (for detection mode)
            if self.dataset_type == 'detection' and has_label:
                badge = tk.Label(img_frame, text="✓", 
                               bg='#28a745', fg='white',
                               font=('Segoe UI', 12, 'bold'),
                               width=2, height=1)
                badge.place(x=card_size-30, y=5)
                badge.bind('<Button-1>', lambda e: self.on_single_click(e, img_path, index))
                badge.bind('<Double-Button-1>', lambda e: self.on_double_click(e, img_path))
            
            # Filename at bottom
            name_label = tk.Label(img_frame, 
                                 text=img_path.name[:20] + '...' if len(img_path.name) > 20 else img_path.name,
                                 bg='#f4b41a' if is_selected else '#f0f0f0', 
                                 fg='white' if is_selected else '#333',
                                 font=('Segoe UI', 8, 'normal'),
                                 cursor='hand2')
            name_label.place(x=card_size//2, y=card_size-15, anchor='center')
            name_label.bind('<Button-1>', lambda e: self.on_single_click(e, img_path, index))
            name_label.bind('<Double-Button-1>', lambda e: self.on_double_click(e, img_path))
        else:
            tk.Label(img_frame, text="Error loading", bg='#f0f0f0', fg='red').pack()
    
    def on_single_click(self, event, img_path, index):
        """Handle single click with delay to detect double-click"""
        if self.click_timer:
            # Cancel pending single-click if exists
            self.after_cancel(self.click_timer)
            self.click_timer = None
        else:
            # Schedule single-click action after delay
            self.click_timer = self.after(250, lambda: self.execute_single_click(event, img_path, index))
    
    def on_double_click(self, event, img_path):
        """Handle double click"""
        # Cancel pending single-click
        if self.click_timer:
            self.after_cancel(self.click_timer)
            self.click_timer = None
        
        # For detection mode, open labeling tool
        if self.dataset_type == 'detection':
            self.open_detection_labeling_component(img_path)
        else:
            # For classification, open image viewer
            self.open_image_viewer(img_path)
    
    def open_detection_labeling_component(self, img_path):
        """Open detection labeling using component"""
        # Hide gallery
        self.gallery_canvas.pack_forget()
        self.gallery_scrollbar.pack_forget()
        self.pagination_frame.pack_forget()
        
        # Update label
        self.category_label.config(text=f"Labeling: {img_path.name}")
        
        # Store current image path for status message
        self.current_labeling_image = img_path
        
        # Create labeler component
        self.labeler = DetectionLabeler(
            self.gallery_container,
            img_path,
            self.current_split,
            on_close_callback=self.close_detection_labeling_component
        )
        self.labeler.pack(fill='both', expand=True)
    
    def close_detection_labeling_component(self):
        """Close detection labeling component"""
        # Check if label was saved
        if hasattr(self, 'current_labeling_image'):
            labels_dir = self.current_labeling_image.parent.parent.parent / "labels" / self.current_split
            label_file = labels_dir / (self.current_labeling_image.stem + ".txt")
            
            if label_file.exists():
                # Count boxes
                try:
                    with open(label_file, 'r') as f:
                        box_count = len(f.readlines())
                    self.status_var.set(f"Label disimpan: {self.current_labeling_image.name} ({box_count} boxes)")
                except:
                    self.status_var.set(f"Label disimpan: {self.current_labeling_image.name}")
            
            del self.current_labeling_image
        
        # Destroy labeler
        if hasattr(self, 'labeler'):
            self.labeler.destroy()
            del self.labeler
        
        # Restore gallery
        self.gallery_canvas.pack(side='left', fill='both', expand=True)
        self.gallery_scrollbar.pack(side='right', fill='y')
        self.pagination_frame.pack(fill='x', pady=(10, 0))
        
        # Reload gallery to show updated badge
        self.update_gallery()
    
    def execute_single_click(self, event, img_path, index):
        """Execute single click action (toggle selection)"""
        self.click_timer = None
        self.toggle_selection(event, img_path, index)
    
    def toggle_selection(self, event, img_path, index):
        """Toggle image selection with Shift+Click support"""
        if event.state & 0x0001:  # Shift key
            if self.last_selected_index is not None and self.selected_images:
                start = min(self.last_selected_index, index)
                end = max(self.last_selected_index, index)
                for i in range(start, end + 1):
                    if i < len(self.image_list):
                        path = self.image_list[i]
                        if path not in self.selected_images:
                            self.selected_images.append(path)
            else:
                if img_path not in self.selected_images:
                    self.selected_images.append(img_path)
                self.last_selected_index = index
        else:
            if img_path in self.selected_images:
                self.selected_images.remove(img_path)
                if not self.selected_images:
                    self.last_selected_index = None
            else:
                self.selected_images.append(img_path)
                self.last_selected_index = index
        
        self.update_action_buttons()
        self.update_gallery()
    
    def open_image_viewer(self, img_path):
        """Open image in preview mode in gallery area"""
        self.preview_mode = True
        self.preview_image = img_path
        self.show_preview()
    
    def show_preview(self):
        """Show image preview in gallery area"""
        # Hide gallery canvas and scrollbar
        self.gallery_canvas.pack_forget()
        self.gallery_scrollbar.pack_forget()

        # Update category label to show filename
        self.category_label.config(text=self.preview_image.name)

        # Hide pagination
        self.pagination_frame.pack_forget()
        
        # Toolbar - directly in gallery container
        self.preview_toolbar = tk.Frame(self.gallery_container, bg='white', height=40)
        self.preview_toolbar.pack(fill='x', padx=10, pady=5)
        self.preview_toolbar.pack_propagate(False)
        
        btn_back = Button(self.preview_toolbar, text="Back to Gallery", style='outline',
                         command=self.close_preview)
        btn_back.config(width=15, bd=1, relief='solid', padx=5, pady=3,
                       highlightbackground='#003d7a', highlightcolor='#003d7a',
                       highlightthickness=1,
                       activebackground='#e6f2ff', activeforeground='#003d7a')
        btn_back.pack(side='left')
        
        # Zoom controls
        zoom_frame = tk.Frame(self.preview_toolbar, bg='white')
        zoom_frame.pack(side='right')
        
        self.preview_zoom_level = 1.0
        self.preview_rotation = 0
        
        btn_zoom_out = Button(zoom_frame, text="−", style='outline',
                             command=self.preview_zoom_out)
        btn_zoom_out.config(width=2, bd=1, relief='solid', padx=5, pady=3,
                           highlightbackground='#003d7a', highlightcolor='#003d7a',
                           highlightthickness=1,
                           activebackground='#e6f2ff', activeforeground='#003d7a')
        btn_zoom_out.pack(side='left', padx=2)
        
        self.preview_zoom_label = tk.Label(zoom_frame, text="100%", 
                                           font=('Segoe UI', 9),
                                           bg='white', fg='#003d7a', width=5)
        self.preview_zoom_label.pack(side='left', padx=5)
        
        btn_zoom_in = Button(zoom_frame, text="+", style='outline',
                            command=self.preview_zoom_in)
        btn_zoom_in.config(width=2, bd=1, relief='solid', padx=5, pady=3,
                          highlightbackground='#003d7a', highlightcolor='#003d7a',
                          highlightthickness=1,
                          activebackground='#e6f2ff', activeforeground='#003d7a')
        btn_zoom_in.pack(side='left', padx=2)
        
        btn_fit = Button(zoom_frame, text="Fit", style='outline',
                        command=self.preview_fit)
        btn_fit.config(width=3, bd=1, relief='solid', padx=5, pady=3,
                      highlightbackground='#003d7a', highlightcolor='#003d7a',
                      highlightthickness=1,
                      activebackground='#e6f2ff', activeforeground='#003d7a')
        btn_fit.pack(side='left', padx=(5, 2))
        
        btn_rotate = Button(zoom_frame, text="↻", style='outline',
                           command=self.preview_rotate)
        btn_rotate.config(width=2, bd=1, relief='solid', padx=5, pady=3,
                         highlightbackground='#003d7a', highlightcolor='#003d7a',
                         highlightthickness=1,
                         activebackground='#e6f2ff', activeforeground='#003d7a')
        btn_rotate.pack(side='left', padx=2)
        
        # Canvas for image - fill all remaining space in gallery_container
        self.preview_canvas = tk.Canvas(self.gallery_container, bg='white', 
                                       highlightthickness=0)
        self.preview_canvas.pack(fill='both', expand=True)
        
        # Bind pan events
        self.preview_pan_start_x = 0
        self.preview_pan_start_y = 0
        self.preview_is_panning = False
        
        self.preview_canvas.bind('<ButtonPress-1>', self.preview_start_pan)
        self.preview_canvas.bind('<B1-Motion>', self.preview_do_pan)
        self.preview_canvas.bind('<ButtonRelease-1>', self.preview_end_pan)
        self.preview_canvas.bind('<MouseWheel>', self.preview_mousewheel)
        
        # Load and display image
        self.preview_original_image = Image.open(self.preview_image)
        self.preview_canvas_image_id = None
        
        # Auto fit after canvas is rendered
        self.after(100, self.preview_fit)
        
        # Bind pan events
        self.preview_pan_start_x = 0
        self.preview_pan_start_y = 0
        self.preview_is_panning = False
        
        self.preview_canvas.bind('<ButtonPress-1>', self.preview_start_pan)
        self.preview_canvas.bind('<B1-Motion>', self.preview_do_pan)
        self.preview_canvas.bind('<ButtonRelease-1>', self.preview_end_pan)
        self.preview_canvas.bind('<MouseWheel>', self.preview_mousewheel)
        
        # Load and display image
        self.preview_original_image = Image.open(self.preview_image)
        self.preview_canvas_image_id = None
        
        # Auto fit after canvas is rendered
        self.after(100, self.preview_fit)
        
        # Bind pan events
        self.preview_pan_start_x = 0
        self.preview_pan_start_y = 0
        self.preview_is_panning = False
        
        self.preview_canvas.bind('<ButtonPress-1>', self.preview_start_pan)
        self.preview_canvas.bind('<B1-Motion>', self.preview_do_pan)
        self.preview_canvas.bind('<ButtonRelease-1>', self.preview_end_pan)
        self.preview_canvas.bind('<MouseWheel>', self.preview_mousewheel)
        
        # Load and display image
        self.preview_original_image = Image.open(self.preview_image)
        self.preview_canvas_image_id = None
        
        # Auto fit after canvas is rendered
        self.after(100, self.preview_fit)
        
        # Bind pan events
        self.preview_pan_start_x = 0
        self.preview_pan_start_y = 0
        self.preview_is_panning = False
        
        self.preview_canvas.bind('<ButtonPress-1>', self.preview_start_pan)
        self.preview_canvas.bind('<B1-Motion>', self.preview_do_pan)
        self.preview_canvas.bind('<ButtonRelease-1>', self.preview_end_pan)
        self.preview_canvas.bind('<MouseWheel>', self.preview_mousewheel)
        
        # Load and display image
        self.preview_original_image = Image.open(self.preview_image)
        self.preview_canvas_image_id = None
        
        # Auto fit after canvas is rendered
        self.after(100, self.preview_fit)
        self.preview_canvas.bind('<ButtonRelease-1>', self.preview_end_pan)
        self.preview_canvas.bind('<MouseWheel>', self.preview_mousewheel)
        
        # Load and display image
        self.preview_original_image = Image.open(self.preview_image)
        self.preview_canvas_image_id = None
        
        # Auto fit after canvas is rendered
        self.after(100, self.preview_fit)
    
    def preview_display_image(self):
        """Display preview image"""
        # Apply rotation
        if self.preview_rotation != 0:
            rotated = self.preview_original_image.rotate(self.preview_rotation, expand=True)
        else:
            rotated = self.preview_original_image
        
        # Calculate new size
        new_width = int(rotated.width * self.preview_zoom_level)
        new_height = int(rotated.height * self.preview_zoom_level)
        
        # Resize image
        resized = rotated.resize((new_width, new_height), Image.Resampling.LANCZOS)
        self.preview_photo = ImageTk.PhotoImage(resized)
        
        # Get canvas center
        canvas_width = self.preview_canvas.winfo_width()
        canvas_height = self.preview_canvas.winfo_height()
        
        # Clear canvas
        self.preview_canvas.delete('all')
        
        # Display image at center
        x = canvas_width // 2
        y = canvas_height // 2
        self.preview_canvas_image_id = self.preview_canvas.create_image(
            x, y, image=self.preview_photo)
        
        # Update zoom label
        self.preview_zoom_label.config(text=f"{int(self.preview_zoom_level * 100)}%")
    
    def preview_zoom_in(self):
        """Zoom in preview"""
        if self.preview_zoom_level < 5.0:
            self.preview_zoom_level = min(self.preview_zoom_level + 0.1, 5.0)
            self.preview_display_image()
    
    def preview_zoom_out(self):
        """Zoom out preview"""
        if self.preview_zoom_level > 0.1:
            self.preview_zoom_level = max(self.preview_zoom_level - 0.1, 0.1)
            self.preview_display_image()
    
    def preview_fit(self):
        """Fit preview to canvas"""
        self.update_idletasks()
        canvas_width = self.preview_canvas.winfo_width()
        canvas_height = self.preview_canvas.winfo_height()
        
        if canvas_width <= 1 or canvas_height <= 1:
            canvas_width = 800
            canvas_height = 500
        
        # Apply rotation for size calculation
        if self.preview_rotation % 180 != 0:
            img_width = self.preview_original_image.height
            img_height = self.preview_original_image.width
        else:
            img_width = self.preview_original_image.width
            img_height = self.preview_original_image.height
        
        # Calculate zoom to fit
        zoom_w = canvas_width / img_width
        zoom_h = canvas_height / img_height
        self.preview_zoom_level = min(zoom_w, zoom_h) * 0.9
        
        self.preview_display_image()
    
    def preview_rotate(self):
        """Rotate preview image"""
        self.preview_rotation = (self.preview_rotation + 90) % 360
        self.preview_display_image()
    
    def preview_mousewheel(self, event):
        """Handle mouse wheel for zoom"""
        if event.delta > 0:
            self.preview_zoom_in()
        else:
            self.preview_zoom_out()
    
    def preview_start_pan(self, event):
        """Start panning preview"""
        self.preview_is_panning = True
        self.preview_pan_start_x = event.x
        self.preview_pan_start_y = event.y
        self.preview_canvas.config(cursor='fleur')
    
    def preview_do_pan(self, event):
        """Pan preview image"""
        if self.preview_is_panning and self.preview_canvas_image_id:
            dx = event.x - self.preview_pan_start_x
            dy = event.y - self.preview_pan_start_y
            self.preview_canvas.move(self.preview_canvas_image_id, dx, dy)
            self.preview_pan_start_x = event.x
            self.preview_pan_start_y = event.y
    
    def preview_end_pan(self, event):
        """End panning preview"""
        self.preview_is_panning = False
        self.preview_canvas.config(cursor='arrow')
    
    def close_preview(self):
        """Close preview and return to gallery"""
        self.preview_mode = False
        self.preview_image = None
        
        # Destroy only preview widgets
        if hasattr(self, 'preview_toolbar') and self.preview_toolbar.winfo_exists():
            self.preview_toolbar.destroy()
        if hasattr(self, 'preview_canvas') and self.preview_canvas.winfo_exists():
            self.preview_canvas.destroy()
        
        # Restore gallery canvas and scrollbar
        self.gallery_canvas.pack(side='left', fill='both', expand=True)
        self.gallery_scrollbar.pack(side='right', fill='y')

        # Show pagination
        self.pagination_frame.pack(fill='x', pady=(10, 0))
        
        # Reload gallery
        self.update_gallery()
    
    def update_action_buttons(self):
        """Show/hide action buttons"""
        # Auto-crop button only for classification dataset - always show when in classification mode
        if self.dataset_type == 'classification':
            if not self.btn_auto_crop.winfo_ismapped():
                self.btn_auto_crop.pack(fill='x', pady=(0, 5))
        else:
            self.btn_auto_crop.pack_forget()
        
        if self.selected_images:
            # Only show move button for classification dataset
            if self.dataset_type == 'classification':
                if not self.btn_move.winfo_ismapped():
                    self.btn_move.pack(fill='x', pady=(0, 5))
            else:
                self.btn_move.pack_forget()
            
            if not self.btn_delete.winfo_ismapped():
                self.btn_delete.pack(fill='x', pady=(0, 5))
        else:
            self.btn_move.pack_forget()
            self.btn_delete.pack_forget()
        
        # Update scrollbar after button visibility change
        if hasattr(self, 'update_left_scrollbar'):
            self.after(50, self.update_left_scrollbar)
    
    def show_crop_dialog(self):
        """Show auto-crop dialog"""
        show_crop_dialog(self, self.classification_utils)

    def prev_page(self):
        """Previous page"""
        if self.current_page > 1:
            self.current_page -= 1
            self.selected_images = []
            self.last_selected_index = None
            self.update_action_buttons()
            self.update_gallery()

    def next_page(self):
        """Next page"""
        total_pages = (len(self.image_list) - 1) // self.images_per_page + 1
        if self.current_page < total_pages:
            self.current_page += 1
            self.selected_images = []
            self.last_selected_index = None
            self.update_action_buttons()
            self.update_gallery()

    def add_images(self):
        """Add images to dataset"""
        files = filedialog.askopenfilenames(
            title="Pilih Gambar",
            filetypes=[("Image files", "*.jpg *.jpeg *.png"), ("All files", "*.*")]
        )
        
        if files:
            if self.dataset_type == 'classification':
                count = self.dataset_utils.add_images(files, self.current_split, self.current_category)
                self.status_var.set(f"{count} gambar berhasil ditambahkan ke {self.current_category}")
            else:  # detection
                count = self.dataset_utils.add_images(files, self.current_split, None)
                self.status_var.set(f"{count} gambar berhasil ditambahkan ke {self.current_split}")
            
            self.load_images()
            self.selected_images = []
            self.last_selected_index = None
            self.update_action_buttons()
    
    def move_images(self):
        """Move selected images to another category"""
        if not self.selected_images:
            Dialog.show_warning(self, "Warning", "Pilih gambar terlebih dahulu")
            return
        
        # Only for classification dataset
        if self.dataset_type != 'classification':
            Dialog.show_info(self, "Info", "Move kategori hanya tersedia untuk classification dataset")
            return
        
        # Show category selection dialog
        self.show_move_dialog()
    
    def show_move_dialog(self):
        """Show dialog for moving images"""
        dialog = tk.Toplevel(self)
        dialog.title("Pindah ke Kategori")
        dialog.geometry("350x380")
        dialog.configure(bg='#f5f5f5')
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()
        
        # Center
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (350 // 2)
        y = (dialog.winfo_screenheight() // 2) - (380 // 2)
        dialog.geometry(f"350x380+{x}+{y}")
        
        # Header
        header = tk.Frame(dialog, bg='#003d7a', height=50)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(header, text="Pindah Gambar", font=('Segoe UI', 14, 'bold'),
                bg='#003d7a', fg='white').pack(expand=True)
        
        # Content
        content = tk.Frame(dialog, bg='#f5f5f5')
        content.pack(fill='both', expand=True, padx=20, pady=20)
        
        tk.Label(content, text=f"{len(self.selected_images)} gambar dipilih", 
                font=('Segoe UI', 9), bg='#f5f5f5', fg='#666').pack(anchor='w', pady=(0, 15))
        
        tk.Label(content, text="Pilih kategori tujuan:", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        # Store selected category
        selected_cat = tk.StringVar(value="")
        category_buttons = {}
        
        # Create buttons for each category
        for cat in self.dataset_utils.categories:
            if cat != self.current_category:
                btn = Button(content, text=cat.replace('_', ' ').title(),
                            style='outline',
                            command=lambda c=cat: select_category(c))
                btn.config(bd=1, relief='solid', 
                          highlightbackground='#003d7a', highlightcolor='#003d7a', 
                          highlightthickness=1,
                          activebackground='#e6f2ff', activeforeground='#003d7a')
                btn.pack(fill='x', pady=(0, 5))
                category_buttons[cat] = btn
        
        def select_category(cat):
            """Select category and update button styles"""
            selected_cat.set(cat)
            # Update button styles
            for c, btn in category_buttons.items():
                if c == cat:
                    btn.config(bg='#003d7a', fg='white', font=('Segoe UI', 10),
                              activebackground='#002a5c', activeforeground='white')
                else:
                    btn.config(bg='white', fg='#003d7a', font=('Segoe UI', 10),
                              activebackground='#e6f2ff', activeforeground='#003d7a')
        
        def do_move():
            if not selected_cat.get():
                Dialog.show_warning(dialog, "Warning", "Pilih kategori tujuan terlebih dahulu")
                return
            
            count = self.dataset_utils.move_images(
                self.selected_images, 
                self.current_split, self.current_category,
                self.current_split, selected_cat.get()
            )
            dialog.destroy()
            self.selected_images = []
            self.last_selected_index = None
            self.load_images()
            self.update_action_buttons()
            # Update status bar instead of showing dialog
            self.status_var.set(f"{count} gambar berhasil dipindah ke {selected_cat.get()}")
        
        # Bottom buttons frame - fixed at bottom
        btn_container = tk.Frame(dialog, bg='#f5f5f5')
        btn_container.pack(side='bottom', fill='x', padx=20, pady=(0, 20))
        
        btn_frame = tk.Frame(btn_container, bg='#f5f5f5')
        btn_frame.pack()
        
        Button(btn_frame, text="Batal", style='secondary',
              command=dialog.destroy).pack(side='left', padx=5)
        Button(btn_frame, text="Pindahkan", style='primary',
              command=do_move).pack(side='left', padx=5)
    
    def delete_images(self):
        """Delete selected images"""
        if not self.selected_images:
            Dialog.show_warning(self, "Warning", "Pilih gambar terlebih dahulu")
            return
        
        count = len(self.selected_images)
        if Dialog.show_confirm(self, "Konfirmasi Hapus", f"Hapus {count} gambar yang dipilih?"):
            deleted = self.dataset_utils.delete_images(self.selected_images)
            self.selected_images = []
            self.last_selected_index = None
            self.load_images()
            self.update_action_buttons()
            self.status_var.set(f"{deleted} images deleted successfully")
    
    def update_stats(self):
        """Update statistics display"""
        self.stats_text.delete('1.0', 'end')
        stats_text = self.dataset_utils.format_statistics()
        self.stats_text.insert('end', stats_text)
