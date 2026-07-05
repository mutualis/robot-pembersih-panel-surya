"""
Button Component - Reusable styled buttons
"""

import tkinter as tk


class Button(tk.Button):
    """Reusable button component with UGM theme"""
    
    STYLES = {
        'primary': {'bg': '#003d7a', 'fg': 'white', 'active_bg': '#002a5c'},
        'success': {'bg': '#28a745', 'fg': 'white', 'active_bg': '#218838'},
        'warning': {'bg': '#ffc107', 'fg': '#333', 'active_bg': '#e0a800'},
        'danger': {'bg': '#dc3545', 'fg': 'white', 'active_bg': '#c82333'},
        'secondary': {'bg': '#6c757d', 'fg': 'white', 'active_bg': '#5a6268'},
        'outline': {'bg': 'white', 'fg': '#003d7a', 'active_bg': '#003d7a', 'bd': 1, 'highlightbackground': '#003d7a', 'highlightcolor': '#003d7a', 'highlightthickness': 1}
    }
    
    def __init__(self, parent, text="Button", style='primary', command=None, **kwargs):
        style_config = self.STYLES.get(style, self.STYLES['primary'])
        
        # Default config
        config = {
            'text': text,
            'command': command,
            'bg': style_config['bg'],
            'fg': style_config['fg'],
            'font': ('Segoe UI', 10),
            'cursor': 'hand2',
            'bd': style_config.get('bd', 0),
            'relief': 'solid' if style == 'outline' else 'flat',
            'activebackground': style_config['active_bg'],
            'activeforeground': style_config.get('fg', 'white'),
            'padx': 15,
            'pady': 10
        }
        
        # Add highlight config for outline style
        if style == 'outline':
            config['highlightbackground'] = style_config.get('highlightbackground', '#003d7a')
            config['highlightcolor'] = style_config.get('highlightcolor', '#003d7a')
            config['highlightthickness'] = style_config.get('highlightthickness', 1)
        
        # Override with custom kwargs
        config.update(kwargs)
        
        super().__init__(parent, **config)
