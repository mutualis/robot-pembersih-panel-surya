"""
Input Component - Custom input field
"""

import tkinter as tk


class Input(tk.Frame):
    """Custom input component with label"""
    
    def __init__(self, parent, label="", hint="", width=15, min_value=None, max_value=None, **kwargs):
        super().__init__(parent, bg='#f5f5f5')
        
        self.var = tk.StringVar()
        self.min_value = min_value
        self.max_value = max_value
        
        # Label
        if label:
            tk.Label(self, text=label, font=('Segoe UI', 10),
                    bg='#f5f5f5', fg='#333', anchor='w').pack(anchor='w', pady=(0, 5))
        
        # Input container
        input_container = tk.Frame(self, bg='#f5f5f5')
        input_container.pack(fill='x')
        
        # Entry field with larger size
        self.entry = tk.Entry(input_container, textvariable=self.var, 
                             font=('Segoe UI', 11), bd=1, relief='solid',
                             width=width, **kwargs)
        self.entry.pack(side='left', ipady=5)
        
        # Bind validation on focus out
        self.entry.bind('<FocusOut>', self._validate)
        self.entry.bind('<Return>', self._validate)
        
        # Hint text
        if hint:
            tk.Label(input_container, text=hint, font=('Segoe UI', 9),
                    bg='#f5f5f5', fg='#666').pack(side='left', padx=(10, 0))
    
    def _validate(self, event=None):
        """Validate input value against min/max"""
        try:
            value = self.var.get().strip()
            if not value:
                return
            
            num_value = int(value)
            
            # Check minimum
            if self.min_value is not None and num_value < self.min_value:
                self.var.set(str(self.min_value))
                self.entry.config(bg='#ffe6e6')  # Light red background
                self.after(500, lambda: self.entry.config(bg='white'))
                return
            
            # Check maximum
            if self.max_value is not None and num_value > self.max_value:
                self.var.set(str(self.max_value))
                self.entry.config(bg='#ffe6e6')  # Light red background
                self.after(500, lambda: self.entry.config(bg='white'))
                return
            
            # Valid value
            self.entry.config(bg='white')
            
        except ValueError:
            # Not a valid number, reset to default or min
            if self.min_value is not None:
                self.var.set(str(self.min_value))
            else:
                self.var.set("")
            self.entry.config(bg='#ffe6e6')
            self.after(500, lambda: self.entry.config(bg='white'))
    
    def get(self):
        """Get input value"""
        return self.var.get()
    
    def set(self, value):
        """Set input value"""
        self.var.set(value)
