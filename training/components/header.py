"""
Header Component - Reusable header with logo and title
"""

import tkinter as tk
from PIL import Image, ImageTk
from pathlib import Path


class Header(tk.Frame):
    """Reusable header component with UGM theme"""
    
    def __init__(self, parent, title="Application", on_tab_click=None):
        super().__init__(parent, bg='#003d7a')
        
        self.logo_image = None
        self.on_tab_click = on_tab_click
        self.active_tab = 'dataset'
        self.tab_buttons = {}
        
        self.setup_ui(title)
        self.load_logo()
    
    def setup_ui(self, title):
        """Setup header UI"""
        # Main section with logo, title, and tabs in one row
        main_section = tk.Frame(self, bg='#003d7a', height=70)
        main_section.pack(fill='x')
        main_section.pack_propagate(False)
        
        main_section.grid_columnconfigure(0, weight=0)  # Logo
        main_section.grid_columnconfigure(1, weight=0)  # Title
        main_section.grid_columnconfigure(2, weight=1)  # Spacer
        main_section.grid_columnconfigure(3, weight=0)  # Tabs
        main_section.grid_rowconfigure(0, weight=1)
        
        # Logo placeholder
        self.logo_label = tk.Label(main_section, bg='#003d7a', bd=0)
        self.logo_label.grid(row=0, column=0, padx=(40, 20), sticky='w')
        
        # Title frame
        title_frame = tk.Frame(main_section, bg='#003d7a')
        title_frame.grid(row=0, column=1, sticky='w')
        
        # Use place for precise positioning - centered vertically
        title_label = tk.Label(title_frame, text=title, 
                font=('Segoe UI', 18, 'bold'), 
                bg='#003d7a', fg='white')
        title_label.place(x=0, y=5)
        
        name_label = tk.Label(title_frame, text="Muhammad Ridho Assidiqi - 22/505759/SV/21913", 
                font=('Segoe UI', 10), 
                bg='#003d7a', fg='#f4b41a')
        name_label.place(x=0, y=38)
        
        # Set frame size to fit content
        title_frame.configure(width=500, height=70)
        
        # Tabs section (right side)
        tabs_section = tk.Frame(main_section, bg='#003d7a')
        tabs_section.grid(row=0, column=3, sticky='e', padx=(0, 40))
        
        tabs = [
            ('dataset', 'Dataset Manager'),
            ('training', 'Model Training'),
            ('tester', 'Model Tester'),
            ('analytics', 'Analytics')
        ]
        
        for tab_id, tab_label in tabs:
            btn = tk.Label(tabs_section, text=tab_label,
                          font=('Segoe UI', 11),
                          bg='#003d7a', fg='white',
                          cursor='hand2', padx=20, pady=5)
            btn.pack(side='left', padx=5)
            btn.bind('<Button-1>', lambda e, tid=tab_id: self.set_active_tab(tid))
            self.tab_buttons[tab_id] = btn
        
        # Set initial active tab
        self.update_tab_styles()
    
    def set_active_tab(self, tab_id):
        """Set active tab and trigger callback"""
        self.active_tab = tab_id
        self.update_tab_styles()
        if self.on_tab_click:
            self.on_tab_click(tab_id)
    
    def update_tab_styles(self):
        """Update tab button styles based on active tab"""
        for tab_id, btn in self.tab_buttons.items():
            if tab_id == self.active_tab:
                btn.configure(fg='#f4b41a', font=('Segoe UI', 11, 'bold'))
            else:
                btn.configure(fg='white', font=('Segoe UI', 11))
    
    def load_logo(self):
        """Load UGM logo"""
        script_dir = Path(__file__).parent.parent
        logo_path = script_dir / "assets" / "logo-ugm.png"
        
        if logo_path.exists():
            try:
                logo_img = Image.open(logo_path)
                logo_img.thumbnail((50, 50), Image.Resampling.LANCZOS)
                self.logo_image = ImageTk.PhotoImage(logo_img)
                self.logo_label.configure(image=self.logo_image, width=0, height=0)
                self.logo_label.image = self.logo_image
            except Exception as e:
                print(f"Error loading logo: {e}")
