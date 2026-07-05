"""
Image Viewer Component - Full screen image viewer with zoom and pan
"""

import tkinter as tk
from PIL import Image, ImageTk
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent))
from button import Button


class ImageViewer(tk.Toplevel):
    """Image viewer with zoom and pan functionality"""
    
    def __init__(self, parent, image_path, title="Image Viewer"):
        super().__init__(parent)
        
        self.image_path = image_path
        self.zoom_level = 1.0
        self.min_zoom = 0.1
        self.max_zoom = 5.0
        self.zoom_step = 0.1
        self.rotation = 0
        
        # Pan variables
        self.pan_start_x = 0
        self.pan_start_y = 0
        self.is_panning = False
        
        # Window setup
        self.title(title)
        self.geometry("900x700")
        self.configure(bg='#2b2b2b')
        
        # Make modal
        self.transient(parent)
        self.grab_set()
        
        # Load original image
        self.original_image = Image.open(image_path)
        self.photo_image = None
        self.canvas_image_id = None
        
        self.setup_ui()
        
        # Wait for window to be fully rendered before fitting
        self.after(100, self.fit_to_window)
        
        # Bind keys
        self.bind('<Escape>', lambda e: self.destroy())
        self.bind('<plus>', lambda e: self.zoom_in())
        self.bind('<minus>', lambda e: self.zoom_out())
        self.bind('<equal>', lambda e: self.zoom_in())
        self.bind('<MouseWheel>', self.on_mousewheel)
        self.bind('<r>', lambda e: self.rotate_image())
        self.bind('<f>', lambda e: self.fit_to_window())
    
    def setup_ui(self):
        """Setup UI"""
        # Top toolbar
        toolbar = tk.Frame(self, bg='#1e1e1e', height=50)
        toolbar.pack(fill='x', side='top')
        toolbar.pack_propagate(False)
        
        # Title
        tk.Label(toolbar, text=self.image_path.name, 
                font=('Segoe UI', 11),
                bg='#1e1e1e', fg='white').pack(side='left', padx=20, pady=10)
        
        # Zoom controls
        controls = tk.Frame(toolbar, bg='#1e1e1e')
        controls.pack(side='right', padx=20)
        
        btn_zoom_out = Button(controls, text="−", style='secondary',
                             command=self.zoom_out, padx=10, pady=5)
        btn_zoom_out.config(width=3)
        btn_zoom_out.pack(side='left', padx=2)
        
        self.zoom_label = tk.Label(controls, text="100%", 
                                   font=('Segoe UI', 10),
                                   bg='#1e1e1e', fg='white', width=6)
        self.zoom_label.pack(side='left', padx=10)
        
        btn_zoom_in = Button(controls, text="+", style='secondary',
                            command=self.zoom_in, padx=10, pady=5)
        btn_zoom_in.config(width=3)
        btn_zoom_in.pack(side='left', padx=2)
        
        btn_fit = Button(controls, text="Fit", style='secondary',
                        command=self.fit_to_window, padx=10, pady=5)
        btn_fit.config(width=3)
        btn_fit.pack(side='left', padx=(10, 5))
        
        btn_rotate = Button(controls, text="↻", style='secondary',
                           command=self.rotate_image, padx=10, pady=5)
        btn_rotate.config(width=3)
        btn_rotate.pack(side='left', padx=2)
        
        # Canvas for image
        self.canvas = tk.Canvas(self, bg='#2b2b2b', 
                               highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        
        # Bind pan events
        self.canvas.bind('<ButtonPress-1>', self.start_pan)
        self.canvas.bind('<B1-Motion>', self.do_pan)
        self.canvas.bind('<ButtonRelease-1>', self.end_pan)
        
        # Bottom info
        info_bar = tk.Frame(self, bg='#1e1e1e', height=30)
        info_bar.pack(fill='x', side='bottom')
        info_bar.pack_propagate(False)
        
        img_info = f"{self.original_image.width} × {self.original_image.height} px"
        tk.Label(info_bar, text=img_info, 
                font=('Segoe UI', 9),
                bg='#1e1e1e', fg='#888').pack(side='left', padx=20, pady=5)
        
        tk.Label(info_bar, text="Scroll: Zoom • Drag: Pan • R: Rotate • F: Fit • ESC: Close", 
                font=('Segoe UI', 9),
                bg='#1e1e1e', fg='#888').pack(side='right', padx=20, pady=5)
    
    def display_image(self):
        """Display image with current zoom level"""
        # Apply rotation if any
        if self.rotation != 0:
            rotated = self.original_image.rotate(self.rotation, expand=True)
        else:
            rotated = self.original_image
        
        # Calculate new size
        new_width = int(rotated.width * self.zoom_level)
        new_height = int(rotated.height * self.zoom_level)
        
        # Resize image
        resized = rotated.resize((new_width, new_height), 
                                Image.Resampling.LANCZOS)
        self.photo_image = ImageTk.PhotoImage(resized)
        
        # Get canvas center
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        # Clear canvas
        self.canvas.delete('all')
        
        # Display image at center
        x = canvas_width // 2
        y = canvas_height // 2
        self.canvas_image_id = self.canvas.create_image(x, y, image=self.photo_image)
        
        # Update zoom label
        self.zoom_label.config(text=f"{int(self.zoom_level * 100)}%")
    
    def zoom_in(self):
        """Zoom in"""
        if self.zoom_level < self.max_zoom:
            self.zoom_level = min(self.zoom_level + self.zoom_step, self.max_zoom)
            self.display_image()
    
    def zoom_out(self):
        """Zoom out"""
        if self.zoom_level > self.min_zoom:
            self.zoom_level = max(self.zoom_level - self.zoom_step, self.min_zoom)
            self.display_image()
    
    def fit_to_window(self):
        """Fit image to window"""
        self.update_idletasks()
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width <= 1 or canvas_height <= 1:
            canvas_width = 900
            canvas_height = 600
        
        # Apply rotation for size calculation
        if self.rotation % 180 != 0:
            img_width = self.original_image.height
            img_height = self.original_image.width
        else:
            img_width = self.original_image.width
            img_height = self.original_image.height
        
        # Calculate zoom to fit
        zoom_w = canvas_width / img_width
        zoom_h = canvas_height / img_height
        self.zoom_level = min(zoom_w, zoom_h) * 0.9  # 90% to add padding
        
        self.display_image()
    
    def rotate_image(self):
        """Rotate image 90 degrees clockwise"""
        self.rotation = (self.rotation + 90) % 360
        self.display_image()
    
    def on_mousewheel(self, event):
        """Handle mouse wheel for zoom"""
        if event.delta > 0:
            self.zoom_in()
        else:
            self.zoom_out()
    
    def start_pan(self, event):
        """Start panning"""
        self.is_panning = True
        self.pan_start_x = event.x
        self.pan_start_y = event.y
        self.canvas.config(cursor='fleur')
    
    def do_pan(self, event):
        """Pan the image"""
        if self.is_panning and self.canvas_image_id:
            dx = event.x - self.pan_start_x
            dy = event.y - self.pan_start_y
            self.canvas.move(self.canvas_image_id, dx, dy)
            self.pan_start_x = event.x
            self.pan_start_y = event.y
    
    def end_pan(self, event):
        """End panning"""
        self.is_panning = False
        self.canvas.config(cursor='arrow')
