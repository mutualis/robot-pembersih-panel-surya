"""
Detection Labeler Component - Image labeling tool for object detection
Draw bounding boxes and save to YOLO format
"""

import tkinter as tk
from PIL import Image, ImageTk
from pathlib import Path

from components.button import Button
from components.dialog import Dialog


class DetectionLabeler(tk.Frame):
    """Detection labeling tool with bounding box drawing"""
    
    def __init__(self, parent, image_path, split, on_close_callback=None):
        super().__init__(parent, bg='white')
        
        self.image_path = image_path
        self.split = split
        self.on_close_callback = on_close_callback
        
        # Zoom and display
        self.zoom_level = 1.0
        self.min_zoom = 0.1
        self.max_zoom = 5.0
        
        # Bounding boxes: list of (x1, y1, x2, y2) in original image coordinates
        self.boxes = []
        self.box_canvas_ids = []  # Canvas IDs for drawn boxes
        
        # Current drawing state
        self.current_box = None  # Temporary box being drawn
        self.box_start = None  # Start point (x, y) in image coordinates
        
        # Canvas state
        self.photo_image = None
        self.canvas_image_id = None
        self.image_scale = 1.0  # Scale factor from original to displayed
        self.image_offset_x = 0  # Offset of image on canvas
        self.image_offset_y = 0
        
        # Load original image
        self.original_image = Image.open(image_path)
        
        # Load existing labels
        self.load_existing_labels()
        
        self.setup_ui()
        
        # Wait for canvas to render before displaying
        self.after(100, self.fit_and_display)
    
    def setup_ui(self):
        """Setup UI"""
        # Toolbar
        toolbar = tk.Frame(self, bg='white', height=50)
        toolbar.pack(fill='x', padx=10, pady=5)
        toolbar.pack_propagate(False)
        
        # Left buttons
        left_frame = tk.Frame(toolbar, bg='white')
        left_frame.pack(side='left')
        
        btn_back = Button(left_frame, text="Kembali", style='outline',
                         command=self.close)
        btn_back.config(width=10, bd=1, relief='solid', padx=5, pady=3,
                       highlightbackground='#003d7a', highlightcolor='#003d7a',
                       highlightthickness=1,
                       activebackground='#e6f2ff', activeforeground='#003d7a')
        btn_back.pack(side='left', padx=2)
        
        btn_clear = Button(left_frame, text="Hapus Semua", style='outline',
                          command=self.clear_all_boxes)
        btn_clear.config(width=12, bd=1, relief='solid', padx=5, pady=3,
                        highlightbackground='#dc3545', highlightcolor='#dc3545',
                        highlightthickness=1, fg='#dc3545',
                        activebackground='#ffe6e6', activeforeground='#dc3545')
        btn_clear.pack(side='left', padx=2)
        
        # Instructions
        inst_label = tk.Label(toolbar, 
                             text="Klik & drag untuk menggambar bounding box | Klik kanan pada box untuk menghapus",
                             font=('Segoe UI', 9), bg='white', fg='#666')
        inst_label.pack(side='left', padx=15)
        
        # Right buttons
        right_frame = tk.Frame(toolbar, bg='white')
        right_frame.pack(side='right')
        
        self.count_label = tk.Label(right_frame, text=f"Boxes: {len(self.boxes)}",
                                    font=('Segoe UI', 9, 'bold'),
                                    bg='white', fg='#003d7a')
        self.count_label.pack(side='left', padx=10)
        
        btn_save = Button(right_frame, text="💾 Simpan", style='success',
                         command=self.save_labels)
        btn_save.config(width=10, bd=0, padx=10, pady=5)
        btn_save.pack(side='left', padx=2)
        
        # Canvas for image and drawing
        self.canvas = tk.Canvas(self, bg='white',
                               highlightthickness=0, cursor='crosshair')
        self.canvas.pack(fill='both', expand=True)
        
        # Bind mouse events
        self.canvas.bind('<ButtonPress-1>', self.start_box)
        self.canvas.bind('<B1-Motion>', self.draw_box)
        self.canvas.bind('<ButtonRelease-1>', self.end_box)
        self.canvas.bind('<ButtonPress-3>', self.delete_box_at_point)
        self.canvas.bind('<Configure>', lambda e: self.after(50, self.fit_and_display))
    
    def load_existing_labels(self):
        """Load existing YOLO labels for the image"""
        # Get corresponding label file
        labels_dir = self.image_path.parent.parent.parent / "labels" / self.split
        label_file = labels_dir / (self.image_path.stem + ".txt")
        
        if label_file.exists():
            try:
                with open(label_file, 'r') as f:
                    lines = f.readlines()
                
                img_width = self.original_image.width
                img_height = self.original_image.height
                
                # Parse YOLO format: class x_center y_center width height (normalized)
                for line in lines:
                    parts = line.strip().split()
                    if len(parts) >= 5:
                        class_id, x_center, y_center, width, height = map(float, parts[:5])
                        
                        # Convert from YOLO format to pixel coordinates
                        x_center_px = x_center * img_width
                        y_center_px = y_center * img_height
                        width_px = width * img_width
                        height_px = height * img_height
                        
                        x1 = x_center_px - width_px / 2
                        y1 = y_center_px - height_px / 2
                        x2 = x_center_px + width_px / 2
                        y2 = y_center_px + height_px / 2
                        
                        self.boxes.append((x1, y1, x2, y2))
            except Exception as e:
                print(f"Error loading labels: {e}")
    
    def fit_and_display(self):
        """Fit image to canvas and display"""
        # Get canvas size
        self.update_idletasks()
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width <= 1 or canvas_height <= 1:
            return
        
        # Calculate scale to fit image
        img_width = self.original_image.width
        img_height = self.original_image.height
        
        scale_w = canvas_width / img_width
        scale_h = canvas_height / img_height
        self.image_scale = min(scale_w, scale_h) * 0.95  # 95% to add padding
        
        # Calculate displayed size
        display_width = int(img_width * self.image_scale)
        display_height = int(img_height * self.image_scale)
        
        # Calculate offset to center image
        self.image_offset_x = (canvas_width - display_width) // 2
        self.image_offset_y = (canvas_height - display_height) // 2
        
        # Resize image
        resized = self.original_image.resize((display_width, display_height), 
                                            Image.Resampling.LANCZOS)
        self.photo_image = ImageTk.PhotoImage(resized)
        
        # Clear canvas
        self.canvas.delete('all')
        
        # Display image at center
        self.canvas_image_id = self.canvas.create_image(
            canvas_width // 2, canvas_height // 2,
            image=self.photo_image)
        
        # Redraw boxes
        self.redraw_boxes()
    
    def redraw_boxes(self):
        """Redraw all bounding boxes"""
        # Remove old box drawings
        for box_id in self.box_canvas_ids:
            try:
                self.canvas.delete(box_id)
            except:
                pass
        self.box_canvas_ids = []
        
        # Draw all boxes
        for box in self.boxes:
            x1, y1, x2, y2 = box
            
            # Convert image coordinates to canvas coordinates
            cx1 = x1 * self.image_scale + self.image_offset_x
            cy1 = y1 * self.image_scale + self.image_offset_y
            cx2 = x2 * self.image_scale + self.image_offset_x
            cy2 = y2 * self.image_scale + self.image_offset_y
            
            # Draw rectangle
            box_id = self.canvas.create_rectangle(
                cx1, cy1, cx2, cy2,
                outline='#00ff00', width=2, tags='box')
            self.box_canvas_ids.append(box_id)
        
        # Update count
        self.count_label.config(text=f"Boxes: {len(self.boxes)}")
    
    def canvas_to_image_coords(self, canvas_x, canvas_y):
        """Convert canvas coordinates to image coordinates"""
        img_x = (canvas_x - self.image_offset_x) / self.image_scale
        img_y = (canvas_y - self.image_offset_y) / self.image_scale
        return img_x, img_y
    
    def is_point_in_image(self, img_x, img_y):
        """Check if point is within image bounds"""
        return (0 <= img_x <= self.original_image.width and 
                0 <= img_y <= self.original_image.height)
    
    def clamp_to_image(self, img_x, img_y):
        """Clamp coordinates to image bounds"""
        img_x = max(0, min(img_x, self.original_image.width))
        img_y = max(0, min(img_y, self.original_image.height))
        return img_x, img_y
    
    def start_box(self, event):
        """Start drawing a new box"""
        img_x, img_y = self.canvas_to_image_coords(event.x, event.y)
        
        if self.is_point_in_image(img_x, img_y):
            self.box_start = (img_x, img_y)
            self.current_box = None
    
    def draw_box(self, event):
        """Draw box while dragging"""
        if self.box_start is None:
            return
        
        img_x, img_y = self.canvas_to_image_coords(event.x, event.y)
        img_x, img_y = self.clamp_to_image(img_x, img_y)
        
        # Remove previous temporary box
        if self.current_box:
            self.canvas.delete(self.current_box)
        
        # Draw temporary box
        x1, y1 = self.box_start
        cx1 = x1 * self.image_scale + self.image_offset_x
        cy1 = y1 * self.image_scale + self.image_offset_y
        cx2 = img_x * self.image_scale + self.image_offset_x
        cy2 = img_y * self.image_scale + self.image_offset_y
        
        self.current_box = self.canvas.create_rectangle(
            cx1, cy1, cx2, cy2,
            outline='#ffff00', width=2, dash=(5, 5))
    
    def end_box(self, event):
        """Finish drawing box"""
        if self.box_start is None:
            return
        
        img_x, img_y = self.canvas_to_image_coords(event.x, event.y)
        img_x, img_y = self.clamp_to_image(img_x, img_y)
        
        x1, y1 = self.box_start
        x2, y2 = img_x, img_y
        
        # Ensure x1 < x2 and y1 < y2
        if x1 > x2:
            x1, x2 = x2, x1
        if y1 > y2:
            y1, y2 = y2, y1
        
        # Only add box if it has minimum size (10x10 pixels)
        if (x2 - x1) >= 10 and (y2 - y1) >= 10:
            self.boxes.append((x1, y1, x2, y2))
        
        # Remove temporary box
        if self.current_box:
            self.canvas.delete(self.current_box)
            self.current_box = None
        
        self.box_start = None
        self.redraw_boxes()
    
    def delete_box_at_point(self, event):
        """Delete box at click position (right-click)"""
        img_x, img_y = self.canvas_to_image_coords(event.x, event.y)
        
        # Find box containing this point
        for i, box in enumerate(self.boxes):
            x1, y1, x2, y2 = box
            if x1 <= img_x <= x2 and y1 <= img_y <= y2:
                self.boxes.pop(i)
                self.redraw_boxes()
                break
    
    def clear_all_boxes(self):
        """Clear all bounding boxes"""
        if self.boxes:
            if Dialog.show_confirm(self, "Konfirmasi", "Hapus semua bounding box?"):
                self.boxes = []
                self.redraw_boxes()
    
    def save_labels(self):
        """Save labels to YOLO format"""
        # Get label file path
        labels_dir = self.image_path.parent.parent.parent / "labels" / self.split
        labels_dir.mkdir(parents=True, exist_ok=True)
        label_file = labels_dir / (self.image_path.stem + ".txt")
        
        # Get image dimensions
        img_width = self.original_image.width
        img_height = self.original_image.height
        
        # Convert boxes to YOLO format and save
        with open(label_file, 'w') as f:
            for box in self.boxes:
                x1, y1, x2, y2 = box
                
                # Convert to YOLO format: class x_center y_center width height (normalized)
                x_center = ((x1 + x2) / 2) / img_width
                y_center = ((y1 + y2) / 2) / img_height
                width = (x2 - x1) / img_width
                height = (y2 - y1) / img_height
                
                # Class 0 for solar_panel
                f.write(f"0 {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}\n")
        
        # Close labeler automatically after save
        self.close()
    
    def close(self):
        """Close labeler"""
        if self.on_close_callback:
            self.on_close_callback()
