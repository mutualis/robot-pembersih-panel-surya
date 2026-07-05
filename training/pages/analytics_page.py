"""
Analytics Page - Training results visualization and comprehensive analysis

Halaman untuk:
1. Visualisasi hasil training (loss, accuracy, metrics plots)
2. Generate comprehensive analysis reports (evaluasi model, 18 files)

Author: Muhammad Ridho Assidiqi
Institution: Universitas Gadjah Mada
"""

import tkinter as tk
from tkinter import ttk, filedialog
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from PIL import Image, ImageTk
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent))
from components.button import Button
from components.dialog import Dialog
from utils.analytics_utils import (
    get_training_results, load_training_metrics, 
    create_loss_plot, create_accuracy_plot, create_learning_rate_plot,
    get_final_metrics, load_confusion_matrix, load_detection_curves, load_labels_plot,
    export_metrics_summary, get_training_info, get_model_size
)


class AnalyticsPage(tk.Frame):
    """Analytics page for visualizing training results and generating reports"""
    
    def __init__(self, parent, app):
        super().__init__(parent, bg='#f5f5f5')
        self.app = app
        self.current_metrics = None
        self.current_train_dir = None
        self.selected_card = None
        
        # For report generator section
        self.selected_detection_model = None
        self.selected_classification_model = None
        self.selected_detection_card = None
        self.selected_classification_card = None
        
        # Current section
        self.current_section = 'visualization'  # 'visualization' or 'reports'
        
        self.setup_ui()
        self.load_results_list()
    
    def setup_ui(self):
        """Setup analytics UI with two sections"""
        # Main container with padding
        main_container = tk.Frame(self, bg='#f5f5f5')
        main_container.pack(fill='both', expand=True, padx=40, pady=30)
        
        # Header with section tabs
        header_frame = tk.Frame(main_container, bg='#f5f5f5')
        header_frame.pack(fill='x', pady=(0, 20))
        
        # Section tabs
        tabs_frame = tk.Frame(header_frame, bg='#f5f5f5')
        tabs_frame.pack(side='left')
        
        self.viz_tab = tk.Label(tabs_frame, text="📊 Training Results", 
                               font=('Segoe UI', 12, 'bold'),
                               bg='#003d7a', fg='white',
                               padx=20, pady=10, cursor='hand2')
        self.viz_tab.pack(side='left', padx=(0, 5))
        self.viz_tab.bind('<Button-1>', lambda e: self.switch_section('visualization'))
        
        self.reports_tab = tk.Label(tabs_frame, text="📋 Generate Reports", 
                                    font=('Segoe UI', 12),
                                    bg='#e0e0e0', fg='#666',
                                    padx=20, pady=10, cursor='hand2')
        self.reports_tab.pack(side='left')
        self.reports_tab.bind('<Button-1>', lambda e: self.switch_section('reports'))
        
        # Content container (will hold either visualization or reports section)
        self.content_container = tk.Frame(main_container, bg='#f5f5f5')
        self.content_container.pack(fill='both', expand=True)
        
        # Setup both sections
        self.setup_visualization_section()
        self.setup_reports_section()
        
        # Show visualization section by default
        self.switch_section('visualization')
    
    def switch_section(self, section):
        """Switch between visualization and reports sections"""
        self.current_section = section
        
        # Update tab styles
        if section == 'visualization':
            self.viz_tab.configure(bg='#003d7a', fg='white', font=('Segoe UI', 12, 'bold'))
            self.reports_tab.configure(bg='#e0e0e0', fg='#666', font=('Segoe UI', 12))
            self.visualization_section.pack(fill='both', expand=True)
            self.reports_section.pack_forget()
        else:
            self.viz_tab.configure(bg='#e0e0e0', fg='#666', font=('Segoe UI', 12))
            self.reports_tab.configure(bg='#003d7a', fg='white', font=('Segoe UI', 12, 'bold'))
            self.visualization_section.pack_forget()
            self.reports_section.pack(fill='both', expand=True)
    
    def setup_visualization_section(self):
        """Setup training results visualization section"""
        self.visualization_section = tk.Frame(self.content_container, bg='#f5f5f5')
        
        # Content area with two columns
        content = tk.Frame(self.visualization_section, bg='#f5f5f5')
        content.pack(fill='both', expand=True)
        
        # Left panel - Results list
        left_panel = tk.Frame(content, bg='#f5f5f5', width=350)
        left_panel.pack(side='left', fill='y', padx=(0, 20))
        left_panel.pack_propagate(False)
        
        # Header with title and refresh button
        header_frame = tk.Frame(left_panel, bg='#f5f5f5')
        header_frame.pack(fill='x', pady=(0, 15))
        
        tk.Label(header_frame, text="Training Results", 
                font=('Segoe UI', 12, 'bold'),
                bg='#f5f5f5', fg='#003d7a').pack(side='left')
        
        refresh_btn = tk.Label(header_frame, text="🔄", 
                              font=('Segoe UI', 14),
                              bg='#f5f5f5', fg='#003d7a',
                              cursor='hand2')
        refresh_btn.pack(side='right')
        refresh_btn.bind('<Button-1>', lambda e: self.load_results_list())
        
        # Results list container with scrollbar
        list_container = tk.Frame(left_panel, bg='#f5f5f5')
        list_container.pack(fill='both', expand=True)
        
        # Canvas for scrolling
        self.results_canvas = tk.Canvas(list_container, bg='#f5f5f5', 
                                       highlightthickness=0)
        self.results_scrollbar = tk.Scrollbar(list_container, orient='vertical', 
                                command=self.results_canvas.yview)
        
        self.results_frame = tk.Frame(self.results_canvas, bg='#f5f5f5')
        
        self.results_canvas.configure(yscrollcommand=self.results_scrollbar.set)
        
        self.results_canvas.pack(side='left', fill='both', expand=True)
        
        self.canvas_frame = self.results_canvas.create_window((0, 0), 
                                                              window=self.results_frame,
                                                              anchor='nw')
        
        # Bind events
        self.results_frame.bind('<Configure>', self.on_frame_configure)
        self.results_canvas.bind('<Configure>', self.on_canvas_configure)
        
        # Mouse wheel scrolling
        def on_results_mousewheel(event):
            if self.results_scrollbar.winfo_ismapped():
                self.results_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        self.results_canvas.bind("<MouseWheel>", on_results_mousewheel)
        list_container.bind("<MouseWheel>", on_results_mousewheel)
        
        # Right panel - Visualization
        right_panel = tk.Frame(content, bg='#f5f5f5')
        right_panel.pack(side='left', fill='both', expand=True)
        
        # Export button (fixed at bottom)
        self.export_frame = tk.Frame(right_panel, bg='#f5f5f5')
        self.export_frame.pack(side='bottom', fill='x', pady=(10, 0))
        
        # Export button
        self.export_button = Button(self.export_frame, text="📄 Export Summary", style='primary',
              command=self.export_summary)
        self.export_button.pack(side='right')
        
        # Hide export button initially
        self.export_frame.pack_forget()
        
        # Create scrollable content area (above export button)
        scroll_container = tk.Frame(right_panel, bg='#f5f5f5')
        scroll_container.pack(side='top', fill='both', expand=True)
        
        self.content_canvas = tk.Canvas(scroll_container, bg='#f5f5f5', highlightthickness=0)
        self.content_scrollbar = tk.Scrollbar(scroll_container, orient='vertical', command=self.content_canvas.yview)
        
        self.scrollable_content = tk.Frame(self.content_canvas, bg='#f5f5f5')
        self.content_canvas.configure(yscrollcommand=self.content_scrollbar.set)
        
        self.content_canvas.pack(side='left', fill='both', expand=True)
        
        self.content_canvas_frame = self.content_canvas.create_window((0, 0), window=self.scrollable_content, anchor='nw')
        
        # Bind events for scrolling
        self.scrollable_content.bind('<Configure>', lambda e: self.on_content_configure())
        self.content_canvas.bind('<Configure>', lambda e: self.on_content_canvas_configure(e))
        
        # Mouse wheel scrolling with enter/leave events
        self.mousewheel_bound = False
        
        def on_content_mousewheel(event):
            if self.content_scrollbar.winfo_ismapped():
                self.content_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def on_enter(event):
            if not self.mousewheel_bound:
                self.bind_all("<MouseWheel>", on_content_mousewheel)
                self.mousewheel_bound = True
        
        def on_leave(event):
            if self.mousewheel_bound:
                self.unbind_all("<MouseWheel>")
                self.mousewheel_bound = False
        
        scroll_container.bind("<Enter>", on_enter)
        scroll_container.bind("<Leave>", on_leave)
        
        # Metrics summary frame (inside scrollable area) - PALING ATAS
        self.summary_frame = tk.Frame(self.scrollable_content, bg='#f5f5f5')
        self.summary_frame.pack(fill='x', pady=(0, 20))
        
        self.summary_content = tk.Frame(self.summary_frame, bg='#f5f5f5')
        self.summary_content.pack(fill='x', padx=15, pady=15)
        
        # Validation samples frame - KEDUA
        self.samples_frame = tk.Frame(self.scrollable_content, bg='#f5f5f5')
        self.samples_frame.pack(fill='x', pady=(0, 20))
        
        # Plots frame (inside scrollable area) - KETIGA
        self.plots_content = tk.Frame(self.scrollable_content, bg='#f5f5f5')
        self.plots_content.pack(fill='both', expand=True)
        
        # Initial message
        self.show_empty_state()
    
    def on_content_configure(self):
        """Update scroll region when content size changes"""
        self.content_canvas.configure(scrollregion=self.content_canvas.bbox('all'))
        # Show/hide scrollbar based on content height
        canvas_height = self.content_canvas.winfo_height()
        content_height = self.scrollable_content.winfo_reqheight()
        if content_height > canvas_height:
            self.content_scrollbar.pack(side='right', fill='y')
        else:
            self.content_scrollbar.pack_forget()
            self.content_canvas.yview_moveto(0)
    
    def on_content_canvas_configure(self, event):
        """Update canvas window width when canvas size changes"""
        self.content_canvas.itemconfig(self.content_canvas_frame, width=event.width)
        # Recheck scrollbar visibility
        self.on_content_configure()
    
    def on_frame_configure(self, event=None):
        """Update scroll region when frame size changes"""
        self.results_canvas.configure(scrollregion=self.results_canvas.bbox('all'))
        # Show/hide scrollbar based on content height
        canvas_height = self.results_canvas.winfo_height()
        content_height = self.results_frame.winfo_reqheight()
        if content_height > canvas_height:
            self.results_scrollbar.pack(side='right', fill='y')
        else:
            self.results_scrollbar.pack_forget()
            self.results_canvas.yview_moveto(0)
    
    def on_canvas_configure(self, event):
        """Update canvas window width when canvas size changes"""
        self.results_canvas.itemconfig(self.canvas_frame, width=event.width)
        # Recheck scrollbar visibility
        self.on_frame_configure()
    
    def show_empty_state(self):
        """Show empty state message"""
        for widget in self.summary_content.winfo_children():
            widget.destroy()
        for widget in self.samples_frame.winfo_children():
            widget.destroy()
        for widget in self.plots_content.winfo_children():
            widget.destroy()
        
        # Hide summary frame, samples frame and export button
        self.summary_frame.pack_forget()
        self.samples_frame.pack_forget()
        self.export_frame.pack_forget()
        
        # Clear any existing empty state message
        for widget in self.scrollable_content.winfo_children():
            if isinstance(widget, tk.Label):
                widget.destroy()
        
        # Show empty state in plots_content instead
        tk.Label(self.plots_content, 
                text="Select a training result to view analytics",
                font=('Segoe UI', 12),
                bg='#f5f5f5', fg='#666').pack(expand=True, pady=50)
    
    def load_results_list(self):
        """Load training results list with custom cards"""
        # Clear previous cards
        for widget in self.results_frame.winfo_children():
            widget.destroy()
        
        results = get_training_results()
        
        if not results:
            # Empty state
            empty_label = tk.Label(self.results_frame, 
                                  text="No training results found",
                                  font=('Segoe UI', 10),
                                  bg='#f5f5f5', fg='#666')
            empty_label.pack(pady=20)
            return
        
        # Create card for each result
        self.selected_card = None
        for result in results:
            self.create_result_card(result)
    
    def create_result_card(self, result):
        """Create a card for training result"""
        card = tk.Frame(self.results_frame, bg='white', 
                       bd=1, relief='solid', cursor='hand2')
        card.pack(fill='x', pady=(0, 10))
        
        # Padding frame
        content = tk.Frame(card, bg='white')
        content.pack(fill='x', padx=15, pady=12)
        
        # Result name
        name_label = tk.Label(content, text=result['name'], 
                             font=('Segoe UI', 11, 'bold'),
                             bg='white', fg='#003d7a',
                             anchor='w')
        name_label.pack(fill='x')
        
        # Result type (Detection or Classification)
        result_type = result.get('type', 'classify')
        type_text = "Detection" if result_type == 'detect' else "Classification"
        type_label = tk.Label(content, text=type_text, 
                             font=('Segoe UI', 9),
                             bg='white', fg='#f4b41a',
                             anchor='w')
        type_label.pack(fill='x', pady=(2, 0))
        
        # Bind click event
        card.bind('<Button-1>', lambda e, r=result: self.select_result_card(card, r))
        content.bind('<Button-1>', lambda e, r=result: self.select_result_card(card, r))
        name_label.bind('<Button-1>', lambda e, r=result: self.select_result_card(card, r))
        type_label.bind('<Button-1>', lambda e, r=result: self.select_result_card(card, r))
        
        # Store reference
        card.result = result
    
    def select_result_card(self, card, result):
        """Select a result card"""
        # Deselect previous
        if self.selected_card:
            self.selected_card.configure(bg='white', bd=1)
            for child in self.selected_card.winfo_children():
                child.configure(bg='white')
                for subchild in child.winfo_children():
                    subchild.configure(bg='white')
        
        # Select new
        card.configure(bg='#e6f2ff', bd=1)
        for child in card.winfo_children():
            child.configure(bg='#e6f2ff')
            for subchild in child.winfo_children():
                subchild.configure(bg='#e6f2ff')
        
        self.selected_card = card
        
        # Load metrics
        self.load_and_display_metrics(result['name'])
    
    def on_result_selected(self, event):
        """Handle result selection"""
        selection = self.results_listbox.curselection()
        if not selection:
            return
        
        result_name = self.results_listbox.get(selection[0])
        if result_name == "No training results found":
            return
        
        # Load and display metrics
        self.load_and_display_metrics(result_name)
    
    def load_and_display_metrics(self, result_name):
        """Load and display metrics for selected result"""
        # Get result info
        result = None
        for widget in self.results_frame.winfo_children():
            if hasattr(widget, 'result') and widget.result['name'] == result_name:
                result = widget.result
                break
        
        if not result:
            Dialog.show_error(self, "Error", "Result not found")
            return
        
        result_type = result.get('type', 'classify')
        training_dir = Path(__file__).parent.parent
        
        # Determine path based on type
        if result_type == 'detect':
            train_dir = training_dir / "runs" / "detect" / result_name
        else:
            train_dir = training_dir / "runs" / "classify" / result_name
        
        results_csv = train_dir / "results.csv"
        
        if not results_csv.exists():
            Dialog.show_error(self, "Error", 
                            f"Results file not found:\n{results_csv}\n\n"
                            f"Training mungkin belum selesai atau gagal.")
            return
        
        # Load metrics
        metrics = load_training_metrics(results_csv)
        if not metrics:
            Dialog.show_error(self, "Error", "Failed to load metrics")
            return
        
        self.current_metrics = metrics
        self.current_train_dir = train_dir
        self.current_result_type = result_type
        
        # Clear any empty state messages
        for widget in self.scrollable_content.winfo_children():
            if isinstance(widget, tk.Label):
                widget.destroy()
        
        # Forget all frames first to reset order
        self.summary_frame.pack_forget()
        self.samples_frame.pack_forget()
        self.plots_content.pack_forget()
        
        # Pack in correct order: summary -> samples -> plots
        self.summary_frame.config(bg='white', bd=1, relief='solid')
        self.summary_content.config(bg='white')
        self.summary_frame.pack(fill='x', pady=(0, 20))
        
        self.samples_frame.pack(fill='x', pady=(0, 20))
        
        self.plots_content.pack(fill='both', expand=True)
        
        # Show export button
        self.export_frame.pack(side='bottom', fill='x', pady=(10, 0))
        
        # Display summary
        self.display_summary(metrics)
        
        # Display validation samples
        self.display_training_samples()
        
        # Display plots
        self.display_plots(metrics)
    
    def display_summary(self, metrics):
        """Display metrics summary"""
        # Clear previous content
        for widget in self.summary_content.winfo_children():
            widget.destroy()
        
        final = get_final_metrics(metrics)
        if not final:
            return
        
        # Get additional info
        training_info = get_training_info(self.current_train_dir) if self.current_train_dir else None
        model_size = get_model_size(self.current_train_dir) if self.current_train_dir else None
        
        # Create text summary in columns
        summary_text = tk.Frame(self.summary_content, bg='white')
        summary_text.pack(fill='x', padx=15, pady=10)
        
        # Left column
        left_col = tk.Frame(summary_text, bg='white')
        left_col.pack(side='left', fill='both', expand=True, padx=(0, 30))
        
        # Training Configuration
        tk.Label(left_col, text="Training Configuration", 
                font=('Segoe UI', 10, 'bold'),
                bg='white', fg='#003d7a', anchor='w').pack(fill='x', pady=(0, 8))
        
        config_items = [
            ('Total Epochs', len(metrics.get('epochs', []))),
            ('Image Size', training_info.get('imgsz', '-') if training_info else '-'),
            ('Batch Size', training_info.get('batch', '-') if training_info else '-'),
            ('Model Size', f"{model_size:.2f} MB" if model_size else '-'),
        ]
        
        for label, value in config_items:
            row = tk.Frame(left_col, bg='white')
            row.pack(fill='x', pady=2)
            
            tk.Label(row, text=f"{label}:", 
                    font=('Segoe UI', 9),
                    bg='white', fg='#666', width=15, anchor='w').pack(side='left')
            
            tk.Label(row, text=str(value), 
                    font=('Segoe UI', 9, 'bold'),
                    bg='white', fg='#003d7a', anchor='w').pack(side='left')
        
        # Right column
        right_col = tk.Frame(summary_text, bg='white')
        right_col.pack(side='left', fill='both', expand=True)
        
        # Model Performance
        tk.Label(right_col, text="Model Performance", 
                font=('Segoe UI', 10, 'bold'),
                bg='white', fg='#003d7a', anchor='w').pack(fill='x', pady=(0, 8))
        
        # Check if detection or classification
        is_detection = hasattr(self, 'current_result_type') and self.current_result_type == 'detect'
        
        if is_detection:
            # Detection metrics
            perf_items = [
                ('Train Loss', f"{final.get('train_loss', final.get('train_box_loss', 0)):.4f}"),
                ('Val Loss', f"{final.get('val_loss', final.get('val_box_loss', 0)):.4f}"),
                ('Precision', f"{final.get('precision', 0) * 100:.2f}%"),
                ('Recall', f"{final.get('recall', 0) * 100:.2f}%"),
                ('mAP@0.5', f"{final.get('mAP50', 0) * 100:.2f}%"),
                ('mAP@0.5:0.95', f"{final.get('mAP50_95', 0) * 100:.2f}%"),
            ]
        else:
            # Classification metrics
            perf_items = [
                ('Train Loss', f"{final.get('train_loss', 0):.4f}"),
                ('Val Loss', f"{final.get('val_loss', 0):.4f}"),
                ('Top-1 Accuracy', f"{final.get('accuracy_top1', 0) * 100:.2f}%"),
                ('Top-5 Accuracy', f"{final.get('accuracy_top5', 0) * 100:.2f}%"),
            ]
        
        for label, value in perf_items:
            row = tk.Frame(right_col, bg='white')
            row.pack(fill='x', pady=2)
            
            tk.Label(row, text=f"{label}:", 
                    font=('Segoe UI', 9),
                    bg='white', fg='#666', width=18, anchor='w').pack(side='left')
            
            tk.Label(row, text=value, 
                    font=('Segoe UI', 9, 'bold'),
                    bg='white', fg='#003d7a', anchor='w').pack(side='left')
    
    def display_plots(self, metrics):
        """Display training plots"""
        # Clear previous plots
        for widget in self.plots_content.winfo_children():
            widget.destroy()
        
        # Check if this is detection or classification
        is_detection = hasattr(self, 'current_result_type') and self.current_result_type == 'detect'
        
        # Row 1: Loss and Detection Metrics (or Accuracy for classification) - side by side
        row1_frame = tk.Frame(self.plots_content, bg='#f5f5f5')
        row1_frame.pack(fill='x', pady=(0, 15))
        
        # Loss plot (left)
        loss_frame = tk.Frame(row1_frame, bg='white', bd=1, relief='solid')
        loss_frame.pack(side='left', fill='both', expand=True, padx=(0, 7))
        
        fig_loss = create_loss_plot(metrics, figure_size=(5, 3.5))
        canvas_loss = FigureCanvasTkAgg(fig_loss, loss_frame)
        canvas_loss.draw()
        canvas_loss.get_tk_widget().pack(fill='both', expand=True, padx=10, pady=10)
        
        # Right plot: Detection metrics or Accuracy
        right_frame = tk.Frame(row1_frame, bg='white', bd=1, relief='solid')
        right_frame.pack(side='right', fill='both', expand=True, padx=(7, 0))
        
        if is_detection:
            # Detection metrics plot
            from utils.analytics_utils import create_detection_metrics_plot
            fig_right = create_detection_metrics_plot(metrics, figure_size=(5, 3.5))
        else:
            # Accuracy plot for classification
            fig_right = create_accuracy_plot(metrics, figure_size=(5, 3.5))
        
        canvas_right = FigureCanvasTkAgg(fig_right, right_frame)
        canvas_right.draw()
        canvas_right.get_tk_widget().pack(fill='both', expand=True, padx=10, pady=10)
        
        # Row 2: Detection loss breakdown and Learning Rate (for detection) OR Learning Rate and Confusion Matrix (for classification)
        row2_frame = tk.Frame(self.plots_content, bg='#f5f5f5')
        row2_frame.pack(fill='x', pady=(0, 15))
        
        if is_detection and metrics.get('val_box_loss'):
            # Detection loss breakdown (left)
            det_loss_frame = tk.Frame(row2_frame, bg='white', bd=1, relief='solid')
            det_loss_frame.pack(side='left', fill='both', expand=True, padx=(0, 7))
            
            from utils.analytics_utils import create_detection_loss_plot
            fig_det_loss = create_detection_loss_plot(metrics, figure_size=(5, 3.5))
            canvas_det_loss = FigureCanvasTkAgg(fig_det_loss, det_loss_frame)
            canvas_det_loss.draw()
            canvas_det_loss.get_tk_widget().pack(fill='both', expand=True, padx=10, pady=10)
        
        # Learning Rate plot (left for classification, right for detection)
        has_lr = bool(metrics.get('lr'))
        if has_lr:
            lr_frame = tk.Frame(row2_frame, bg='white', bd=1, relief='solid')
            if is_detection and metrics.get('val_box_loss'):
                lr_frame.pack(side='right', fill='both', expand=True, padx=(7, 0))
            else:
                lr_frame.pack(side='left', fill='both', expand=True, padx=(0, 7))
            
            fig_lr = create_learning_rate_plot(metrics, figure_size=(5, 3.5))
            canvas_lr = FigureCanvasTkAgg(fig_lr, lr_frame)
            canvas_lr.draw()
            canvas_lr.get_tk_widget().pack(fill='both', expand=True, padx=10, pady=10)
        
        # Confusion Matrix (right) - only for classification
        has_cm = bool(self.current_train_dir and load_confusion_matrix(self.current_train_dir))
        if has_cm and not is_detection:
            cm_path = load_confusion_matrix(self.current_train_dir)
            cm_frame = tk.Frame(row2_frame, bg='white', bd=1, relief='solid')
            cm_frame.pack(side='right', fill='both', expand=True, padx=(7, 0))
            
            # Title
            tk.Label(cm_frame, text="Confusion Matrix", 
                    font=('Segoe UI', 11, 'bold'),
                    bg='white', fg='#003d7a').pack(pady=(10, 5))
            
            # Load and display image
            try:
                from PIL import Image, ImageTk
                img = Image.open(cm_path)
                
                # Resize to fit in half width
                max_width = 450
                if img.width > max_width:
                    ratio = max_width / img.width
                    new_size = (max_width, int(img.height * ratio))
                    img = img.resize(new_size, Image.Resampling.LANCZOS)
                
                photo = ImageTk.PhotoImage(img)
                
                label = tk.Label(cm_frame, image=photo, bg='white')
                label.image = photo  # Keep reference
                label.pack(padx=10, pady=(0, 10))
            except Exception as e:
                tk.Label(cm_frame, text=f"Failed to load confusion matrix",
                        font=('Segoe UI', 9),
                        bg='white', fg='#666').pack(padx=10, pady=10)
        
        # Row 3: Detection curves (PR, F1, P, R) and Confusion Matrix - only for detection
        if is_detection:
            curves = load_detection_curves(self.current_train_dir) if self.current_train_dir else {}
            cm_path = load_confusion_matrix(self.current_train_dir) if self.current_train_dir else None
            
            if curves:
                # PR Curve and F1 Curve
                if 'pr_curve' in curves or 'f1_curve' in curves:
                    row3_frame = tk.Frame(self.plots_content, bg='#f5f5f5')
                    row3_frame.pack(fill='x', pady=(0, 15))
                    
                    if 'pr_curve' in curves:
                        pr_frame = tk.Frame(row3_frame, bg='white', bd=1, relief='solid')
                        pr_frame.pack(side='left', fill='both', expand=True, padx=(0, 7))
                        
                        tk.Label(pr_frame, text="Precision-Recall Curve", 
                                font=('Segoe UI', 11, 'bold'),
                                bg='white', fg='#003d7a').pack(pady=(10, 5))
                        
                        try:
                            from PIL import Image, ImageTk
                            img = Image.open(curves['pr_curve'])
                            max_width = 450
                            if img.width > max_width:
                                ratio = max_width / img.width
                                new_size = (max_width, int(img.height * ratio))
                                img = img.resize(new_size, Image.Resampling.LANCZOS)
                            photo = ImageTk.PhotoImage(img)
                            label = tk.Label(pr_frame, image=photo, bg='white')
                            label.image = photo
                            label.pack(padx=10, pady=(0, 10))
                        except:
                            pass
                    
                    if 'f1_curve' in curves:
                        f1_frame = tk.Frame(row3_frame, bg='white', bd=1, relief='solid')
                        f1_frame.pack(side='right', fill='both', expand=True, padx=(7, 0))
                        
                        tk.Label(f1_frame, text="F1-Confidence Curve", 
                                font=('Segoe UI', 11, 'bold'),
                                bg='white', fg='#003d7a').pack(pady=(10, 5))
                        
                        try:
                            from PIL import Image, ImageTk
                            img = Image.open(curves['f1_curve'])
                            max_width = 450
                            if img.width > max_width:
                                ratio = max_width / img.width
                                new_size = (max_width, int(img.height * ratio))
                                img = img.resize(new_size, Image.Resampling.LANCZOS)
                            photo = ImageTk.PhotoImage(img)
                            label = tk.Label(f1_frame, image=photo, bg='white')
                            label.image = photo
                            label.pack(padx=10, pady=(0, 10))
                        except:
                            pass
                
                # P Curve and R Curve
                if 'p_curve' in curves or 'r_curve' in curves:
                    row4_frame = tk.Frame(self.plots_content, bg='#f5f5f5')
                    row4_frame.pack(fill='x', pady=(0, 15))
                    
                    if 'p_curve' in curves:
                        p_frame = tk.Frame(row4_frame, bg='white', bd=1, relief='solid')
                        p_frame.pack(side='left', fill='both', expand=True, padx=(0, 7))
                        
                        tk.Label(p_frame, text="Precision-Confidence Curve", 
                                font=('Segoe UI', 11, 'bold'),
                                bg='white', fg='#003d7a').pack(pady=(10, 5))
                        
                        try:
                            from PIL import Image, ImageTk
                            img = Image.open(curves['p_curve'])
                            max_width = 450
                            if img.width > max_width:
                                ratio = max_width / img.width
                                new_size = (max_width, int(img.height * ratio))
                                img = img.resize(new_size, Image.Resampling.LANCZOS)
                            photo = ImageTk.PhotoImage(img)
                            label = tk.Label(p_frame, image=photo, bg='white')
                            label.image = photo
                            label.pack(padx=10, pady=(0, 10))
                        except:
                            pass
                    
                    if 'r_curve' in curves:
                        r_frame = tk.Frame(row4_frame, bg='white', bd=1, relief='solid')
                        r_frame.pack(side='right', fill='both', expand=True, padx=(7, 0))
                        
                        tk.Label(r_frame, text="Recall-Confidence Curve", 
                                font=('Segoe UI', 11, 'bold'),
                                bg='white', fg='#003d7a').pack(pady=(10, 5))
                        
                        try:
                            from PIL import Image, ImageTk
                            img = Image.open(curves['r_curve'])
                            max_width = 450
                            if img.width > max_width:
                                ratio = max_width / img.width
                                new_size = (max_width, int(img.height * ratio))
                                img = img.resize(new_size, Image.Resampling.LANCZOS)
                            photo = ImageTk.PhotoImage(img)
                            label = tk.Label(r_frame, image=photo, bg='white')
                            label.image = photo
                            label.pack(padx=10, pady=(0, 10))
                        except:
                            pass
            
            # Confusion Matrix and Labels distribution in 2-column layout
            labels_path = load_labels_plot(self.current_train_dir) if self.current_train_dir else None
            if cm_path or labels_path:
                row5_frame = tk.Frame(self.plots_content, bg='#f5f5f5')
                row5_frame.pack(fill='x', pady=(0, 15))
                
                # Confusion Matrix (left)
                if cm_path:
                    cm_frame = tk.Frame(row5_frame, bg='white', bd=1, relief='solid')
                    cm_frame.pack(side='left', fill='both', expand=True, padx=(0, 7))
                    
                    tk.Label(cm_frame, text="Confusion Matrix", 
                            font=('Segoe UI', 11, 'bold'),
                            bg='white', fg='#003d7a').pack(pady=(10, 5))
                    
                    try:
                        from PIL import Image, ImageTk
                        img = Image.open(cm_path)
                        max_width = 450
                        if img.width > max_width:
                            ratio = max_width / img.width
                            new_size = (max_width, int(img.height * ratio))
                            img = img.resize(new_size, Image.Resampling.LANCZOS)
                        photo = ImageTk.PhotoImage(img)
                        label = tk.Label(cm_frame, image=photo, bg='white')
                        label.image = photo
                        label.pack(padx=10, pady=(0, 10))
                    except:
                        pass
                
                # Labels distribution (right)
                if labels_path:
                    labels_frame = tk.Frame(row5_frame, bg='white', bd=1, relief='solid')
                    labels_frame.pack(side='right', fill='both', expand=True, padx=(7, 0))
                    
                    tk.Label(labels_frame, text="Labels Distribution", 
                            font=('Segoe UI', 11, 'bold'),
                            bg='white', fg='#003d7a').pack(pady=(10, 5))
                    
                    try:
                        from PIL import Image, ImageTk
                        img = Image.open(labels_path)
                        max_width = 450
                        if img.width > max_width:
                            ratio = max_width / img.width
                            new_size = (max_width, int(img.height * ratio))
                            img = img.resize(new_size, Image.Resampling.LANCZOS)
                        photo = ImageTk.PhotoImage(img)
                        label = tk.Label(labels_frame, image=photo, bg='white')
                        label.image = photo
                        label.pack(padx=10, pady=(0, 10))
                    except:
                        pass
    
    def export_summary(self):
        """Export metrics summary to file"""
        if not self.current_metrics:
            Dialog.show_warning(self, "No Data", "Please select a training result first")
            return
        
        # Ask for save location
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Export Metrics Summary"
        )
        
        if not file_path:
            return
        
        # Export
        success = export_metrics_summary(self.current_metrics, file_path)
        
        if success:
            Dialog.show_info(self, "Success", f"Metrics exported to:\n{file_path}")
        else:
            Dialog.show_error(self, "Error", "Failed to export metrics")
    
    def display_training_samples(self):
        """Display training sample images"""
        # Clear previous samples
        for widget in self.samples_frame.winfo_children():
            widget.destroy()
        
        try:
            # Check for validation batch images
            val_labels = self.current_train_dir / "val_batch0_labels.jpg"
            val_pred = self.current_train_dir / "val_batch0_pred.jpg"
            
            if val_labels.exists() and val_pred.exists():
                # Container with border
                container = tk.Frame(self.samples_frame, bg='white', bd=1, relief='solid')
                container.pack(fill='x')
                
                # Title
                tk.Label(container, text="Validation Samples", 
                        font=('Segoe UI', 12, 'bold'),
                        bg='white', fg='#003d7a').pack(pady=(10, 5))
                
                # Create two columns
                cols_frame = tk.Frame(container, bg='white')
                cols_frame.pack(fill='x', padx=10, pady=(0, 10))
                
                # Left: Ground Truth
                left_frame = tk.Frame(cols_frame, bg='white')
                left_frame.pack(side='left', fill='both', expand=True, padx=(0, 5))
                
                tk.Label(left_frame, text="Ground Truth", 
                        font=('Segoe UI', 10, 'bold'),
                        bg='white', fg='#666').pack(pady=(0, 5))
                
                img_labels = Image.open(val_labels)
                max_width = 450
                if img_labels.width > max_width:
                    ratio = max_width / img_labels.width
                    new_size = (max_width, int(img_labels.height * ratio))
                    img_labels = img_labels.resize(new_size, Image.Resampling.LANCZOS)
                
                photo_labels = ImageTk.PhotoImage(img_labels)
                label_widget = tk.Label(left_frame, image=photo_labels, bg='white')
                label_widget.image = photo_labels
                label_widget.pack()
                
                # Right: Predictions
                right_frame = tk.Frame(cols_frame, bg='white')
                right_frame.pack(side='right', fill='both', expand=True, padx=(5, 0))
                
                tk.Label(right_frame, text="Predictions", 
                        font=('Segoe UI', 10, 'bold'),
                        bg='white', fg='#666').pack(pady=(0, 5))
                
                img_pred = Image.open(val_pred)
                if img_pred.width > max_width:
                    ratio = max_width / img_pred.width
                    new_size = (max_width, int(img_pred.height * ratio))
                    img_pred = img_pred.resize(new_size, Image.Resampling.LANCZOS)
                
                photo_pred = ImageTk.PhotoImage(img_pred)
                pred_widget = tk.Label(right_frame, image=photo_pred, bg='white')
                pred_widget.image = photo_pred
                pred_widget.pack()
                
        except Exception as e:
            pass  # Silently fail if samples not available
    
    def _run_in_background(self, work, done, busy_button=None, busy_text='Processing...'):
        """
        Jalankan fungsi berat di thread terpisah agar GUI tidak freeze / "Not Responding".

        - work(): dieksekusi di worker thread. TIDAK BOLEH menyentuh widget Tk.
                  Boleh me-load model, inferensi, dan menulis file/plot (sudah thread-safe).
        - done(result, error): dipanggil di MAIN thread (via after) setelah selesai.

        Hanya satu analisis boleh berjalan pada satu waktu (mencegah dua inferensi
        mengakses model yang sama secara bersamaan dan menulis file beradu).
        """
        import threading

        if getattr(self, '_analysis_busy', False):
            Dialog.show_warning(self, "Sedang Berjalan",
                                "Analisis lain sedang berjalan.\nTunggu sampai selesai dulu.")
            return

        self._analysis_busy = True
        if busy_button is not None:
            try:
                busy_button.config(state='disabled', text=busy_text)
            except Exception:
                pass

        def runner():
            try:
                res = work()
                err = None
            except Exception as exc:  # noqa: BLE001 - diteruskan ke main thread
                res, err = None, exc

            def finish():
                self._analysis_busy = False
                done(res, err)

            self.after(0, finish)

        threading.Thread(target=runner, daemon=True).start()

    def _compute_confidence(self, model_path, dataset_dir, output_dir):
        """
        Hitung analisis confidence (inferensi + statistik + plot). TANPA Tk.

        Dipakai oleh tombol Confidence Analysis maupun Generate All. Dijalankan
        di worker thread, jadi semua plot memakai figure Agg yang thread-safe.
        Mengembalikan (stats, jumlah_sampel, daftar_file).
        """
        from utils.analysis_tools import _load_model
        from utils.confidence_analysis import (
            analyze_confidence_distribution,
            plot_confidence_histogram,
            compare_formulas,
            ablation_study,
            plot_ablation_ranges,
        )

        # Kumpulkan data validasi
        validation_data = []
        for class_dir in dataset_dir.iterdir():
            if class_dir.is_dir():
                class_name = class_dir.name
                for img_path in class_dir.glob('*.jpg'):
                    validation_data.append((str(img_path), class_name))
                for img_path in class_dir.glob('*.png'):
                    validation_data.append((str(img_path), class_name))

        if not validation_data:
            raise ValueError(f"Tidak ada citra validasi di {dataset_dir}")

        model = _load_model(model_path)

        confidences = []
        categories = []
        for img_path, _true_label in validation_data:
            result = model(img_path, verbose=False)[0]
            probs = result.probs
            confidences.append(float(probs.top1conf))
            categories.append(result.names[int(probs.top1)])

        stats = analyze_confidence_distribution(confidences, categories)

        output_dir.mkdir(parents=True, exist_ok=True)

        stats_file = output_dir / "confidence_statistics.txt"
        with open(stats_file, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("CONFIDENCE SCORE ANALYSIS - VALIDATION DATASET\n")
            f.write("=" * 60 + "\n\n")
            f.write("OVERALL STATISTICS\n")
            f.write("-" * 60 + "\n")
            f.write(f"Mean:     {stats['overall']['mean']:.4f}\n")
            f.write(f"Median:   {stats['overall']['median']:.4f}\n")
            f.write(f"Std Dev:  {stats['overall']['std']:.4f}\n")
            f.write(f"Min:      {stats['overall']['min']:.4f}\n")
            f.write(f"Max:      {stats['overall']['max']:.4f}\n\n")
            f.write("DISTRIBUTION BY RANGE\n")
            f.write("-" * 60 + "\n")
            f.write(f"conf >= 0.9:        {stats['distribution']['very_high']:4d} samples ({stats['percentages']['very_high']:.1f}%)\n")
            f.write(f"0.8 <= conf < 0.9:  {stats['distribution']['high']:4d} samples ({stats['percentages']['high']:.1f}%)\n")
            f.write(f"0.7 <= conf < 0.8:  {stats['distribution']['medium']:4d} samples ({stats['percentages']['medium']:.1f}%)\n")
            f.write(f"conf < 0.7:         {stats['distribution']['low']:4d} samples ({stats['percentages']['low']:.1f}%)\n\n")
            f.write("PER-CLASS STATISTICS\n")
            f.write("-" * 60 + "\n")
            for class_name, class_stats in stats['per_class'].items():
                f.write(f"\n{class_name.upper()}:\n")
                f.write(f"  Mean:   {class_stats['mean']:.4f}\n")
                f.write(f"  Median: {class_stats['median']:.4f}\n")
                f.write(f"  Min:    {class_stats['min']:.4f}\n")
                f.write(f"  Max:    {class_stats['max']:.4f}\n")

        plot_confidence_histogram(confidences, save_path=str(output_dir / "confidence_histogram.png"))

        with open(output_dir / "formula_comparison.txt", 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("FORMULA COMPARISON - KOTOR SEDANG (w=2)\n")
            f.write("=" * 80 + "\n\n")
            f.write(compare_formulas(2, [0.72, 0.75, 0.80, 0.85, 0.90, 0.95]).to_string(index=False))

        with open(output_dir / "ablation_study.txt", 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("ABLATION STUDY - ALPHA PARAMETER OPTIMIZATION\n")
            f.write("=" * 80 + "\n\n")
            f.write(ablation_study(2, conf_min=0.7, conf_max=1.0).to_string(index=False))

        plot_ablation_ranges(save_path=str(output_dir / "ablation_ranges.png"))

        files = [
            'confidence_histogram.png', 'confidence_statistics.txt',
            'formula_comparison.txt', 'ablation_study.txt', 'ablation_ranges.png',
        ]
        return stats, len(confidences), files

    def generate_confidence_analysis(self):
        """Generate confidence analysis (berjalan di background agar UI tidak freeze)."""
        if not self.current_train_dir:
            Dialog.show_warning(self, "No Data", "Please select a training result first")
            return

        if hasattr(self, 'current_result_type') and self.current_result_type != 'classify':
            Dialog.show_warning(self, "Wrong Model Type",
                                "Confidence analysis is only available for classification models.\n\n"
                                "Please select a classification training result.")
            return

        model_path = self.current_train_dir / "weights" / "best.pt"
        if not model_path.exists():
            Dialog.show_error(self, "Error", f"Model not found:\n{model_path}")
            return

        training_dir = Path(__file__).parent.parent
        dataset_dir = training_dir / "dataset" / "classification" / "val"
        output_dir = training_dir / "analysis_output"

        if not dataset_dir.exists():
            Dialog.show_error(self, "Error",
                              f"Validation dataset not found:\n{dataset_dir}\n\n"
                              f"Expected structure:\n"
                              f"dataset/classification/val/class_name/*.jpg")
            return

        response = Dialog.show_confirm(self, "Generate Confidence Analysis",
                                       f"This will:\n"
                                       f"1. Run inference on validation dataset\n"
                                       f"2. Analyze confidence distribution\n"
                                       f"3. Generate histogram and plots\n"
                                       f"4. Save results to training/analysis_output/\n\n"
                                       f"Model: {self.current_train_dir.name}\n"
                                       f"Dataset: {dataset_dir}\n\n"
                                       f"This may take a few minutes. Continue?")
        if not response:
            return

        def work():
            return self._compute_confidence(model_path, dataset_dir, output_dir)

        def done(result, err):
            self.confidence_btn.config(state='normal', text='📊 Generate Confidence Analysis')
            if err is not None:
                Dialog.show_error(self, "Error", f"Failed to generate confidence analysis:\n\n{err}")
                return
            stats, n, files = result
            self.show_reports_result(
                "✅ Confidence Analysis",
                f"Confidence analysis selesai!\n\n"
                f"Total sampel: {n}\n"
                f"Mean confidence: {stats['overall']['mean']:.4f}\n"
                f"Sampel conf >= 0.9: {stats['percentages']['very_high']:.1f}%\n\n"
                f"Files saved to: training/analysis_output/",
                files)

        self._run_in_background(work, done, self.confidence_btn, 'Processing...')

    
    def setup_reports_section(self):
        """Setup generate reports section (from analysis_page)"""
        self.reports_section = tk.Frame(self.content_container, bg='#f5f5f5')
        
        # Content area with THREE columns
        content = tk.Frame(self.reports_section, bg='#f5f5f5')
        content.pack(fill='both', expand=True)
        
        # Left panel - Model selection (narrower)
        left_panel = tk.Frame(content, bg='#f5f5f5', width=280)
        left_panel.pack(side='left', fill='y', padx=(0, 10))
        left_panel.pack_propagate(False)
        
        self.setup_reports_left_panel(left_panel)
        
        # Middle panel - Buttons only
        middle_panel = tk.Frame(content, bg='#f5f5f5', width=280)
        middle_panel.pack(side='left', fill='y', padx=(0, 10))
        middle_panel.pack_propagate(False)
        
        self.setup_reports_middle_panel(middle_panel)
        
        # Right panel - Results display
        right_panel = tk.Frame(content, bg='#f5f5f5')
        right_panel.pack(side='left', fill='both', expand=True)
        
        self.setup_reports_right_panel(right_panel)
    
    def setup_reports_left_panel(self, parent):
        """Setup left panel for reports - Model selection"""
        # Info
        info_frame = tk.Frame(parent, bg='#e3f2fd', bd=1, relief='solid')
        info_frame.pack(fill='x', pady=(0, 15))
        
        tk.Label(info_frame, text="ℹ️ Pilih model Detection DAN Classification untuk two-stage analysis", 
                font=('Segoe UI', 9),
                bg='#e3f2fd', fg='#1976d2',
                wraplength=250, justify='left').pack(padx=10, pady=8)
        
        # Detection models section (no label)
        self.detection_container = tk.Frame(parent, bg='#f5f5f5')
        self.detection_container.pack(fill='x', pady=(0, 10))
        
        # Classification models section (no label)
        self.classification_container = tk.Frame(parent, bg='#f5f5f5')
        self.classification_container.pack(fill='x', pady=(0, 10))
        
        # Load models
        self.load_models_for_reports()
    
    def setup_reports_middle_panel(self, parent):
        """Setup middle panel - Analysis buttons only"""
        # Buttons container
        buttons_frame = tk.Frame(parent, bg='white', bd=1, relief='solid')
        buttons_frame.pack(fill='both', expand=True)
        
        buttons_inner = tk.Frame(buttons_frame, bg='white')
        buttons_inner.pack(fill='both', expand=True, padx=15, pady=15)
        
        # Confidence Analysis button
        self.generate_btn = Button(buttons_inner, 
                                   text="📊 Confidence Analysis", 
                                   style='outline',
                                   command=self.generate_confidence_analysis_report)
        self.generate_btn.pack(fill='x', pady=(0, 8))
        self.generate_btn.config(state='disabled')
        
        # Confusion Matrix button
        self.cm_btn_report = Button(buttons_inner, 
                            text="📈 Confusion Matrix", 
                            style='outline',
                            command=self.generate_confusion_matrix_report)
        self.cm_btn_report.pack(fill='x', pady=(0, 8))
        self.cm_btn_report.config(state='disabled')
        
        # Error Analysis button
        self.error_btn_report = Button(buttons_inner, 
                               text="🔍 Error Analysis", 
                               style='outline',
                               command=self.generate_error_analysis_report)
        self.error_btn_report.pack(fill='x', pady=(0, 8))
        self.error_btn_report.config(state='disabled')
        
        # Speed Test button
        self.speed_btn_report = Button(buttons_inner, 
                               text="⚡ Inference Speed Test", 
                               style='outline',
                               command=self.generate_speed_test_report)
        self.speed_btn_report.pack(fill='x', pady=(0, 8))
        self.speed_btn_report.config(state='disabled')
        
        # Training Curves button
        self.curves_btn_report = Button(buttons_inner, 
                                text="📉 Training Curves", 
                                style='outline',
                                command=self.generate_training_curves_report)
        self.curves_btn_report.pack(fill='x', pady=(0, 8))
        self.curves_btn_report.config(state='disabled')
        
        # Per-Class Performance button
        self.perclass_btn_report = Button(buttons_inner, 
                                  text="📊 Per-Class Performance", 
                                  style='outline',
                                  command=self.generate_per_class_performance_report)
        self.perclass_btn_report.pack(fill='x', pady=(0, 8))
        self.perclass_btn_report.config(state='disabled')
        
        # Training Report button
        self.report_btn_report = Button(buttons_inner, 
                                text="📋 Training Report", 
                                style='outline',
                                command=self.generate_training_report_report)
        self.report_btn_report.pack(fill='x', pady=(0, 8))
        self.report_btn_report.config(state='disabled')
        
        # Separator
        tk.Frame(buttons_inner, bg='#e0e0e0', height=1).pack(fill='x', pady=15)
        
        # Generate All button (primary style)
        self.all_btn_report = Button(buttons_inner, 
                             text="🎯 Generate All", 
                             style='primary',
                             command=self.generate_all_analysis_report)
        self.all_btn_report.pack(fill='x', pady=(0, 8))
        self.all_btn_report.config(state='disabled')
        
        # Status label at bottom
        self.status_label_report = tk.Label(buttons_inner, 
                                     text="Pilih model classification", 
                                     font=('Segoe UI', 8, 'italic'),
                                     bg='white', fg='#999')
        self.status_label_report.pack(anchor='w', pady=(15, 0))
    

    
    def setup_reports_right_panel(self, parent):
        """Setup right panel for reports - Results display"""
        # Create scrollable results area
        canvas = tk.Canvas(parent, bg='#f5f5f5', highlightthickness=0)
        scrollbar = tk.Scrollbar(parent, orient='vertical', command=canvas.yview)
        
        self.results_frame_report = tk.Frame(canvas, bg='#f5f5f5')
        
        # Create window and store reference
        canvas_window = canvas.create_window((0, 0), window=self.results_frame_report, anchor='nw')
        
        # Configure scrollregion when frame changes
        def on_frame_configure(event):
            canvas.configure(scrollregion=canvas.bbox('all'))
        
        # Configure window width when canvas changes
        def on_canvas_configure(event):
            canvas.itemconfig(canvas_window, width=event.width)
        
        self.results_frame_report.bind('<Configure>', on_frame_configure)
        canvas.bind('<Configure>', on_canvas_configure)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas and scrollbar
        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Mouse wheel scrolling — gated dengan Enter/Leave seperti area scroll lain.
        # Tanpa gating, bind_all permanen ini akan terhapus oleh unbind_all() milik
        # panel scroll lain, sehingga wheel mati di panel ini (harus drag scrollbar).
        self.reports_canvas = canvas
        self._reports_wheel_bound = False

        def on_reports_mousewheel(event):
            if scrollbar.winfo_ismapped():
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        def on_reports_enter(event):
            if not self._reports_wheel_bound:
                self.bind_all("<MouseWheel>", on_reports_mousewheel)
                self._reports_wheel_bound = True

        def on_reports_leave(event):
            # Jangan lepas binding jika pointer hanya pindah ke widget anak
            # (kartu file) yang masih di dalam panel ini.
            try:
                x, y = self.winfo_pointerxy()
                under = self.winfo_containing(x, y)
                if under is not None:
                    pu, pp = str(under), str(parent)
                    if pu == pp or pu.startswith(pp + '.'):
                        return
            except Exception:
                pass
            if self._reports_wheel_bound:
                self.unbind_all("<MouseWheel>")
                self._reports_wheel_bound = False

        parent.bind("<Enter>", on_reports_enter)
        parent.bind("<Leave>", on_reports_leave)
        canvas.bind("<Enter>", on_reports_enter)

        # Initial empty state
        self.show_reports_empty_state()
    
    def show_reports_empty_state(self):
        """Show empty state in results panel"""
        # Clear previous
        for widget in self.results_frame_report.winfo_children():
            widget.destroy()
        
        # Empty state card
        empty_card = tk.Frame(self.results_frame_report, bg='white', bd=1, relief='solid')
        empty_card.pack(fill='both', expand=True, padx=5, pady=5)
        
        empty_content = tk.Frame(empty_card, bg='white')
        empty_content.pack(fill='both', expand=True, padx=40, pady=40)
        
        tk.Label(empty_content, text='📊',
                font=('Segoe UI', 48),
                bg='white', fg='#ccc').pack(pady=(0, 20))
        
        tk.Label(empty_content, text='Pilih analisis dari panel tengah',
                font=('Segoe UI', 12),
                bg='white', fg='#666').pack(pady=(0, 10))
        
        tk.Label(empty_content, text='Hasil analisis akan ditampilkan di sini',
                font=('Segoe UI', 10),
                bg='white', fg='#999').pack()
    
    def show_reports_result(self, title, content_text, files_generated=None):
        """Show analysis result in results panel"""
        # Clear previous
        for widget in self.results_frame_report.winfo_children():
            widget.destroy()
        
        # Result card
        result_card = tk.Frame(self.results_frame_report, bg='white', bd=1, relief='solid')
        result_card.pack(fill='both', expand=True, padx=5, pady=5)
        
        result_content = tk.Frame(result_card, bg='white')
        result_content.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Title
        tk.Label(result_content, text=title,
                font=('Segoe UI', 14, 'bold'),
                bg='white', fg='#003d7a').pack(anchor='w', pady=(0, 15))
        
        # Content
        tk.Label(result_content, text=content_text,
                font=('Segoe UI', 10),
                bg='white', fg='#333',
                justify='left', wraplength=600).pack(anchor='w', pady=(0, 15))
        
        # Files generated (if any)
        if files_generated:
            tk.Label(result_content, text='Files Generated:',
                    font=('Segoe UI', 10, 'bold'),
                    bg='white', fg='#003d7a').pack(anchor='w', pady=(10, 2))
            tk.Label(result_content, text='Klik file untuk pratinjau',
                    font=('Segoe UI', 8, 'italic'),
                    bg='white', fg='#888').pack(anchor='w', pady=(0, 5))

            for file in files_generated:
                file_frame = tk.Frame(result_content, bg='#f8f9fa', bd=1,
                                      relief='solid', cursor='hand2')
                file_frame.pack(fill='x', pady=(0, 5))

                lbl = tk.Label(file_frame, text=f'📄 {file}',
                               font=('Segoe UI', 9),
                               bg='#f8f9fa', fg='#333', cursor='hand2')
                lbl.pack(anchor='w', padx=10, pady=5)

                # Klik baris -> buka pratinjau
                handler = (lambda fn: (lambda e: self._open_result_file(fn)))(file)
                file_frame.bind('<Button-1>', handler)
                lbl.bind('<Button-1>', handler)

                # Efek hover untuk menandai baris bisa diklik
                def _on_enter(_e, fr=file_frame, l=lbl):
                    fr.config(bg='#e3f2fd')
                    l.config(bg='#e3f2fd')

                def _on_leave(_e, fr=file_frame, l=lbl):
                    fr.config(bg='#f8f9fa')
                    l.config(bg='#f8f9fa')

                file_frame.bind('<Enter>', _on_enter)
                file_frame.bind('<Leave>', _on_leave)
                lbl.bind('<Enter>', _on_enter)
                lbl.bind('<Leave>', _on_leave)
        
        # Output location
        tk.Label(result_content, text='\n💾 Output: training/analysis_output/',
                font=('Segoe UI', 9, 'italic'),
                bg='white', fg='#666').pack(anchor='w', pady=(15, 0))

    def _open_result_file(self, filename):
        """Buka pratinjau file hasil: gambar -> popup gambar, teks -> popup teks."""
        import os
        path = Path(__file__).parent.parent / "analysis_output" / filename
        if not path.exists():
            Dialog.show_error(self, "File tidak ditemukan", f"{path}")
            return
        ext = path.suffix.lower()
        if ext in ('.png', '.jpg', '.jpeg', '.bmp', '.gif'):
            self._show_image_popup(path)
        elif ext in ('.txt', '.csv', '.json', '.log', '.md'):
            self._show_text_popup(path)
        else:
            try:
                os.startfile(str(path))  # fallback ke aplikasi default
            except Exception as e:
                Dialog.show_error(self, "Error", f"Tidak bisa membuka file:\n{e}")

    def _make_popup(self, title, width=920, height=700):
        """Buat jendela popup bertema UGM (flat) dan kembalikan (window, body_frame)."""
        win = tk.Toplevel(self)
        win.title(title)
        win.configure(bg='white')
        try:
            win.transient(self.winfo_toplevel())
        except Exception:
            pass
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        x, y = max(0, (sw - width) // 2), max(0, (sh - height) // 2)
        win.geometry(f"{width}x{height}+{x}+{y}")

        header = tk.Frame(win, bg='#003d7a', height=46)
        header.pack(fill='x')
        header.pack_propagate(False)
        tk.Label(header, text=title, font=('Segoe UI', 12, 'bold'),
                 bg='#003d7a', fg='white').pack(side='left', padx=15)

        body = tk.Frame(win, bg='white')
        body.pack(fill='both', expand=True)
        return win, body

    def _show_image_popup(self, path):
        """Tampilkan gambar hasil di popup (diskalakan agar muat), plus tombol buka eksternal."""
        import os
        try:
            from PIL import Image, ImageTk
        except ImportError:
            os.startfile(str(path))
            return

        try:
            img = Image.open(path)
        except Exception as e:
            Dialog.show_error(self, "Error", f"Gagal memuat gambar:\n{e}")
            return

        win, body = self._make_popup(path.name)
        orig_w, orig_h = img.size
        max_w, max_h = 880, 560
        scale = min(max_w / orig_w, max_h / orig_h, 1.0)
        disp = img.resize((max(1, int(orig_w * scale)), max(1, int(orig_h * scale))),
                          Image.LANCZOS)
        photo = ImageTk.PhotoImage(disp)

        img_label = tk.Label(body, image=photo, bg='white')
        img_label.image = photo  # simpan referensi agar tidak di-GC
        img_label.pack(padx=10, pady=(12, 4))

        tk.Label(body, text=f"{orig_w}×{orig_h} px — {path.name}",
                 font=('Segoe UI', 9), bg='white', fg='#666').pack()

        btnbar = tk.Frame(body, bg='white')
        btnbar.pack(pady=12)
        Button(btnbar, text="Buka di aplikasi default", style='outline',
               command=lambda: os.startfile(str(path))).pack(side='left', padx=5)
        Button(btnbar, text="Tutup", style='primary',
               command=win.destroy).pack(side='left', padx=5)

    def _show_text_popup(self, path):
        """Tampilkan isi file teks di popup dengan scrollbar (monospace)."""
        import os
        win, body = self._make_popup(path.name, width=840, height=660)

        text_wrap = tk.Frame(body, bg='white')
        text_wrap.pack(fill='both', expand=True, padx=10, pady=10)

        txt = tk.Text(text_wrap, wrap='none', font=('Consolas', 9),
                      bg='#f8f9fa', fg='#222', bd=1, relief='solid')
        ys = tk.Scrollbar(text_wrap, orient='vertical', command=txt.yview)
        xs = tk.Scrollbar(body, orient='horizontal', command=txt.xview)
        txt.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        ys.pack(side='right', fill='y')
        txt.pack(side='left', fill='both', expand=True)
        xs.pack(fill='x', padx=10)

        try:
            content = path.read_text(encoding='utf-8')
        except Exception as e:
            content = f"(gagal membaca file: {e})"
        txt.insert('1.0', content)
        txt.config(state='disabled')

        btnbar = tk.Frame(body, bg='white')
        btnbar.pack(pady=10)
        Button(btnbar, text="Buka di aplikasi default", style='outline',
               command=lambda: os.startfile(str(path))).pack(side='left', padx=5)
        Button(btnbar, text="Tutup", style='primary',
               command=win.destroy).pack(side='left', padx=5)

    def load_models_for_reports(self):
        """Load both detection and classification models for reports"""
        # Clear previous
        for widget in self.detection_container.winfo_children():
            widget.destroy()
        for widget in self.classification_container.winfo_children():
            widget.destroy()
        
        results = get_training_results()
        
        # Filter models
        detection_models = [r for r in results if r.get('type') == 'detect']
        classification_models = [r for r in results if r.get('type') == 'classify']
        
        # Create detection model cards
        if not detection_models:
            empty_label = tk.Label(self.detection_container, 
                                  text="Tidak ada model detection",
                                  font=('Segoe UI', 9, 'italic'),
                                  bg='#f5f5f5', fg='#999')
            empty_label.pack(pady=10)
        else:
            for model in detection_models:
                self.create_detection_model_card_report(model)
        
        # Create classification model cards
        if not classification_models:
            empty_label = tk.Label(self.classification_container, 
                                  text="Tidak ada model classification",
                                  font=('Segoe UI', 9, 'italic'),
                                  bg='#f5f5f5', fg='#999')
            empty_label.pack(pady=10)
        else:
            for model in classification_models:
                self.create_classification_model_card_report(model)
    
    def create_detection_model_card_report(self, model):
        """Create a card for detection model"""
        card = tk.Frame(self.detection_container, bg='white', 
                       bd=1, relief='solid', cursor='hand2')
        card.pack(fill='x', pady=(0, 5))
        
        content = tk.Frame(card, bg='white')
        content.pack(fill='x', padx=10, pady=8)
        
        name_label = tk.Label(content, text=model['name'], 
                             font=('Segoe UI', 10),
                             bg='white', fg='#003d7a',
                             anchor='w')
        name_label.pack(fill='x')
        
        badge = tk.Label(content, text="Detection", 
                        font=('Segoe UI', 7),
                        bg='#007bff', fg='white',
                        padx=6, pady=1)
        badge.pack(anchor='w', pady=(3, 0))
        
        card.bind('<Button-1>', lambda e, m=model: self.select_detection_model_report(card, m))
        content.bind('<Button-1>', lambda e, m=model: self.select_detection_model_report(card, m))
        name_label.bind('<Button-1>', lambda e, m=model: self.select_detection_model_report(card, m))
        badge.bind('<Button-1>', lambda e, m=model: self.select_detection_model_report(card, m))
        
        card.model = model
    
    def create_classification_model_card_report(self, model):
        """Create a card for classification model"""
        card = tk.Frame(self.classification_container, bg='white', 
                       bd=1, relief='solid', cursor='hand2')
        card.pack(fill='x', pady=(0, 5))
        
        content = tk.Frame(card, bg='white')
        content.pack(fill='x', padx=10, pady=8)
        
        name_label = tk.Label(content, text=model['name'], 
                             font=('Segoe UI', 10),
                             bg='white', fg='#003d7a',
                             anchor='w')
        name_label.pack(fill='x')
        
        badge = tk.Label(content, text="Classification", 
                        font=('Segoe UI', 7),
                        bg='#28a745', fg='white',
                        padx=6, pady=1)
        badge.pack(anchor='w', pady=(3, 0))
        
        card.bind('<Button-1>', lambda e, m=model: self.select_classification_model_report(card, m))
        content.bind('<Button-1>', lambda e, m=model: self.select_classification_model_report(card, m))
        name_label.bind('<Button-1>', lambda e, m=model: self.select_classification_model_report(card, m))
        badge.bind('<Button-1>', lambda e, m=model: self.select_classification_model_report(card, m))
        
        card.model = model
    
    def select_detection_model_report(self, card, model):
        """Select a detection model for reports"""
        if self.selected_detection_card:
            self.selected_detection_card.configure(bg='white', bd=1)
            for child in self.selected_detection_card.winfo_children():
                child.configure(bg='white')
                for subchild in child.winfo_children():
                    if isinstance(subchild, tk.Label):
                        if 'Detection' in subchild.cget('text'):
                            subchild.configure(bg='#007bff')
                        else:
                            subchild.configure(bg='white')
        
        card.configure(bg='#e6f2ff', bd=2)
        for child in card.winfo_children():
            child.configure(bg='#e6f2ff')
            for subchild in child.winfo_children():
                if isinstance(subchild, tk.Label):
                    if 'Detection' in subchild.cget('text'):
                        subchild.configure(bg='#007bff')
                    else:
                        subchild.configure(bg='#e6f2ff')
        
        self.selected_detection_card = card
        self.selected_detection_model = model
        self.update_report_button_states()
    
    def select_classification_model_report(self, card, model):
        """Select a classification model for reports"""
        if self.selected_classification_card:
            self.selected_classification_card.configure(bg='white', bd=1)
            for child in self.selected_classification_card.winfo_children():
                child.configure(bg='white')
                for subchild in child.winfo_children():
                    if isinstance(subchild, tk.Label):
                        if 'Classification' in subchild.cget('text'):
                            subchild.configure(bg='#28a745')
                        else:
                            subchild.configure(bg='white')
        
        card.configure(bg='#e6f2ff', bd=2)
        for child in card.winfo_children():
            child.configure(bg='#e6f2ff')
            for subchild in child.winfo_children():
                if isinstance(subchild, tk.Label):
                    if 'Classification' in subchild.cget('text'):
                        subchild.configure(bg='#28a745')
                    else:
                        subchild.configure(bg='#e6f2ff')
        
        self.selected_classification_card = card
        self.selected_classification_model = model
        self.update_report_button_states()
    
    def update_report_button_states(self):
        """Update button states based on model selection"""
        if self.selected_classification_model:
            self.generate_btn.config(state='normal')
            self.cm_btn_report.config(state='normal')
            self.error_btn_report.config(state='normal')
            self.speed_btn_report.config(state='normal')
            self.curves_btn_report.config(state='normal')
            self.perclass_btn_report.config(state='normal')
            self.report_btn_report.config(state='normal')
            self.all_btn_report.config(state='normal')
            
            status_text = f"✓ {self.selected_classification_model['name']}"
            if self.selected_detection_model:
                status_text += f" | {self.selected_detection_model['name']}"
            self.status_label_report.config(text=status_text, fg='#28a745', font=('Segoe UI', 8, 'italic'))
        else:
            self.generate_btn.config(state='disabled')
            self.cm_btn_report.config(state='disabled')
            self.error_btn_report.config(state='disabled')
            self.speed_btn_report.config(state='disabled')
            self.curves_btn_report.config(state='disabled')
            self.perclass_btn_report.config(state='disabled')
            self.report_btn_report.config(state='disabled')
            self.all_btn_report.config(state='disabled')
            self.status_label_report.config(text="Pilih model classification", fg='#999', font=('Segoe UI', 8, 'italic'))
    
    # Report generation methods (delegate to existing methods from analysis_page)
    def generate_confidence_analysis_report(self):
        """Confidence analysis dari panel Generate Reports (pakai model yang dipilih di panel ini)."""
        if not self.selected_classification_model:
            return

        training_dir = Path(__file__).parent.parent
        model_name = self.selected_classification_model['name']
        model_path = training_dir / "runs" / "classify" / model_name / "weights" / "best.pt"
        dataset_dir = training_dir / "dataset" / "classification" / "val"
        output_dir = training_dir / "analysis_output"

        if not model_path.exists():
            Dialog.show_error(self, "Error", f"Model not found:\n{model_path}")
            return
        if not dataset_dir.exists():
            Dialog.show_error(self, "Error", f"Validation dataset not found:\n{dataset_dir}")
            return

        response = Dialog.show_confirm(self, "Generate Confidence Analysis",
                                       f"Analisis distribusi confidence pada data validasi?\n\n"
                                       f"Model: {model_name}\n"
                                       f"Output: training/analysis_output/")
        if not response:
            return

        def work():
            return self._compute_confidence(model_path, dataset_dir, output_dir)

        def done(result, err):
            self.generate_btn.config(state='normal', text='📊 Confidence Analysis')
            if err is not None:
                Dialog.show_error(self, "Error", f"Failed to generate confidence analysis:\n\n{err}")
                return
            stats, n, files = result
            self.show_reports_result(
                "✅ Confidence Analysis",
                f"Confidence analysis selesai!\n\n"
                f"Total sampel: {n}\n"
                f"Mean confidence: {stats['overall']['mean']:.4f}\n"
                f"Sampel conf >= 0.9: {stats['percentages']['very_high']:.1f}%\n\n"
                f"Files saved to: training/analysis_output/",
                files)

        self._run_in_background(work, done, self.generate_btn, 'Processing...')
    
    def generate_confusion_matrix_report(self):
        """Generate confusion matrix analysis"""
        if not self.selected_classification_model:
            return
        
        try:
            from utils.analysis_tools import generate_confusion_matrix_analysis
            
            # Get paths
            training_dir = Path(__file__).parent.parent
            model_name = self.selected_classification_model['name']
            model_path = training_dir / "runs" / "classify" / model_name / "weights" / "best.pt"
            val_dataset_dir = training_dir / "dataset" / "classification" / "val"
            output_dir = training_dir / "analysis_output"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Check paths
            if not model_path.exists():
                Dialog.show_error(self, "Error", f"Model not found:\n{model_path}")
                return
            
            if not val_dataset_dir.exists():
                Dialog.show_error(self, "Error", f"Validation dataset not found:\n{val_dataset_dir}")
                return
            
            # Get class names
            class_names = sorted([d.name for d in val_dataset_dir.iterdir() if d.is_dir()])
            
            # Confirm
            response = Dialog.show_confirm(self, "Generate Confusion Matrix",
                                          f"Generate confusion matrix analysis?\n\n"
                                          f"Model: {model_name}\n"
                                          f"Classes: {', '.join(class_names)}\n"
                                          f"Output: training/analysis_output/")
            if not response:
                return
            
            # Jalankan di background agar UI tidak freeze
            def work():
                return generate_confusion_matrix_analysis(model_path, val_dataset_dir,
                                                           output_dir, class_names)

            def done(result, err):
                self.cm_btn_report.config(state='normal', text='📈 Confusion Matrix')
                if err is not None:
                    Dialog.show_error(self, "Error", f"Failed to generate confusion matrix:\n\n{err}")
                    return
                files = [
                    'confusion_matrix_detailed.png',
                    'confusion_matrix_normalized.png',
                    'classification_report.txt'
                ]
                self.show_reports_result(
                    "✅ Confusion Matrix Analysis",
                    f"Analysis completed successfully!\n\n"
                    f"Accuracy: {result['accuracy']*100:.2f}%\n"
                    f"Total samples: {sum([result['classification_report'][c]['support'] for c in class_names])}\n\n"
                    f"Files saved to: training/analysis_output/",
                    files
                )

            self._run_in_background(work, done, self.cm_btn_report, 'Processing...')

        except Exception as e:
            Dialog.show_error(self, "Error", f"Failed to generate confusion matrix:\n\n{str(e)}")
    
    def generate_error_analysis_report(self):
        """Generate error analysis"""
        if not self.selected_classification_model:
            return
        
        try:
            from utils.analysis_tools import generate_error_analysis
            
            # Get paths
            training_dir = Path(__file__).parent.parent
            model_name = self.selected_classification_model['name']
            model_path = training_dir / "runs" / "classify" / model_name / "weights" / "best.pt"
            val_dataset_dir = training_dir / "dataset" / "classification" / "val"
            output_dir = training_dir / "analysis_output"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Check paths
            if not model_path.exists():
                Dialog.show_error(self, "Error", f"Model not found:\n{model_path}")
                return
            
            if not val_dataset_dir.exists():
                Dialog.show_error(self, "Error", f"Validation dataset not found:\n{val_dataset_dir}")
                return
            
            # Get class names
            class_names = sorted([d.name for d in val_dataset_dir.iterdir() if d.is_dir()])
            
            # Confirm
            response = Dialog.show_confirm(self, "Generate Error Analysis",
                                          f"Analyze misclassified images?\n\n"
                                          f"Model: {model_name}\n"
                                          f"Output: training/analysis_output/")
            if not response:
                return
            
            # Jalankan di background agar UI tidak freeze
            def work():
                return generate_error_analysis(model_path, val_dataset_dir,
                                                output_dir, class_names, max_errors=20)

            def done(result, err):
                self.error_btn_report.config(state='normal', text='🔍 Error Analysis')
                if err is not None:
                    Dialog.show_error(self, "Error", f"Failed to generate error analysis:\n\n{err}")
                    return
                files = ['error_analysis.txt']
                self.show_reports_result(
                    "✅ Error Analysis",
                    f"Analysis completed successfully!\n\n"
                    f"Total errors found: {result['total_errors']}\n"
                    f"Top {min(20, result['total_errors'])} errors saved\n\n"
                    f"Files saved to: training/analysis_output/",
                    files
                )

            self._run_in_background(work, done, self.error_btn_report, 'Processing...')

        except Exception as e:
            Dialog.show_error(self, "Error", f"Failed to generate error analysis:\n\n{str(e)}")
    
    def generate_speed_test_report(self):
        """Generate inference speed test"""
        if not self.selected_classification_model:
            return
        
        try:
            from utils.analysis_tools import generate_inference_speed_test
            
            # Get paths
            training_dir = Path(__file__).parent.parent
            model_name = self.selected_classification_model['name']
            model_path = training_dir / "runs" / "classify" / model_name / "weights" / "best.pt"
            val_dataset_dir = training_dir / "dataset" / "classification" / "val"
            output_dir = training_dir / "analysis_output"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Check paths
            if not model_path.exists():
                Dialog.show_error(self, "Error", f"Model not found:\n{model_path}")
                return
            
            if not val_dataset_dir.exists():
                Dialog.show_error(self, "Error", f"Validation dataset not found:\n{val_dataset_dir}")
                return
            
            # Find a test image
            test_image = None
            for class_dir in val_dataset_dir.iterdir():
                if class_dir.is_dir():
                    images = list(class_dir.glob('*.jpg')) + list(class_dir.glob('*.jpeg')) + list(class_dir.glob('*.png'))
                    if images:
                        test_image = images[0]
                        break
            
            if not test_image:
                Dialog.show_error(self, "Error", "No test images found in validation dataset")
                return
            
            # Confirm
            response = Dialog.show_confirm(self, "Generate Speed Test",
                                          f"Test inference speed (100 runs)?\n\n"
                                          f"Model: {model_name}\n"
                                          f"Test image: {test_image.name}\n"
                                          f"Output: training/analysis_output/\n\n"
                                          f"This may take a few minutes.")
            if not response:
                return
            
            # Jalankan di background agar UI tidak freeze
            def work():
                return generate_inference_speed_test(model_path, test_image, output_dir, num_runs=100)

            def done(result, err):
                self.speed_btn_report.config(state='normal', text='⚡ Inference Speed Test')
                if err is not None:
                    Dialog.show_error(self, "Error", f"Failed to generate speed test:\n\n{err}")
                    return
                files = [
                    'inference_speed.txt',
                    'inference_speed_histogram.png'
                ]
                self.show_reports_result(
                    "✅ Inference Speed Test",
                    f"Speed test completed successfully!\n\n"
                    f"Mean inference time: {result['mean_ms']:.2f} ms\n"
                    f"FPS: {result['fps']:.2f}\n"
                    f"Min: {result['min_ms']:.2f} ms\n"
                    f"Max: {result['max_ms']:.2f} ms\n\n"
                    f"Files saved to: training/analysis_output/",
                    files
                )

            self._run_in_background(work, done, self.speed_btn_report, 'Processing...')

        except Exception as e:
            Dialog.show_error(self, "Error", f"Failed to generate speed test:\n\n{str(e)}")
    
    def generate_training_curves_report(self):
        """Generate training curves"""
        if not self.selected_classification_model:
            return
        
        try:
            from utils.analysis_tools import generate_training_curves, generate_labeled_results_curves
            
            # Get paths
            training_dir = Path(__file__).parent.parent
            model_name = self.selected_classification_model['name']
            train_dir = training_dir / "runs" / "classify" / model_name
            output_dir = training_dir / "analysis_output"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Check paths
            if not train_dir.exists():
                Dialog.show_error(self, "Error", f"Training directory not found:\n{train_dir}")
                return
            
            results_csv = train_dir / "results.csv"
            if not results_csv.exists():
                Dialog.show_error(self, "Error", f"Training results not found:\n{results_csv}")
                return
            
            # Confirm
            response = Dialog.show_confirm(self, "Generate Training Curves",
                                          f"Generate training curve plots?\n\n"
                                          f"Model: {model_name}\n"
                                          f"Output: training/analysis_output/")
            if not response:
                return
            
            # Jalankan di background agar UI tidak freeze
            det_model = self.selected_detection_model

            def work():
                result = generate_training_curves(train_dir, output_dir)
                created = list(result['plots'])
                labeled_targets = []
                if det_model:
                    labeled_targets.append(
                        training_dir / "runs" / "detect" / det_model['name'] / "results.csv")
                labeled_targets.append(train_dir / "results.csv")
                for csv_path in labeled_targets:
                    if not csv_path.exists():
                        continue
                    for lang in ("id", "en"):
                        try:
                            info = generate_labeled_results_curves(csv_path, output_dir, lang=lang)
                            created.append(info['file'])
                        except Exception as le:
                            print(f"Kurva berlabel gagal ({csv_path.parent.name}, {lang}): {le}")
                return created

            def done(created, err):
                self.curves_btn_report.config(state='normal', text='📉 Training Curves')
                if err is not None:
                    Dialog.show_error(self, "Error", f"Failed to generate training curves:\n\n{err}")
                    return
                self.show_reports_result(
                    "✅ Training Curves",
                    f"Kurva pelatihan berhasil dibuat!\n\n"
                    f"Total plot: {len(created)}\n"
                    f"Termasuk kurva BERLABEL (sumbu X/Y + legenda tiap subplot)\n"
                    f"untuk deteksi & klasifikasi, versi Indonesia + Inggris.\n\n"
                    f"Files saved to: training/analysis_output/",
                    created
                )

            self._run_in_background(work, done, self.curves_btn_report, 'Processing...')

        except Exception as e:
            Dialog.show_error(self, "Error", f"Failed to generate training curves:\n\n{str(e)}")
    
    def generate_per_class_performance_report(self):
        """Generate per-class performance analysis"""
        if not self.selected_classification_model:
            return
        
        try:
            from utils.analysis_tools import generate_per_class_performance
            
            # Get paths
            training_dir = Path(__file__).parent.parent
            model_name = self.selected_classification_model['name']
            model_path = training_dir / "runs" / "classify" / model_name / "weights" / "best.pt"
            val_dataset_dir = training_dir / "dataset" / "classification" / "val"
            output_dir = training_dir / "analysis_output"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Check paths
            if not model_path.exists():
                Dialog.show_error(self, "Error", f"Model not found:\n{model_path}")
                return
            
            if not val_dataset_dir.exists():
                Dialog.show_error(self, "Error", f"Validation dataset not found:\n{val_dataset_dir}")
                return
            
            # Get class names
            class_names = sorted([d.name for d in val_dataset_dir.iterdir() if d.is_dir()])
            
            # Confirm
            response = Dialog.show_confirm(self, "Generate Per-Class Performance",
                                          f"Analyze performance per class?\n\n"
                                          f"Model: {model_name}\n"
                                          f"Classes: {', '.join(class_names)}\n"
                                          f"Output: training/analysis_output/")
            if not response:
                return
            
            # Jalankan di background agar UI tidak freeze
            def work():
                return generate_per_class_performance(model_path, val_dataset_dir,
                                                      output_dir, class_names)

            def done(result, err):
                self.perclass_btn_report.config(state='normal', text='📊 Per-Class Performance')
                if err is not None:
                    Dialog.show_error(self, "Error", f"Failed to generate per-class performance:\n\n{err}")
                    return
                files = [
                    'per_class_performance.txt',
                    'per_class_performance.png'
                ]
                summary = "\n".join([f"  {r['class']}: {r['accuracy']*100:.1f}% ({r['correct']}/{r['total_samples']})"
                                     for r in result['results']])
                self.show_reports_result(
                    "✅ Per-Class Performance",
                    f"Per-class analysis completed!\n\n"
                    f"Results:\n{summary}\n\n"
                    f"Files saved to: training/analysis_output/",
                    files
                )

            self._run_in_background(work, done, self.perclass_btn_report, 'Processing...')

        except Exception as e:
            Dialog.show_error(self, "Error", f"Failed to generate per-class performance:\n\n{str(e)}")
    
    def generate_training_report_report(self):
        """Generate comprehensive training report"""
        if not self.selected_classification_model:
            return
        
        try:
            from utils.analysis_tools import generate_training_report
            
            # Get paths
            training_dir = Path(__file__).parent.parent
            model_name = self.selected_classification_model['name']
            model_path = training_dir / "runs" / "classify" / model_name / "weights" / "best.pt"
            train_dir = training_dir / "runs" / "classify" / model_name
            val_dataset_dir = training_dir / "dataset" / "classification" / "val"
            output_dir = training_dir / "analysis_output"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Check paths
            if not model_path.exists():
                Dialog.show_error(self, "Error", f"Model not found:\n{model_path}")
                return
            
            if not val_dataset_dir.exists():
                Dialog.show_error(self, "Error", f"Validation dataset not found:\n{val_dataset_dir}")
                return
            
            # Get class names
            class_names = sorted([d.name for d in val_dataset_dir.iterdir() if d.is_dir()])
            
            # Confirm
            response = Dialog.show_confirm(self, "Generate Training Report",
                                          f"Generate comprehensive training report?\n\n"
                                          f"Model: {model_name}\n"
                                          f"Output: training/analysis_output/")
            if not response:
                return
            
            # Jalankan di background agar UI tidak freeze
            def work():
                return generate_training_report(model_path, train_dir, val_dataset_dir,
                                                output_dir, class_names)

            def done(result, err):
                self.report_btn_report.config(state='normal', text='📋 Training Report')
                if err is not None:
                    Dialog.show_error(self, "Error", f"Failed to generate training report:\n\n{err}")
                    return
                files = ['training_report.txt']
                self.show_reports_result(
                    "✅ Training Report",
                    f"Comprehensive training report generated!\n\n"
                    f"Report includes:\n"
                    f"  • Model information\n"
                    f"  • Training metrics\n"
                    f"  • Best performance\n"
                    f"  • Training stability\n"
                    f"  • Dataset information\n\n"
                    f"Files saved to: training/analysis_output/",
                    files
                )

            self._run_in_background(work, done, self.report_btn_report, 'Processing...')

        except Exception as e:
            Dialog.show_error(self, "Error", f"Failed to generate training report:\n\n{str(e)}")
    
    def generate_all_analysis_report(self):
        """Generate semua analisis sekaligus dalam SATU background thread (UI tidak freeze)."""
        if not self.selected_classification_model:
            return

        # Confirm
        response = Dialog.show_confirm(self, "Generate All Analyses",
                                       f"Generate all 7 analyses?\n\n"
                                       f"This will run:\n"
                                       f"1. Confidence Analysis\n"
                                       f"2. Confusion Matrix\n"
                                       f"3. Error Analysis\n"
                                       f"4. Inference Speed Test\n"
                                       f"5. Training Curves\n"
                                       f"6. Per-Class Performance\n"
                                       f"7. Training Report\n\n"
                                       f"This may take several minutes. Continue?")
        if not response:
            return

        training_dir = Path(__file__).parent.parent
        model_name = self.selected_classification_model['name']
        cls_train = training_dir / "runs" / "classify" / model_name
        cls_model = cls_train / "weights" / "best.pt"
        val_dir = training_dir / "dataset" / "classification" / "val"
        output_dir = training_dir / "analysis_output"
        det_model = self.selected_detection_model

        def work():
            from utils.analysis_tools import (
                generate_confusion_matrix_analysis, generate_error_analysis,
                generate_inference_speed_test, generate_training_curves,
                generate_per_class_performance, generate_training_report,
                generate_labeled_results_curves,
            )
            output_dir.mkdir(parents=True, exist_ok=True)
            if not cls_model.exists():
                raise FileNotFoundError(f"Model klasifikasi tidak ditemukan:\n{cls_model}")
            if not val_dir.exists():
                raise FileNotFoundError(f"Dataset validasi tidak ditemukan:\n{val_dir}")
            class_names = sorted([d.name for d in val_dir.iterdir() if d.is_dir()])
            files = []

            # 1. Confidence (dilewati jika gagal, agar batch tetap lanjut)
            try:
                _stats, _n, conf_files = self._compute_confidence(cls_model, val_dir, output_dir)
                files += conf_files
            except Exception as ce:
                print(f"Confidence analysis dilewati: {ce}")

            # 2. Confusion matrix
            generate_confusion_matrix_analysis(cls_model, val_dir, output_dir, class_names)
            files += ['confusion_matrix_detailed.png', 'confusion_matrix_normalized.png',
                      'classification_report.txt']

            # 3. Error analysis
            generate_error_analysis(cls_model, val_dir, output_dir, class_names, max_errors=20)
            files += ['error_analysis.txt']

            # 4. Inference speed test
            test_image = None
            for cd in val_dir.iterdir():
                if cd.is_dir():
                    imgs = list(cd.glob('*.jpg')) + list(cd.glob('*.jpeg')) + list(cd.glob('*.png'))
                    if imgs:
                        test_image = imgs[0]
                        break
            if test_image:
                generate_inference_speed_test(cls_model, test_image, output_dir, num_runs=100)
                files += ['inference_speed.txt', 'inference_speed_histogram.png']

            # 5. Training curves (+ kurva berlabel deteksi & klasifikasi, ID + EN)
            r = generate_training_curves(cls_train, output_dir)
            files += r['plots']
            labeled_csvs = []
            if det_model:
                labeled_csvs.append(training_dir / "runs" / "detect" / det_model['name'] / "results.csv")
            labeled_csvs.append(cls_train / "results.csv")
            for csv_path in labeled_csvs:
                if not csv_path.exists():
                    continue
                for lang in ("id", "en"):
                    try:
                        files.append(generate_labeled_results_curves(csv_path, output_dir, lang=lang)['file'])
                    except Exception as le:
                        print(f"Kurva berlabel gagal ({csv_path.parent.name}, {lang}): {le}")

            # 6. Per-class performance
            generate_per_class_performance(cls_model, val_dir, output_dir, class_names)
            files += ['per_class_performance.txt', 'per_class_performance.png']

            # 7. Training report
            generate_training_report(cls_model, cls_train, val_dir, output_dir, class_names)
            files += ['training_report.txt']

            # De-duplikasi sambil menjaga urutan
            seen, uniq = set(), []
            for f in files:
                if f not in seen:
                    seen.add(f)
                    uniq.append(f)
            return uniq

        def done(files, err):
            self.all_btn_report.config(state='normal', text='🎯 Generate All')
            if err is not None:
                Dialog.show_error(self, "Error", f"Gagal saat batch analysis:\n\n{err}")
                return
            self.show_reports_result(
                "✅ All Analyses Complete",
                f"Semua analisis selesai!\n\n"
                f"Total file: {len(files)}\n\n"
                f"Disimpan di: training/analysis_output/\n\n"
                f"Siap diekspor ke folder dokumentasi.",
                files)

        self._run_in_background(work, done, self.all_btn_report, 'Processing...')
