"""
Analytics Utilities - Visualisasi Hasil Training

Utilitas untuk memuat dan memvisualisasikan hasil training:
- Loss plot (train vs validation)
- Accuracy plot (top-1, top-5)
- Detection metrics (precision, recall, mAP)
- Learning rate schedule
- Confusion matrix

Author: Muhammad Ridho Assidiqi
Institution: Universitas Gadjah Mada
"""

import json
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np


def get_training_results():
    """Get list of training results from runs folder (both classify and detect)"""
    training_dir = Path(__file__).parent.parent.resolve()
    
    print(f"Training dir: {training_dir}")
    
    results = []
    
    # Get classification results
    classify_dir = training_dir / "runs" / "classify"
    print(f"Classify dir: {classify_dir}, exists: {classify_dir.exists()}")
    if classify_dir.exists():
        for train_dir in classify_dir.iterdir():
            if train_dir.is_dir():
                results_csv = train_dir / "results.csv"
                print(f"  Checking: {train_dir.name}, has results.csv: {results_csv.exists()}")
                if results_csv.exists():
                    results.append({
                        'name': train_dir.name,
                        'path': train_dir,
                        'results_csv': results_csv,
                        'type': 'classify'
                    })
    
    # Get detection results (for two-stage)
    detect_dir = training_dir / "runs" / "detect"
    print(f"Detect dir: {detect_dir}, exists: {detect_dir.exists()}")
    if detect_dir.exists():
        for train_dir in detect_dir.iterdir():
            if train_dir.is_dir():
                results_csv = train_dir / "results.csv"
                print(f"  Checking: {train_dir.name}, has results.csv: {results_csv.exists()}")
                if results_csv.exists():
                    results.append({
                        'name': train_dir.name,
                        'path': train_dir,
                        'results_csv': results_csv,
                        'type': 'detect'
                    })
    
    print(f"Total results found: {len(results)}")
    return sorted(results, key=lambda x: x['name'], reverse=True)


def load_training_metrics(results_csv_path):
    """Load training metrics from results.csv"""
    try:
        # Check if file exists
        if not Path(results_csv_path).exists():
            return None
        
        import pandas as pd
        df = pd.read_csv(results_csv_path)
        
        # Clean column names (remove leading/trailing spaces)
        df.columns = df.columns.str.strip()
        
        # Check required columns
        required_cols = ['epoch']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            return None
        
        metrics = {
            'epochs': df['epoch'].tolist() if 'epoch' in df.columns else [],
        }
        
        # Classification metrics
        if 'train/loss' in df.columns:
            metrics['train_loss'] = df['train/loss'].tolist()
        if 'val/loss' in df.columns:
            metrics['val_loss'] = df['val/loss'].tolist()
        if 'metrics/accuracy_top1' in df.columns:
            metrics['accuracy_top1'] = df['metrics/accuracy_top1'].tolist()
        if 'metrics/accuracy_top5' in df.columns:
            metrics['accuracy_top5'] = df['metrics/accuracy_top5'].tolist()
        if 'lr/pg0' in df.columns:
            metrics['lr'] = df['lr/pg0'].tolist()
        
        # Detection metrics (YOLO11 format)
        # Box loss
        if 'train/box_loss' in df.columns:
            metrics['train_box_loss'] = df['train/box_loss'].tolist()
        if 'val/box_loss' in df.columns:
            metrics['val_box_loss'] = df['val/box_loss'].tolist()
        
        # Object loss
        if 'train/obj_loss' in df.columns:
            metrics['train_obj_loss'] = df['train/obj_loss'].tolist()
        if 'val/obj_loss' in df.columns:
            metrics['val_obj_loss'] = df['val/obj_loss'].tolist()
        
        # Class loss
        if 'train/cls_loss' in df.columns:
            metrics['train_cls_loss'] = df['train/cls_loss'].tolist()
        if 'val/cls_loss' in df.columns:
            metrics['val_cls_loss'] = df['val/cls_loss'].tolist()
        
        # DFL loss (Distribution Focal Loss)
        if 'train/dfl_loss' in df.columns:
            metrics['train_dfl_loss'] = df['train/dfl_loss'].tolist()
        if 'val/dfl_loss' in df.columns:
            metrics['val_dfl_loss'] = df['val/dfl_loss'].tolist()
        
        # Precision, Recall, mAP
        if 'metrics/precision(B)' in df.columns:
            metrics['precision'] = df['metrics/precision(B)'].tolist()
        if 'metrics/recall(B)' in df.columns:
            metrics['recall'] = df['metrics/recall(B)'].tolist()
        if 'metrics/mAP50(B)' in df.columns:
            metrics['mAP50'] = df['metrics/mAP50(B)'].tolist()
        if 'metrics/mAP50-95(B)' in df.columns:
            metrics['mAP50_95'] = df['metrics/mAP50-95(B)'].tolist()
        
        # Learning rate
        if 'lr/pg0' in df.columns:
            metrics['lr'] = df['lr/pg0'].tolist()
        elif 'lr/pg1' in df.columns:
            metrics['lr'] = df['lr/pg1'].tolist()
        elif 'lr/pg2' in df.columns:
            metrics['lr'] = df['lr/pg2'].tolist()
        
        return metrics
        
    except ImportError:
        return None
    except Exception as e:
        print(f"Error loading metrics: {e}")
        return None


def create_loss_plot(metrics, figure_size=(8, 4)):
    """Create loss plot (train vs val) - supports both classification and detection"""
    fig, ax = plt.subplots(figsize=figure_size)
    
    epochs = metrics.get('epochs', [])
    
    # Check if this is detection or classification
    is_detection = 'train_box_loss' in metrics or 'val_box_loss' in metrics
    
    if is_detection:
        # For detection: calculate total loss from box + cls + dfl
        train_box = metrics.get('train_box_loss', [])
        train_cls = metrics.get('train_cls_loss', [])
        train_dfl = metrics.get('train_dfl_loss', [])
        
        val_box = metrics.get('val_box_loss', [])
        val_cls = metrics.get('val_cls_loss', [])
        val_dfl = metrics.get('val_dfl_loss', [])
        
        # Calculate total train loss
        if train_box and train_cls and train_dfl:
            train_loss = [b + c + d for b, c, d in zip(train_box, train_cls, train_dfl)]
            if epochs:
                ax.plot(epochs, train_loss, 'b-', label='Train Loss', linewidth=2)
        
        # Calculate total val loss
        if val_box and val_cls and val_dfl:
            val_loss = [b + c + d for b, c, d in zip(val_box, val_cls, val_dfl)]
            if epochs:
                ax.plot(epochs, val_loss, 'r-', label='Val Loss', linewidth=2)
    else:
        # For classification: use direct loss values
        train_loss = metrics.get('train_loss', [])
        val_loss = metrics.get('val_loss', [])
        
        if epochs and train_loss:
            ax.plot(epochs, train_loss, 'b-', label='Train Loss', linewidth=2)
        if epochs and val_loss:
            ax.plot(epochs, val_loss, 'r-', label='Val Loss', linewidth=2)
    
    ax.set_xlabel('Epoch', fontsize=10)
    ax.set_ylabel('Loss', fontsize=10)
    ax.set_title('Training & Validation Loss', fontsize=12, fontweight='bold')
    ax.legend(loc='upper right')
    ax.grid(True, alpha=0.5, linestyle='--', linewidth=0.7)
    
    # Adjust layout to prevent label cutoff
    fig.tight_layout()
    
    return fig


def create_accuracy_plot(metrics, figure_size=(8, 4)):
    """Create accuracy plot"""
    fig, ax = plt.subplots(figsize=figure_size)
    
    epochs = metrics.get('epochs', [])
    acc_top1 = metrics.get('accuracy_top1', [])
    acc_top5 = metrics.get('accuracy_top5', [])
    
    if epochs and acc_top1:
        ax.plot(epochs, acc_top1, 'g-', label='Top-1 Accuracy', linewidth=2)
    if epochs and acc_top5:
        ax.plot(epochs, acc_top5, 'orange', label='Top-5 Accuracy', linewidth=2)
    
    ax.set_xlabel('Epoch', fontsize=10)
    ax.set_ylabel('Accuracy', fontsize=10)
    ax.set_title('Model Accuracy', fontsize=12, fontweight='bold')
    ax.legend(loc='lower right')
    ax.grid(True, alpha=0.3)
    ax.set_ylim([0, 1])
    
    # Adjust layout to prevent label cutoff
    fig.tight_layout()
    
    return fig


def create_detection_metrics_plot(metrics, figure_size=(8, 4)):
    """Create detection metrics plot (Precision, Recall, mAP)"""
    fig, ax = plt.subplots(figsize=figure_size)
    
    epochs = metrics.get('epochs', [])
    precision = metrics.get('precision', [])
    recall = metrics.get('recall', [])
    mAP50 = metrics.get('mAP50', [])
    mAP50_95 = metrics.get('mAP50_95', [])
    
    if epochs and precision:
        ax.plot(epochs, precision, 'b-', label='Precision', linewidth=2)
    if epochs and recall:
        ax.plot(epochs, recall, 'g-', label='Recall', linewidth=2)
    if epochs and mAP50:
        ax.plot(epochs, mAP50, 'r-', label='mAP@0.5', linewidth=2)
    if epochs and mAP50_95:
        ax.plot(epochs, mAP50_95, 'purple', label='mAP@0.5:0.95', linewidth=2)
    
    ax.set_xlabel('Epoch', fontsize=10)
    ax.set_ylabel('Score', fontsize=10)
    ax.set_title('Detection Metrics', fontsize=12, fontweight='bold')
    ax.legend(loc='lower right')
    ax.grid(True, alpha=0.5, linestyle='--', linewidth=0.7)
    ax.set_ylim([0, 1])
    
    # Adjust layout to prevent label cutoff
    fig.tight_layout()
    
    return fig


def create_detection_loss_plot(metrics, figure_size=(8, 4)):
    """Create detection loss breakdown plot"""
    fig, ax = plt.subplots(figsize=figure_size)
    
    epochs = metrics.get('epochs', [])
    box_loss = metrics.get('val_box_loss', [])
    obj_loss = metrics.get('val_obj_loss', [])
    cls_loss = metrics.get('val_cls_loss', [])
    dfl_loss = metrics.get('val_dfl_loss', [])
    
    if epochs and box_loss:
        ax.plot(epochs, box_loss, 'b-', label='Box Loss', linewidth=2)
    if epochs and obj_loss:
        ax.plot(epochs, obj_loss, 'g-', label='Objectness Loss', linewidth=2)
    if epochs and cls_loss:
        ax.plot(epochs, cls_loss, 'r-', label='Class Loss', linewidth=2)
    if epochs and dfl_loss:
        ax.plot(epochs, dfl_loss, 'orange', label='DFL Loss', linewidth=2)
    
    ax.set_xlabel('Epoch', fontsize=10)
    ax.set_ylabel('Loss', fontsize=10)
    ax.set_title('Detection Loss Breakdown', fontsize=12, fontweight='bold')
    ax.legend(loc='upper right')
    ax.grid(True, alpha=0.5, linestyle='--', linewidth=0.7)
    
    # Adjust layout to prevent label cutoff
    fig.tight_layout()
    
    return fig


def create_learning_rate_plot(metrics, figure_size=(8, 4)):
    """Create learning rate plot"""
    fig, ax = plt.subplots(figsize=figure_size)
    
    epochs = metrics.get('epochs', [])
    lr = metrics.get('lr', [])
    
    if epochs and lr:
        ax.plot(epochs, lr, 'purple', linewidth=2)
    
    ax.set_xlabel('Epoch', fontsize=10)
    ax.set_ylabel('Learning Rate', fontsize=10)
    ax.set_title('Learning Rate Schedule', fontsize=12, fontweight='bold')
    ax.grid(True, alpha=0.5, linestyle='--', linewidth=0.7)
    ax.set_yscale('log')
    
    # Adjust layout to prevent label cutoff
    fig.tight_layout()
    
    return fig


def get_final_metrics(metrics):
    """Get final epoch metrics"""
    if not metrics:
        return None
    
    final = {}
    for key, values in metrics.items():
        if values and key != 'epochs':
            final[key] = values[-1]
    
    return final


def load_confusion_matrix(train_dir):
    """Load confusion matrix if available"""
    cm_path = train_dir / "confusion_matrix.png"
    cm_normalized_path = train_dir / "confusion_matrix_normalized.png"
    
    # Prefer normalized version
    if cm_normalized_path.exists():
        return str(cm_normalized_path)
    elif cm_path.exists():
        return str(cm_path)
    return None


def load_detection_curves(train_dir):
    """Load detection curve plots (PR, F1, P, R curves)"""
    curves = {}
    
    curve_files = {
        'pr_curve': 'BoxPR_curve.png',
        'f1_curve': 'BoxF1_curve.png',
        'p_curve': 'BoxP_curve.png',
        'r_curve': 'BoxR_curve.png',
    }
    
    for key, filename in curve_files.items():
        curve_path = train_dir / filename
        if curve_path.exists():
            curves[key] = str(curve_path)
    
    return curves


def load_labels_plot(train_dir):
    """Load labels distribution plot"""
    labels_path = train_dir / "labels.jpg"
    if labels_path.exists():
        return str(labels_path)
    return None


def export_metrics_summary(metrics, output_path):
    """Export metrics summary to text file"""
    try:
        final = get_final_metrics(metrics)
        
        with open(output_path, 'w') as f:
            f.write("=" * 50 + "\n")
            f.write("TRAINING METRICS SUMMARY\n")
            f.write("=" * 50 + "\n\n")
            
            if final:
                f.write(f"Total Epochs: {len(metrics.get('epochs', []))}\n\n")
                f.write("Final Metrics:\n")
                f.write("-" * 50 + "\n")
                
                if 'train_loss' in final:
                    f.write(f"Train Loss: {final['train_loss']:.4f}\n")
                if 'val_loss' in final:
                    f.write(f"Val Loss: {final['val_loss']:.4f}\n")
                if 'accuracy_top1' in final:
                    f.write(f"Top-1 Accuracy: {final['accuracy_top1']:.4f} ({final['accuracy_top1']*100:.2f}%)\n")
                if 'accuracy_top5' in final:
                    f.write(f"Top-5 Accuracy: {final['accuracy_top5']:.4f} ({final['accuracy_top5']*100:.2f}%)\n")
        
        return True
    except Exception as e:
        print(f"Error exporting summary: {e}")
        return False


def get_training_info(train_dir):
    """Get training configuration and info"""
    try:
        import yaml
        args_file = train_dir / "args.yaml"
        
        if not args_file.exists():
            return None
        
        with open(args_file, 'r') as f:
            args = yaml.safe_load(f)
        
        return args
    except Exception as e:
        return None


def get_model_size(train_dir):
    """Get model file size"""
    try:
        model_path = train_dir / "weights" / "best.pt"
        if model_path.exists():
            size_bytes = model_path.stat().st_size
            size_mb = size_bytes / (1024 * 1024)
            return size_mb
        return None
    except Exception:
        return None


def calculate_training_speed(metrics):
    """Calculate average training speed (epochs per hour)"""
    try:
        total_epochs = len(metrics.get('epochs', []))
        if total_epochs == 0:
            return None
        
        # This is an estimate - actual time would need to be tracked during training
        # For now, return None as we don't have time data
        return None
    except Exception:
        return None
