"""
Dialog Component - Reusable custom dialogs
"""

import tkinter as tk


class Dialog:
    """Reusable dialog component with UGM theme"""
    
    @staticmethod
    def show_info(parent, title, message):
        """Show info dialog"""
        return Dialog._show_dialog(parent, title, message, '#003d7a', buttons=['OK'])
    
    @staticmethod
    def show_warning(parent, title, message):
        """Show warning dialog"""
        return Dialog._show_dialog(parent, title, message, '#ffc107', buttons=['OK'])
    
    @staticmethod
    def show_error(parent, title, message):
        """Show error dialog"""
        return Dialog._show_dialog(parent, title, message, '#dc3545', buttons=['OK'])
    
    @staticmethod
    def show_confirm(parent, title, message):
        """Show confirmation dialog, returns True/False"""
        return Dialog._show_dialog(parent, title, message, '#003d7a', buttons=['Batal', 'OK'])
    
    @staticmethod
    def _show_dialog(parent, title, message, header_color, buttons):
        """Internal method to create dialog"""
        result = [False]
        
        dialog = tk.Toplevel(parent)
        dialog.title(title)
        dialog.configure(bg='#f5f5f5')
        dialog.resizable(False, False)
        dialog.transient(parent)
        dialog.grab_set()
        
        # Header
        header = tk.Frame(dialog, bg=header_color, height=60)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(header, text=title, font=('Segoe UI', 14, 'bold'),
                bg=header_color, fg='white').pack(expand=True)
        
        # Message
        msg_frame = tk.Frame(dialog, bg='#f5f5f5')
        msg_frame.pack(fill='both', expand=True, padx=30, pady=20)
        
        tk.Label(msg_frame, text=message, font=('Segoe UI', 10),
                bg='#f5f5f5', wraplength=340, justify='left').pack()
        
        # Buttons
        btn_frame = tk.Frame(dialog, bg='#f5f5f5')
        btn_frame.pack(pady=(0, 20))
        
        def on_button_click(value):
            result[0] = value
            dialog.destroy()
        
        if len(buttons) == 1:
            tk.Button(btn_frame, text=buttons[0], command=lambda: on_button_click(True),
                     bg='#003d7a', fg='white', font=('Segoe UI', 10),
                     cursor='hand2', bd=0, padx=30, pady=8,
                     activebackground='#002a5c', activeforeground='white').pack()
        else:
            tk.Button(btn_frame, text=buttons[0], command=lambda: on_button_click(False),
                     bg='#6c757d', fg='white', font=('Segoe UI', 10),
                     cursor='hand2', bd=0, padx=20, pady=8,
                     activebackground='#5a6268', activeforeground='white').pack(side='left', padx=5)
            
            tk.Button(btn_frame, text=buttons[1], command=lambda: on_button_click(True),
                     bg='#003d7a', fg='white', font=('Segoe UI', 10, 'bold'),
                     cursor='hand2', bd=0, padx=20, pady=8,
                     activebackground='#002a5c', activeforeground='white').pack(side='left', padx=5)
        
        # Update to get actual size, then set geometry
        dialog.update_idletasks()
        
        # Calculate required height based on content
        required_height = header.winfo_reqheight() + msg_frame.winfo_reqheight() + btn_frame.winfo_reqheight() + 60
        dialog_height = max(200, min(required_height, 400))  # Min 200, max 400
        dialog_width = 400
        
        # Center dialog
        x = (dialog.winfo_screenwidth() // 2) - (dialog_width // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog_height // 2)
        dialog.geometry(f"{dialog_width}x{dialog_height}+{x}+{y}")
        
        dialog.wait_window()
        return result[0]
