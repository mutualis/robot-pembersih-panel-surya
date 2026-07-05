"""
Dataset Manager - GUI untuk manage dataset training
Fitur: Browse, add, move, delete images per kategori
"""

import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageTk
import shutil
from pathlib import Path
import os

class DatasetManager:
    def __init__(self, root):
        self.root = root
        self.root.title("Dataset Manager - UGM")
        self.root.geometry("1400x800")
        self.root.configure(bg='#f5f5f5')
        
        # Use absolute path relative to script location
        script_dir = Path(__file__).parent
        self.dataset_path = script_dir / "dataset"
        self.categories = ["bersih", "kotor_ringan", "kotor_sedang", "kotor_berat"]
        self.current_category = "bersih"
        self.current_split = "train"
        self.image_list = []
        self.current_page = 1
        self.images_per_page = 12
        self.selected_images = []  # Changed to list for multiple selection
        self.last_selected_index = None  # For shift+click range selection
        self.gallery_images = []  # Keep references
        self.gallery_frames = []  # Track frames for selection
        self.logo_image = None
        self.logo_label = None
        self.category_buttons = {}  # Track category buttons
        self.btn_move = None  # Move button reference
        self.btn_delete = None  # Delete button reference
        
        self.setup_ui()
        self.root.after(100, self.load_logo)
        self.load_images()
        
    def setup_ui(self):
        # Header
        self.header = tk.Frame(self.root, bg='#003d7a', height=100)
        self.header.pack(fill='x')
        self.header.pack_propagate(False)
        
        self.header.grid_columnconfigure(0, weight=0)
        self.header.grid_columnconfigure(1, weight=1)
        self.header.grid_columnconfigure(2, weight=0)
        self.header.grid_rowconfigure(0, weight=1)
        
        self.logo_label = tk.Label(self.header, bg='#003d7a', bd=0)
        self.logo_label.grid(row=0, column=0, padx=(40, 20), pady=15, sticky='w')
        
        title_frame = tk.Frame(self.header, bg='#003d7a')
        title_frame.grid(row=0, column=1, sticky='w', pady=15, padx=(0, 40))
        
        # Menu button
        menu_btn = tk.Button(self.header, text="☰ Menu", command=self.show_menu,
                            bg='#f4b41a', fg='#003d7a', font=('Segoe UI', 10, 'bold'),
                            cursor='hand2', bd=0, padx=15, pady=8)
        menu_btn.grid(row=0, column=2, padx=(0, 40), sticky='e')
        
        title = tk.Label(title_frame, text="Dataset Manager", 
                        font=('Segoe UI', 18, 'bold'), 
                        bg='#003d7a', fg='white')
        title.pack(anchor='w')
        
        subtitle = tk.Label(title_frame, text="Muhammad Ridho Assidiqi - 22/505759/SV/21913", 
                           font=('Segoe UI', 10), 
                           bg='#003d7a', fg='#f4b41a')
        subtitle.pack(anchor='w')
        
        border = tk.Frame(self.root, bg='#f4b41a', height=3)
        border.pack(fill='x')
        
        # Main container
        main = tk.Frame(self.root, bg='#f5f5f5')
        main.pack(fill='both', expand=True, padx=30, pady=25)
        
        # Left panel - Controls with auto scrollbar
        left_container = tk.Frame(main, bg='#f5f5f5', width=350)
        left_container.pack(side='left', fill='y', padx=(0, 20))
        left_container.pack_propagate(False)
        
        # Canvas for scrolling
        self.left_canvas = tk.Canvas(left_container, bg='#f5f5f5', bd=0, highlightthickness=0, width=330)
        self.left_scrollbar = tk.Scrollbar(left_container, orient='vertical', command=self.left_canvas.yview)
        
        left_panel = tk.Frame(self.left_canvas, bg='#f5f5f5')
        
        def update_scrollbar():
            # Update scroll region
            self.left_canvas.configure(scrollregion=self.left_canvas.bbox('all'))
            # Show/hide scrollbar based on content height
            canvas_height = self.left_canvas.winfo_height()
            content_height = left_panel.winfo_reqheight()
            if content_height > canvas_height:
                self.left_scrollbar.pack(side='right', fill='y')
            else:
                self.left_scrollbar.pack_forget()
                self.left_canvas.yview_moveto(0)  # Reset to top when scrollbar hidden
        
        def on_frame_configure(event):
            update_scrollbar()
        
        def on_canvas_configure(event):
            update_scrollbar()
        
        left_panel.bind('<Configure>', on_frame_configure)
        self.left_canvas.bind('<Configure>', on_canvas_configure)
        
        self.left_canvas.create_window((0, 0), window=left_panel, anchor='nw', width=330)
        self.left_canvas.configure(yscrollcommand=self.left_scrollbar.set)
        
        self.left_canvas.pack(side='left', fill='both', expand=True)
        
        # Store reference to left_panel for mouse wheel binding
        self.left_panel = left_panel
        
        # Enable mouse wheel scrolling
        def on_mousewheel(event):
            if self.left_scrollbar.winfo_ismapped():  # Only scroll if scrollbar is visible
                self.left_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        # Bind mouse wheel to all widgets in left panel
        def bind_mousewheel(widget):
            widget.bind("<MouseWheel>", on_mousewheel)
            for child in widget.winfo_children():
                bind_mousewheel(child)
        
        bind_mousewheel(left_panel)
        self.left_canvas.bind("<MouseWheel>", on_mousewheel)
        left_container.bind("<MouseWheel>", on_mousewheel)
        
        # Split selection
        tk.Label(left_panel, text="DATASET SPLIT", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        split_frame = tk.Frame(left_panel, bg='#f5f5f5')
        split_frame.pack(fill='x', pady=(0, 20))
        
        self.split_var = tk.StringVar(value="train")
        self.split_buttons = {}
        
        for idx, split in enumerate(["train", "val"]):
            btn = tk.Button(split_frame, text=split.upper(), 
                           command=lambda s=split: self.select_split(s),
                           bg='#003d7a' if split == "train" else 'white',
                           fg='white' if split == "train" else '#003d7a',
                           font=('Segoe UI', 10, 'bold' if split == "train" else 'normal'),
                           cursor='hand2', bd=1, relief='solid',
                           activebackground='#003d7a', activeforeground='white',
                           padx=20, pady=8, width=10)
            btn.pack(side='left', padx=(0, 5) if idx == 0 else 0)
            self.split_buttons[split] = btn
        
        # Category selection
        tk.Label(left_panel, text="KATEGORI", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 10))
        
        self.category_buttons = {}
        for cat in self.categories:
            btn = tk.Button(left_panel, text=cat.replace('_', ' ').title(),
                           command=lambda c=cat: self.select_category(c),
                           bg='white', fg='#003d7a', font=('Segoe UI', 10),
                           cursor='hand2', bd=1, relief='solid',
                           activebackground='#003d7a', activeforeground='white',
                           padx=15, pady=10, anchor='center',
                           highlightthickness=0)
            btn.pack(fill='x', pady=(0, 5))
            self.category_buttons[cat] = btn
        
        # Update active category button
        self.update_category_buttons()
        
        # Add image button
        tk.Label(left_panel, text="ACTIONS", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(20, 10))
        
        # Container for action buttons to maintain order
        self.action_container = tk.Frame(left_panel, bg='#f5f5f5')
        self.action_container.pack(fill='x', pady=(0, 20))
        
        tk.Button(self.action_container, text="Tambah Gambar",
                 command=self.add_images, bg='#28a745', fg='white',
                 font=('Segoe UI', 10, 'bold'), cursor='hand2', bd=0,
                 activebackground='#218838', activeforeground='white',
                 padx=15, pady=10).pack(fill='x', pady=(0, 5))
        
        # Move and Delete buttons (only visible when image selected)
        self.btn_move = tk.Button(self.action_container, text="Pindah ke Kategori Lain",
                                 command=self.move_image, bg='#ffc107', fg='#333',
                                 font=('Segoe UI', 10), cursor='hand2', bd=0,
                                 activebackground='#e0a800', activeforeground='#333',
                                 padx=15, pady=10)
        
        self.btn_delete = tk.Button(self.action_container, text="Hapus Gambar",
                                    command=self.delete_image, bg='#dc3545', fg='white',
                                    font=('Segoe UI', 10), cursor='hand2', bd=0,
                                    activebackground='#c82333', activeforeground='white',
                                    padx=15, pady=10)
        
        # Initially hidden
        # Will be shown when image is selected
        
        # Stats
        tk.Label(left_panel, text="STATISTIK", font=('Segoe UI', 11, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(20, 10))
        
        stats_frame = tk.Frame(left_panel, bg='white', bd=0, highlightthickness=1,
                              highlightbackground='#003d7a')
        stats_frame.pack(fill='x')
        
        self.stats_text = tk.Text(stats_frame, height=8, font=('Consolas', 9),
                                 bg='white', fg='#333', bd=0, padx=10, pady=10)
        self.stats_text.pack(fill='x')
        
        # Right panel - Gallery view
        right_panel = tk.Frame(main, bg='#f5f5f5')
        right_panel.pack(side='right', fill='both', expand=True)
        
        # Current category label
        self.category_label = tk.Label(right_panel, text="BERSIH - TRAIN",
                                      font=('Segoe UI', 11, 'bold'),
                                      bg='#f5f5f5', fg='#003d7a')
        self.category_label.pack(anchor='w', pady=(0, 10))
        
        # Gallery container with scrollbar
        gallery_container = tk.Frame(right_panel, bg='white', bd=0,
                                     highlightthickness=1, highlightbackground='#003d7a')
        gallery_container.pack(fill='both', expand=True)
        
        # Canvas for scrolling
        self.gallery_canvas = tk.Canvas(gallery_container, bg='white', bd=0, highlightthickness=0)
        scrollbar = tk.Scrollbar(gallery_container, orient='vertical', command=self.gallery_canvas.yview)
        
        self.gallery_frame = tk.Frame(self.gallery_canvas, bg='white')
        self.gallery_frame.bind('<Configure>', lambda e: self.gallery_canvas.configure(scrollregion=self.gallery_canvas.bbox('all')))
        
        self.gallery_canvas.create_window((0, 0), window=self.gallery_frame, anchor='nw')
        self.gallery_canvas.configure(yscrollcommand=scrollbar.set)
        
        self.gallery_canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Pagination
        pagination_frame = tk.Frame(right_panel, bg='#f5f5f5')
        pagination_frame.pack(fill='x', pady=(10, 0))
        
        self.page_var = tk.IntVar(value=1)
        self.images_per_page = 12  # 3x4 grid
        
        tk.Button(pagination_frame, text="◀ Prev Page", command=self.prev_page,
                 bg='#003d7a', fg='white', font=('Segoe UI', 10),
                 cursor='hand2', bd=0, padx=20, pady=8).pack(side='left')
        
        self.page_label = tk.Label(pagination_frame, text="Page 1 / 1",
                                   font=('Segoe UI', 11, 'bold'),
                                   bg='#f5f5f5', fg='#003d7a')
        self.page_label.pack(side='left', expand=True)
        
        tk.Button(pagination_frame, text="Next Page ▶", command=self.next_page,
                 bg='#003d7a', fg='white', font=('Segoe UI', 10),
                 cursor='hand2', bd=0, padx=20, pady=8).pack(side='right')
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = tk.Label(self.root, textvariable=self.status_var,
                            bg='#003d7a', fg='white', anchor='w',
                            font=('Segoe UI', 9), padx=15, pady=8)
        status_bar.pack(fill='x', side='bottom')
    
    def load_logo(self):
        script_dir = Path(__file__).parent
        logo_path = script_dir / "assets" / "logo-ugm.png"
        
        if logo_path.exists():
            try:
                logo_img = Image.open(logo_path)
                logo_img.thumbnail((60, 60), Image.Resampling.LANCZOS)
                self.logo_image = ImageTk.PhotoImage(logo_img)
                self.logo_label.configure(image=self.logo_image, width=0, height=0)
                self.logo_label.image = self.logo_image
            except Exception as e:
                print(f"Error loading logo: {e}")
    
    def select_category(self, category):
        self.current_category = category
        self.current_page = 1
        self.selected_images = []  # Clear selection when changing category
        self.last_selected_index = None
        self.update_category_buttons()
        self.load_images()
        self.update_gallery()
        self.update_action_buttons()
    
    def update_category_buttons(self):
        """Update category button styles based on selection"""
        for cat, btn in self.category_buttons.items():
            if cat == self.current_category:
                # Active: blue background
                btn.config(bg='#003d7a', fg='white', relief='solid', bd=1)
            else:
                # Inactive: white background with border
                btn.config(bg='white', fg='#003d7a', relief='solid', bd=1)
    
    def select_split(self, split):
        """Handle split selection with custom button style"""
        self.split_var.set(split)
        self.current_split = split
        self.current_page = 1
        self.selected_images = []
        self.last_selected_index = None
        
        # Update button styles
        for s, btn in self.split_buttons.items():
            if s == split:
                btn.config(bg='#003d7a', fg='white', font=('Segoe UI', 10, 'bold'))
            else:
                btn.config(bg='white', fg='#003d7a', font=('Segoe UI', 10, 'normal'))
        
        self.load_images()
        self.update_gallery()
        self.update_action_buttons()
    
    def on_split_change(self):
        """Legacy method for compatibility"""
        self.select_split(self.split_var.get())
    
    def load_images(self):
        path = self.dataset_path / self.current_split / self.current_category
        path.mkdir(parents=True, exist_ok=True)
        
        self.image_list = list(path.glob("*.jpg")) + list(path.glob("*.jpeg")) + list(path.glob("*.png"))
        self.image_list.sort()
        
        self.update_gallery()
        self.update_stats()
    
    def update_gallery(self):
        # Clear gallery
        for widget in self.gallery_frame.winfo_children():
            widget.destroy()
        
        self.gallery_images = []
        self.gallery_frames = []  # Track frames for selection highlighting
        self.category_label.config(text=f"{self.current_category.upper().replace('_', ' ')} - {self.current_split.upper()}")
        
        if not self.image_list:
            tk.Label(self.gallery_frame, text="Tidak ada gambar",
                    font=('Segoe UI', 14), bg='white', fg='#666').pack(pady=50)
            self.page_label.config(text="Page 0 / 0")
            self.status_var.set("No images")
            return
        
        # Calculate pagination
        total_pages = (len(self.image_list) - 1) // self.images_per_page + 1
        if self.current_page > total_pages:
            self.current_page = total_pages
        
        start_idx = (self.current_page - 1) * self.images_per_page
        end_idx = min(start_idx + self.images_per_page, len(self.image_list))
        
        # Create grid (3 columns)
        row = 0
        col = 0
        for i in range(start_idx, end_idx):
            img_path = self.image_list[i]
            
            # Create frame for each image
            is_selected = (img_path in self.selected_images)
            img_frame = tk.Frame(self.gallery_frame, 
                               bg='#f4b41a' if is_selected else '#f0f0f0', 
                               bd=1, 
                               relief='solid',
                               highlightthickness=0,
                               cursor='hand2')
            img_frame.grid(row=row, column=col, padx=10, pady=10, sticky='nsew')
            self.gallery_frames.append((img_frame, img_path))
            
            # Bind click to entire frame
            img_frame.bind('<Button-1>', lambda e, p=img_path, idx=i: self.toggle_selection(e, p, idx))
            
            try:
                # Checkbox overlay (top-left corner)
                checkbox_frame = tk.Frame(img_frame, bg='#f4b41a' if is_selected else '#f0f0f0')
                checkbox_frame.place(x=5, y=5)
                
                # Custom checkbox
                check_canvas = tk.Canvas(checkbox_frame, width=20, height=20, 
                                        bg='white', bd=1, relief='solid', 
                                        highlightthickness=0)
                check_canvas.pack()
                
                if is_selected:
                    # Draw checkmark
                    check_canvas.create_line(4, 10, 8, 14, width=2, fill='#003d7a')
                    check_canvas.create_line(8, 14, 16, 4, width=2, fill='#003d7a')
                
                # Load and resize image
                img = Image.open(img_path)
                img.thumbnail((200, 200), Image.Resampling.LANCZOS)
                img_tk = ImageTk.PhotoImage(img)
                self.gallery_images.append(img_tk)  # Keep reference
                
                # Image label
                img_label = tk.Label(img_frame, image=img_tk, 
                                   bg='#f4b41a' if is_selected else '#f0f0f0', 
                                   cursor='hand2')
                img_label.pack(padx=5, pady=5)
                img_label.bind('<Button-1>', lambda e, p=img_path, idx=i: self.toggle_selection(e, p, idx))
                
                # Filename label
                name_label = tk.Label(img_frame, 
                                     text=img_path.name[:20] + '...' if len(img_path.name) > 20 else img_path.name,
                                     bg='#f4b41a' if is_selected else '#f0f0f0', 
                                     fg='#003d7a' if is_selected else '#333',
                                     font=('Segoe UI', 8, 'bold' if is_selected else 'normal'),
                                     cursor='hand2')
                name_label.pack(pady=(0, 5))
                name_label.bind('<Button-1>', lambda e, p=img_path, idx=i: self.toggle_selection(e, p, idx))
                
            except Exception as e:
                tk.Label(img_frame, text="Error loading", bg='#f0f0f0', fg='red').pack()
            
            col += 1
            if col >= 3:
                col = 0
                row += 1
        
        # Configure grid weights
        for i in range(3):
            self.gallery_frame.grid_columnconfigure(i, weight=1)
        
        self.page_label.config(text=f"Page {self.current_page} / {total_pages}")
        
        # Update status with selection count
        if self.selected_images:
            self.status_var.set(f"Showing {start_idx + 1}-{end_idx} of {len(self.image_list)} images | {len(self.selected_images)} selected")
        else:
            self.status_var.set(f"Showing {start_idx + 1}-{end_idx} of {len(self.image_list)} images")
    
    def toggle_selection(self, event, img_path, index):
        """Toggle image selection with support for Shift+Click range selection"""
        if event.state & 0x0001:  # Shift key pressed
            if self.last_selected_index is not None and self.selected_images:
                # Range selection
                start = min(self.last_selected_index, index)
                end = max(self.last_selected_index, index)
                for i in range(start, end + 1):
                    if i < len(self.image_list):
                        path = self.image_list[i]
                        if path not in self.selected_images:
                            self.selected_images.append(path)
            else:
                # First selection with shift
                if img_path not in self.selected_images:
                    self.selected_images.append(img_path)
                self.last_selected_index = index
        else:
            # Normal click - toggle selection
            if img_path in self.selected_images:
                self.selected_images.remove(img_path)
                if not self.selected_images:
                    self.last_selected_index = None
            else:
                self.selected_images.append(img_path)
                self.last_selected_index = index
        
        # Update UI
        self.update_action_buttons()
        self.update_gallery()
    
    def update_action_buttons(self):
        """Show/hide action buttons based on selection"""
        if self.selected_images:
            # Show buttons in action container
            self.btn_move.pack(fill='x', pady=(0, 5))
            self.btn_delete.pack(fill='x', pady=(0, 5))
        else:
            # Hide buttons
            self.btn_move.pack_forget()
            self.btn_delete.pack_forget()
    
    def prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.selected_images = []  # Clear selection when changing page
            self.last_selected_index = None
            self.update_action_buttons()
            self.update_gallery()
    
    def next_page(self):
        total_pages = (len(self.image_list) - 1) // self.images_per_page + 1
        if self.current_page < total_pages:
            self.current_page += 1
            self.selected_images = []  # Clear selection when changing page
            self.last_selected_index = None
            self.update_action_buttons()
            self.update_gallery()
    
    def add_images(self):
        files = filedialog.askopenfilenames(
            title="Pilih Gambar",
            filetypes=[("Image files", "*.jpg *.jpeg *.png"), ("All files", "*.*")]
        )
        
        if files:
            dest_path = self.dataset_path / self.current_split / self.current_category
            dest_path.mkdir(parents=True, exist_ok=True)
            
            count = 0
            for file in files:
                try:
                    dest_file = dest_path / Path(file).name
                    if dest_file.exists():
                        # Add number suffix if exists
                        base = dest_file.stem
                        ext = dest_file.suffix
                        i = 1
                        while dest_file.exists():
                            dest_file = dest_path / f"{base}_{i}{ext}"
                            i += 1
                    
                    shutil.copy2(file, dest_file)
                    count += 1
                except Exception as e:
                    print(f"Error copying {file}: {e}")
            
            self.load_images()
            self.status_var.set(f"Added {count} images")
            self.selected_images = []  # Clear selection after adding
            self.last_selected_index = None
            self.update_action_buttons()
            self.show_custom_dialog("Success", f"{count} gambar berhasil ditambahkan ke {self.current_category}!")
    
    def move_image(self):
        if not self.selected_images:
            self.show_custom_dialog("Warning", "Pilih gambar terlebih dahulu dengan klik pada gambar")
            return
        
        # Create dialog for category selection
        dialog = tk.Toplevel(self.root)
        dialog.title("Pindah ke Kategori")
        dialog.geometry("350x300")
        dialog.configure(bg='#f5f5f5')
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Center dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (350 // 2)
        y = (dialog.winfo_screenheight() // 2) - (300 // 2)
        dialog.geometry(f"350x300+{x}+{y}")
        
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
        
        selected_cat = tk.StringVar(value=self.current_category)
        
        for cat in self.categories:
            if cat != self.current_category:
                tk.Radiobutton(content, text=cat.replace('_', ' ').title(),
                              variable=selected_cat, value=cat,
                              bg='#f5f5f5', font=('Segoe UI', 10),
                              activebackground='#f5f5f5').pack(anchor='w', padx=10, pady=2)
        
        def do_move():
            dest_path = self.dataset_path / self.current_split / selected_cat.get()
            dest_path.mkdir(parents=True, exist_ok=True)
            
            moved_count = 0
            try:
                for src in self.selected_images:
                    dest = dest_path / src.name
                    shutil.move(str(src), str(dest))
                    moved_count += 1
                
                dialog.destroy()
                self.selected_images = []
                self.last_selected_index = None
                self.load_images()
                self.update_action_buttons()
                self.status_var.set(f"Moved {moved_count} images to {selected_cat.get()}")
                self.show_custom_dialog("Success", f"{moved_count} gambar berhasil dipindah ke {selected_cat.get()}!")
            except Exception as e:
                dialog.destroy()
                self.show_custom_dialog("Error", f"Gagal memindahkan:\n{str(e)}")
        
        # Buttons
        btn_frame = tk.Frame(dialog, bg='#f5f5f5')
        btn_frame.pack(pady=(0, 15))
        
        tk.Button(btn_frame, text="Batal", command=dialog.destroy,
                 bg='#6c757d', fg='white', font=('Segoe UI', 10),
                 cursor='hand2', bd=0, padx=20, pady=8,
                 activebackground='#5a6268', activeforeground='white').pack(side='left', padx=5)
        
        tk.Button(btn_frame, text="Pindahkan", command=do_move,
                 bg='#003d7a', fg='white', font=('Segoe UI', 10, 'bold'),
                 cursor='hand2', bd=0, padx=20, pady=8,
                 activebackground='#002a5c', activeforeground='white').pack(side='left', padx=5)
    
    def delete_image(self):
        if not self.selected_images:
            self.show_custom_dialog("Warning", "Pilih gambar terlebih dahulu dengan klik pada gambar")
            return
        
        # Confirm deletion
        count = len(self.selected_images)
        if self.show_confirm_dialog("Konfirmasi Hapus", f"Hapus {count} gambar yang dipilih?"):
            try:
                for img_path in self.selected_images:
                    img_path.unlink()
                
                self.selected_images = []
                self.last_selected_index = None
                self.load_images()
                self.update_action_buttons()
                self.status_var.set(f"{count} images deleted successfully")
            except Exception as e:
                self.show_custom_dialog("Error", f"Gagal menghapus gambar:\n{str(e)}")
    
    def show_custom_dialog(self, title, message):
        """Show custom info/warning dialog"""
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("400x180")
        dialog.configure(bg='#f5f5f5')
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Center dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (400 // 2)
        y = (dialog.winfo_screenheight() // 2) - (180 // 2)
        dialog.geometry(f"400x180+{x}+{y}")
        
        # Header
        header_color = '#dc3545' if title == "Error" else '#ffc107' if title == "Warning" else '#003d7a'
        header = tk.Frame(dialog, bg=header_color, height=50)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(header, text=title, font=('Segoe UI', 14, 'bold'),
                bg=header_color, fg='white').pack(expand=True)
        
        # Message
        msg_frame = tk.Frame(dialog, bg='#f5f5f5')
        msg_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        tk.Label(msg_frame, text=message, font=('Segoe UI', 10),
                bg='#f5f5f5', wraplength=350, justify='left').pack()
        
        # Button
        tk.Button(dialog, text="OK", command=dialog.destroy,
                 bg='#003d7a', fg='white', font=('Segoe UI', 10),
                 cursor='hand2', bd=0, padx=30, pady=8,
                 activebackground='#002a5c', activeforeground='white').pack(pady=(0, 15))
        
        dialog.wait_window()
    
    def show_confirm_dialog(self, title, message):
        """Show custom confirmation dialog, returns True/False"""
        result = [False]  # Use list to modify in nested function
        
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("400x200")
        dialog.configure(bg='#f5f5f5')
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Center dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (400 // 2)
        y = (dialog.winfo_screenheight() // 2) - (200 // 2)
        dialog.geometry(f"400x200+{x}+{y}")
        
        # Header
        header = tk.Frame(dialog, bg='#003d7a', height=50)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(header, text=title, font=('Segoe UI', 14, 'bold'),
                bg='#003d7a', fg='white').pack(expand=True)
        
        # Message
        msg_frame = tk.Frame(dialog, bg='#f5f5f5')
        msg_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        tk.Label(msg_frame, text=message, font=('Segoe UI', 10),
                bg='#f5f5f5', wraplength=350, justify='left').pack()
        
        # Buttons
        btn_frame = tk.Frame(dialog, bg='#f5f5f5')
        btn_frame.pack(pady=(0, 15))
        
        def on_yes():
            result[0] = True
            dialog.destroy()
        
        def on_no():
            result[0] = False
            dialog.destroy()
        
        tk.Button(btn_frame, text="Batal", command=on_no,
                 bg='#6c757d', fg='white', font=('Segoe UI', 10),
                 cursor='hand2', bd=0, padx=20, pady=8,
                 activebackground='#5a6268', activeforeground='white').pack(side='left', padx=5)
        
        tk.Button(btn_frame, text="Ya, Hapus", command=on_yes,
                 bg='#dc3545', fg='white', font=('Segoe UI', 10, 'bold'),
                 cursor='hand2', bd=0, padx=20, pady=8,
                 activebackground='#c82333', activeforeground='white').pack(side='left', padx=5)
        
        dialog.wait_window()
        return result[0]
    
    def update_stats(self):
        self.stats_text.delete('1.0', 'end')
        
        for split in ["train", "val"]:
            self.stats_text.insert('end', f"{split.upper()}:\n", 'bold')
            for cat in self.categories:
                path = self.dataset_path / split / cat
                if path.exists():
                    count = len(list(path.glob("*.jpg"))) + len(list(path.glob("*.jpeg"))) + len(list(path.glob("*.png")))
                    self.stats_text.insert('end', f"  {cat}: {count}\n")
            self.stats_text.insert('end', "\n")
    
    def show_menu(self):
        menu = tk.Menu(self.root, tearoff=0, bg='white', fg='#003d7a',
                      activebackground='#003d7a', activeforeground='white')
        menu.add_command(label="Dataset Manager", command=lambda: None)
        menu.add_command(label="Model Training", command=self.open_training_window)
        menu.add_command(label="Model Tester", command=self.open_model_tester)
        menu.add_separator()
        menu.add_command(label="Close", command=self.root.quit)
        
        # Show menu at button position
        menu.post(self.root.winfo_pointerx(), self.root.winfo_pointery())
    
    def open_training_window(self):
        """Open training window in same application"""
        # Create new top-level window
        training_window = tk.Toplevel(self.root)
        training_window.title("Model Training - UGM")
        training_window.geometry("900x700")
        training_window.configure(bg='#f5f5f5')
        
        # Header
        header = tk.Frame(training_window, bg='#003d7a', height=80)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        header.grid_columnconfigure(0, weight=0)
        header.grid_columnconfigure(1, weight=1)
        header.grid_rowconfigure(0, weight=1)
        
        # Logo
        logo_label = tk.Label(header, bg='#003d7a', bd=0)
        logo_label.grid(row=0, column=0, padx=(40, 20), pady=15, sticky='w')
        
        if self.logo_image:
            logo_label.configure(image=self.logo_image)
            logo_label.image = self.logo_image
        
        # Title
        title_frame = tk.Frame(header, bg='#003d7a')
        title_frame.grid(row=0, column=1, sticky='w', pady=15, padx=(0, 40))
        
        tk.Label(title_frame, text="Model Training", 
                font=('Segoe UI', 18, 'bold'), 
                bg='#003d7a', fg='white').pack(anchor='w')
        
        tk.Label(title_frame, text="Muhammad Ridho Assidiqi - 22/505759/SV/21913", 
                font=('Segoe UI', 10), 
                bg='#003d7a', fg='#f4b41a').pack(anchor='w')
        
        # Yellow border
        tk.Frame(training_window, bg='#f4b41a', height=3).pack(fill='x')
        
        # Main content
        main = tk.Frame(training_window, bg='#f5f5f5')
        main.pack(fill='both', expand=True, padx=40, pady=30)
        
        # Training configuration
        tk.Label(main, text="TRAINING CONFIGURATION", font=('Segoe UI', 12, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 15))
        
        # Model selection
        config_frame = tk.Frame(main, bg='white', bd=0, highlightthickness=1,
                               highlightbackground='#003d7a')
        config_frame.pack(fill='x', pady=(0, 20))
        
        # Epochs
        row1 = tk.Frame(config_frame, bg='white')
        row1.pack(fill='x', padx=20, pady=15)
        
        tk.Label(row1, text="Epochs:", font=('Segoe UI', 10),
                bg='white', fg='#333', width=15, anchor='w').pack(side='left')
        
        epochs_var = tk.StringVar(value="50")
        tk.Entry(row1, textvariable=epochs_var, font=('Segoe UI', 10),
                width=10, bd=1, relief='solid').pack(side='left', padx=10)
        
        tk.Label(row1, text="(Recommended: 50-100)", font=('Segoe UI', 9),
                bg='white', fg='#666').pack(side='left')
        
        # Image size
        row2 = tk.Frame(config_frame, bg='white')
        row2.pack(fill='x', padx=20, pady=(0, 15))
        
        tk.Label(row2, text="Image Size:", font=('Segoe UI', 10),
                bg='white', fg='#333', width=15, anchor='w').pack(side='left')
        
        imgsz_var = tk.StringVar(value="224")
        tk.Entry(row2, textvariable=imgsz_var, font=('Segoe UI', 10),
                width=10, bd=1, relief='solid').pack(side='left', padx=10)
        
        tk.Label(row2, text="(224 or 640)", font=('Segoe UI', 9),
                bg='white', fg='#666').pack(side='left')
        
        # Batch size
        row3 = tk.Frame(config_frame, bg='white')
        row3.pack(fill='x', padx=20, pady=(0, 15))
        
        tk.Label(row3, text="Batch Size:", font=('Segoe UI', 10),
                bg='white', fg='#333', width=15, anchor='w').pack(side='left')
        
        batch_var = tk.StringVar(value="16")
        tk.Entry(row3, textvariable=batch_var, font=('Segoe UI', 10),
                width=10, bd=1, relief='solid').pack(side='left', padx=10)
        
        tk.Label(row3, text="(8, 16, or 32)", font=('Segoe UI', 9),
                bg='white', fg='#666').pack(side='left')
        
        # Dataset info
        tk.Label(main, text="DATASET INFO", font=('Segoe UI', 12, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(20, 15))
        
        info_frame = tk.Frame(main, bg='white', bd=0, highlightthickness=1,
                             highlightbackground='#003d7a')
        info_frame.pack(fill='x', pady=(0, 20))
        
        info_text = tk.Text(info_frame, height=8, font=('Consolas', 9),
                           bg='white', fg='#333', bd=0, padx=20, pady=15,
                           wrap='word')
        info_text.pack(fill='x')
        
        # Get dataset stats
        stats = self.get_dataset_stats()
        info_text.insert('end', stats)
        info_text.config(state='disabled')
        
        # Start training button
        def start_training():
            try:
                epochs = int(epochs_var.get())
                imgsz = int(imgsz_var.get())
                batch = int(batch_var.get())
                
                # Disable button
                train_btn.config(state='disabled', text='Training in progress...', 
                               bg='#6c757d', fg='white')
                training_window.update()
                
                # Run training in thread
                import threading
                thread = threading.Thread(target=lambda: self.run_training(
                    epochs, imgsz, batch, progress_text, train_btn, training_window
                ))
                thread.daemon = True
                thread.start()
                
            except ValueError:
                self.show_custom_dialog("Error", "Invalid configuration values!")
        
        train_btn = tk.Button(main, text="Start Training", command=start_training,
                             bg='#28a745', fg='white', font=('Segoe UI', 12, 'bold'),
                             cursor='hand2', bd=0, padx=30, pady=12,
                             activebackground='#218838', activeforeground='white')
        train_btn.pack(pady=(0, 20))
        
        # Progress log
        tk.Label(main, text="TRAINING LOG", font=('Segoe UI', 12, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(anchor='w', pady=(0, 15))
        
        log_frame = tk.Frame(main, bg='white', bd=0, highlightthickness=1,
                            highlightbackground='#003d7a')
        log_frame.pack(fill='both', expand=True)
        
        progress_text = tk.Text(log_frame, font=('Consolas', 9),
                               bg='white', fg='#333', bd=0, padx=20, pady=15,
                               wrap='word')
        progress_text.pack(fill='both', expand=True)
        progress_text.insert('end', 'Ready to start training...\n')
    
    def get_dataset_stats(self):
        """Get dataset statistics"""
        stats = []
        total_train = 0
        total_val = 0
        
        for split in ["train", "val"]:
            stats.append(f"{split.upper()}:\n")
            for cat in self.categories:
                path = self.dataset_path / split / cat
                if path.exists():
                    count = len(list(path.glob("*.jpg"))) + len(list(path.glob("*.jpeg"))) + len(list(path.glob("*.png")))
                    stats.append(f"  {cat}: {count} images\n")
                    if split == "train":
                        total_train += count
                    else:
                        total_val += count
            stats.append("\n")
        
        stats.append(f"TOTAL:\n")
        stats.append(f"  Training: {total_train} images\n")
        stats.append(f"  Validation: {total_val} images\n")
        stats.append(f"  Total: {total_train + total_val} images\n")
        
        return ''.join(stats)
    
    def run_training(self, epochs, imgsz, batch, progress_text, train_btn, window):
        """Run training process"""
        def log(msg):
            progress_text.insert('end', msg + '\n')
            progress_text.see('end')
            window.update()
        
        try:
            from ultralytics import YOLO
            import sys
            from io import StringIO
            
            log("="*50)
            log("Starting training...")
            log(f"Epochs: {epochs}, Image Size: {imgsz}, Batch: {batch}")
            log("="*50)
            log("")
            
            # Load model
            log("Loading YOLO11 model...")
            model = YOLO('yolo11n-cls.pt')
            
            # Train
            log("Training started...")
            log("This may take a while. Please wait...")
            log("")
            
            results = model.train(
                data=str(self.dataset_path),
                epochs=epochs,
                imgsz=imgsz,
                batch=batch,
                project='runs/classify',
                name='train',
                exist_ok=True,
                verbose=True
            )
            
            log("")
            log("="*50)
            log("Training completed successfully!")
            log("="*50)
            log("")
            log(f"Model saved to: runs/classify/train/weights/best.pt")
            log(f"ONNX model: runs/classify/train/weights/best.onnx")
            log("")
            log("You can now test the model using Model Tester!")
            
            train_btn.config(state='normal', text='Start Training', 
                           bg='#28a745', fg='white')
            
        except ImportError:
            log("")
            log("="*50)
            log("ERROR: Ultralytics not installed!")
            log("="*50)
            log("")
            log("Please install ultralytics:")
            log("  pip install ultralytics")
            log("")
            log("Or install all requirements:")
            log("  pip install -r requirements.txt")
            train_btn.config(state='normal', text='Start Training',
                           bg='#28a745', fg='white')
            
        except Exception as e:
            log("")
            log("="*50)
            log(f"ERROR: {str(e)}")
            log("="*50)
            train_btn.config(state='normal', text='Start Training',
                           bg='#28a745', fg='white')
    
    def open_model_tester(self):
        import subprocess
        import sys
        script_dir = Path(__file__).parent
        test_model_path = script_dir / "test_model.py"
        subprocess.Popen([sys.executable, str(test_model_path)])

def main():
    root = tk.Tk()
    app = DatasetManager(root)
    root.mainloop()

if __name__ == "__main__":
    main()
