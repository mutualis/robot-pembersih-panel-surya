"""
Analysis Tools - Generate berbagai data analisis & evaluasi model

Tools untuk generate:
1. Confusion Matrix Analysis
2. Training Metrics Analysis
3. Model Performance Summary
4. Error Analysis
5. Inference Speed Test

Author: Muhammad Ridho Assidiqi
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from pathlib import Path
from ultralytics import YOLO
import cv2
import time
from sklearn.metrics import confusion_matrix, classification_report
import json


# Cache model agar tidak di-load berulang kali saat "Generate All" memanggil
# beberapa analisis terhadap model yang sama (mengurangi beban & waktu tunggu).
_MODEL_CACHE = {}


def _load_model(model_path):
    """Load YOLO sekali per path, lalu pakai ulang dari cache."""
    key = str(model_path)
    model = _MODEL_CACHE.get(key)
    if model is None:
        model = YOLO(str(model_path))
        _MODEL_CACHE[key] = model
    return model


def _fig(figsize):
    """
    Buat Figure thread-safe (backend Agg, tanpa Tk figure manager).

    Fungsi ekspor di modul ini dijalankan dari worker thread (lihat
    analytics_page) supaya GUI tidak freeze. Membuat figure lewat pyplot akan
    menyentuh Tk dari thread non-utama dan berisiko crash; Figure + Agg
    menghindari hal itu tanpa mengganggu plot embedded TkAgg di GUI.
    """
    fig = Figure(figsize=figsize)
    FigureCanvasAgg(fig)
    return fig


def generate_confusion_matrix_analysis(model_path: Path, val_dataset_dir: Path, 
                                       output_dir: Path, class_names: list):
    """
    Generate confusion matrix analysis
    
    Returns:
        dict with confusion matrix data and metrics
    """
    print("\n📊 Generating Confusion Matrix Analysis...")
    
    # Load model
    model = _load_model(model_path)
    
    # Selaraskan urutan kelas dengan model (YOLO-cls memakai urutan folder alfabetis:
    # bersih, kotor_berat, kotor_ringan, kotor_sedang). Tanpa ini, indeks label asli (true)
    # dari urutan hardcoded akan tertukar dengan indeks prediksi (probs.top1) milik model.
    _model_names = model.names
    class_names = [_model_names[i] for i in sorted(_model_names)]
    
    # Collect predictions
    y_true = []
    y_pred = []
    y_conf = []
    
    for class_dir in val_dataset_dir.iterdir():
        if class_dir.is_dir() and class_dir.name in class_names:
            true_label = class_names.index(class_dir.name)
            
            for img_path in list(class_dir.glob('*.jpg')) + list(class_dir.glob('*.jpeg')) + list(class_dir.glob('*.png')):
                if img_path.name.startswith('.'):
                    continue
                
                results = model(str(img_path), verbose=False)
                result = results[0]
                
                probs = result.probs
                pred_label = int(probs.top1)
                confidence = float(probs.top1conf)
                
                y_true.append(true_label)
                y_pred.append(pred_label)
                y_conf.append(confidence)
    
    # Generate confusion matrix
    _labels = list(range(len(class_names)))
    cm = confusion_matrix(y_true, y_pred, labels=_labels)
    
    # Calculate per-class metrics
    report = classification_report(y_true, y_pred, labels=_labels, target_names=class_names, 
                                   output_dict=True, zero_division=0)
    
    # Plot confusion matrix
    fig = _fig((10, 8))
    ax = fig.subplots()
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                xticklabels=class_names, yticklabels=class_names,
                cbar_kws={'label': 'Count'}, ax=ax)
    ax.set_title('Confusion Matrix - Validation Dataset', fontsize=14, fontweight='bold')
    ax.set_ylabel('True Label', fontsize=12)
    ax.set_xlabel('Predicted Label', fontsize=12)
    fig.tight_layout()
    fig.savefig(output_dir / 'confusion_matrix_detailed.png', dpi=300, bbox_inches='tight')
    
    # Plot normalized confusion matrix (percentage)
    cm_normalized = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis] * 100
    
    fig = _fig((10, 8))
    ax = fig.subplots()
    sns.heatmap(cm_normalized, annot=True, fmt='.1f', cmap='Blues',
                xticklabels=class_names, yticklabels=class_names,
                cbar_kws={'label': 'Percentage (%)'}, ax=ax)
    ax.set_title('Confusion Matrix (Normalized) - Validation Dataset', 
                 fontsize=14, fontweight='bold')
    ax.set_ylabel('True Label', fontsize=12)
    ax.set_xlabel('Predicted Label', fontsize=12)
    fig.tight_layout()
    fig.savefig(output_dir / 'confusion_matrix_normalized.png', dpi=300, bbox_inches='tight')
    
    # Save metrics to file
    with open(output_dir / 'classification_report.txt', 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("CLASSIFICATION REPORT - VALIDATION DATASET\n")
        f.write("="*80 + "\n\n")
        
        f.write("PER-CLASS METRICS\n")
        f.write("-"*80 + "\n")
        f.write(f"{'Class':<20} {'Precision':<12} {'Recall':<12} {'F1-Score':<12} {'Support':<10}\n")
        f.write("-"*80 + "\n")
        
        for class_name in class_names:
            metrics = report[class_name]
            f.write(f"{class_name:<20} {metrics['precision']:<12.4f} "
                   f"{metrics['recall']:<12.4f} {metrics['f1-score']:<12.4f} "
                   f"{int(metrics['support']):<10}\n")
        
        f.write("-"*80 + "\n")
        f.write(f"{'Accuracy':<20} {'':<12} {'':<12} {report['accuracy']:<12.4f} "
               f"{int(report['macro avg']['support']):<10}\n")
        f.write(f"{'Macro Avg':<20} {report['macro avg']['precision']:<12.4f} "
               f"{report['macro avg']['recall']:<12.4f} {report['macro avg']['f1-score']:<12.4f} "
               f"{int(report['macro avg']['support']):<10}\n")
        f.write(f"{'Weighted Avg':<20} {report['weighted avg']['precision']:<12.4f} "
               f"{report['weighted avg']['recall']:<12.4f} {report['weighted avg']['f1-score']:<12.4f} "
               f"{int(report['weighted avg']['support']):<10}\n")
        
        f.write("\n" + "="*80 + "\n")
        f.write("CONFUSION MATRIX (Counts)\n")
        f.write("="*80 + "\n\n")
        
        # Header
        header_label = 'True \\ Pred'
        f.write(f"{header_label:<20}")
        for class_name in class_names:
            f.write(f"{class_name:<15}")
        f.write("\n" + "-"*80 + "\n")
        
        # Rows
        for i, class_name in enumerate(class_names):
            f.write(f"{class_name:<20}")
            for j in range(len(class_names)):
                f.write(f"{cm[i][j]:<15}")
            f.write("\n")
    
    print(f"  ✓ Confusion matrix saved")
    print(f"  ✓ Classification report saved")
    
    return {
        'confusion_matrix': cm,
        'confusion_matrix_normalized': cm_normalized,
        'classification_report': report,
        'accuracy': report['accuracy']
    }


def generate_error_analysis(model_path: Path, val_dataset_dir: Path,
                            output_dir: Path, class_names: list, max_errors: int = 20):
    """
    Generate error analysis - find misclassified images
    
    Returns:
        dict with error cases
    """
    print("\n🔍 Generating Error Analysis...")
    
    # Load model
    model = _load_model(model_path)
    
    # Selaraskan urutan kelas dengan model (lihat catatan pada confusion matrix).
    _model_names = model.names
    class_names = [_model_names[i] for i in sorted(_model_names)]
    
    # Collect errors
    errors = []
    
    for class_dir in val_dataset_dir.iterdir():
        if class_dir.is_dir() and class_dir.name in class_names:
            true_label = class_dir.name
            true_idx = class_names.index(true_label)
            
            for img_path in list(class_dir.glob('*.jpg')) + list(class_dir.glob('*.jpeg')) + list(class_dir.glob('*.png')):
                if img_path.name.startswith('.'):
                    continue
                
                results = model(str(img_path), verbose=False)
                result = results[0]
                
                probs = result.probs
                pred_idx = int(probs.top1)
                pred_label = class_names[pred_idx]
                confidence = float(probs.top1conf)
                
                # If misclassified
                if pred_idx != true_idx:
                    errors.append({
                        'image_path': str(img_path),
                        'image_name': img_path.name,
                        'true_label': true_label,
                        'pred_label': pred_label,
                        'confidence': confidence,
                        'true_idx': true_idx,
                        'pred_idx': pred_idx
                    })
    
    # Sort by confidence (high confidence errors are more interesting)
    errors.sort(key=lambda x: x['confidence'], reverse=True)
    
    # Save error analysis
    with open(output_dir / 'error_analysis.txt', 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("ERROR ANALYSIS - MISCLASSIFIED IMAGES\n")
        f.write("="*80 + "\n\n")
        
        f.write(f"Total Errors: {len(errors)}\n\n")
        
        f.write("TOP ERRORS (Sorted by Confidence)\n")
        f.write("-"*80 + "\n")
        f.write(f"{'Image':<30} {'True':<15} {'Predicted':<15} {'Confidence':<12}\n")
        f.write("-"*80 + "\n")
        
        for error in errors[:max_errors]:
            f.write(f"{error['image_name']:<30} {error['true_label']:<15} "
                   f"{error['pred_label']:<15} {error['confidence']:<12.4f}\n")
        
        f.write("\n" + "="*80 + "\n")
        f.write("ERROR PATTERNS\n")
        f.write("="*80 + "\n\n")
        
        # Analyze error patterns
        error_patterns = {}
        for error in errors:
            pattern = f"{error['true_label']} → {error['pred_label']}"
            error_patterns[pattern] = error_patterns.get(pattern, 0) + 1
        
        # Sort by frequency
        sorted_patterns = sorted(error_patterns.items(), key=lambda x: x[1], reverse=True)
        
        f.write(f"{'Pattern':<40} {'Count':<10} {'Percentage':<12}\n")
        f.write("-"*80 + "\n")
        
        for pattern, count in sorted_patterns:
            percentage = count / len(errors) * 100
            f.write(f"{pattern:<40} {count:<10} {percentage:<12.1f}%\n")
    
    print(f"  ✓ Error analysis saved ({len(errors)} errors found)")
    
    return {
        'total_errors': len(errors),
        'errors': errors[:max_errors],
        'error_patterns': error_patterns
    }


def generate_inference_speed_test(model_path: Path, test_image_path: Path,
                                  output_dir: Path, num_runs: int = 100):
    """
    Test inference speed
    
    Returns:
        dict with speed metrics
    """
    print("\n⚡ Testing Inference Speed...")
    
    # Load model
    model = _load_model(model_path)
    
    # Warm-up
    for _ in range(10):
        _ = model(str(test_image_path), verbose=False)
    
    # Measure speed
    times = []
    for _ in range(num_runs):
        start = time.time()
        _ = model(str(test_image_path), verbose=False)
        end = time.time()
        times.append((end - start) * 1000)  # Convert to ms
    
    # Calculate statistics
    mean_time = np.mean(times)
    median_time = np.median(times)
    std_time = np.std(times)
    min_time = np.min(times)
    max_time = np.max(times)
    fps = 1000 / mean_time
    
    # Save results
    with open(output_dir / 'inference_speed.txt', 'w', encoding='utf-8') as f:
        f.write("="*60 + "\n")
        f.write("INFERENCE SPEED TEST\n")
        f.write("="*60 + "\n\n")
        
        f.write(f"Number of runs: {num_runs}\n")
        f.write(f"Test image: {test_image_path.name}\n\n")
        
        f.write("RESULTS\n")
        f.write("-"*60 + "\n")
        f.write(f"Mean inference time:   {mean_time:.2f} ms\n")
        f.write(f"Median inference time: {median_time:.2f} ms\n")
        f.write(f"Std deviation:         {std_time:.2f} ms\n")
        f.write(f"Min time:              {min_time:.2f} ms\n")
        f.write(f"Max time:              {max_time:.2f} ms\n")
        f.write(f"FPS (frames/second):   {fps:.2f}\n")
    
    # Plot histogram
    fig = _fig((10, 6))
    ax = fig.subplots()
    ax.hist(times, bins=30, edgecolor='black', alpha=0.7)
    ax.axvline(mean_time, color='red', linestyle='--', linewidth=2, label=f'Mean: {mean_time:.2f} ms')
    ax.axvline(median_time, color='green', linestyle='--', linewidth=2, label=f'Median: {median_time:.2f} ms')
    ax.set_xlabel('Inference Time (ms)', fontsize=12)
    ax.set_ylabel('Frequency', fontsize=12)
    ax.set_title(f'Inference Speed Distribution ({num_runs} runs)', fontsize=14, fontweight='bold')
    ax.legend()
    ax.grid(axis='y', alpha=0.3)
    fig.tight_layout()
    fig.savefig(output_dir / 'inference_speed_histogram.png', dpi=300, bbox_inches='tight')
    
    print(f"  ✓ Inference speed test completed")
    print(f"    Mean: {mean_time:.2f} ms ({fps:.2f} FPS)")
    
    return {
        'mean_ms': mean_time,
        'median_ms': median_time,
        'std_ms': std_time,
        'min_ms': min_time,
        'max_ms': max_time,
        'fps': fps
    }


def generate_model_summary(model_path: Path, training_dir: Path, output_dir: Path):
    """
    Generate model performance summary
    
    Returns:
        dict with model info
    """
    print("\n📋 Generating Model Summary...")
    
    # Load model
    model = _load_model(model_path)
    
    # Get model info
    model_size_mb = model_path.stat().st_size / (1024 * 1024)
    
    # Try to load training results
    results_csv = training_dir / "results.csv"
    
    summary = {
        'model_path': str(model_path),
        'model_size_mb': model_size_mb,
        'training_dir': str(training_dir)
    }
    
    if results_csv.exists():
        df = pd.read_csv(results_csv)
        df.columns = df.columns.str.strip()
        
        # Get final metrics
        final_row = df.iloc[-1]
        
        summary['epochs'] = len(df)
        summary['final_train_loss'] = float(final_row.get('train/loss', 0))
        summary['final_val_loss'] = float(final_row.get('val/loss', 0))
        
        # Classification metrics
        if 'metrics/accuracy_top1' in df.columns:
            summary['final_accuracy_top1'] = float(final_row['metrics/accuracy_top1'])
            summary['final_accuracy_top5'] = float(final_row.get('metrics/accuracy_top5', 0))
    
    # Save summary
    with open(output_dir / 'model_summary.txt', 'w', encoding='utf-8') as f:
        f.write("="*60 + "\n")
        f.write("MODEL PERFORMANCE SUMMARY\n")
        f.write("="*60 + "\n\n")
        
        f.write("MODEL INFORMATION\n")
        f.write("-"*60 + "\n")
        f.write(f"Model path: {summary['model_path']}\n")
        f.write(f"Model size: {summary['model_size_mb']:.2f} MB\n")
        f.write(f"Training directory: {summary['training_dir']}\n\n")
        
        if 'epochs' in summary:
            f.write("TRAINING METRICS\n")
            f.write("-"*60 + "\n")
            f.write(f"Total epochs: {summary['epochs']}\n")
            f.write(f"Final train loss: {summary['final_train_loss']:.4f}\n")
            f.write(f"Final val loss: {summary['final_val_loss']:.4f}\n")
            
            if 'final_accuracy_top1' in summary:
                f.write(f"Final accuracy (top-1): {summary['final_accuracy_top1']*100:.2f}%\n")
                f.write(f"Final accuracy (top-5): {summary['final_accuracy_top5']*100:.2f}%\n")
    
    print(f"  ✓ Model summary saved")
    
    return summary


def generate_training_curves(training_dir: Path, output_dir: Path):
    """
    Generate all training curve plots
    
    Returns:
        dict with plot paths
    """
    print("\n📈 Generating Training Curves...")
    
    # Load metrics
    results_csv = training_dir / "results.csv"
    if not results_csv.exists():
        raise FileNotFoundError(f"results.csv not found in {training_dir}")
    
    df = pd.read_csv(results_csv)
    df.columns = df.columns.str.strip()
    
    epochs = df['epoch'].tolist() if 'epoch' in df.columns else list(range(1, len(df) + 1))
    
    plots_created = []
    
    # 1. Loss plot
    if 'train/loss' in df.columns and 'val/loss' in df.columns:
        fig = _fig((10, 6))
        ax = fig.subplots()
        ax.plot(epochs, df['train/loss'], 'b-', label='Train Loss', linewidth=2)
        ax.plot(epochs, df['val/loss'], 'r-', label='Validation Loss', linewidth=2)
        ax.set_xlabel('Epoch', fontsize=12)
        ax.set_ylabel('Loss', fontsize=12)
        ax.set_title('Training and Validation Loss', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        fig.savefig(output_dir / 'training_loss.png', dpi=300, bbox_inches='tight')
        plots_created.append('training_loss.png')
    
    # 2. Accuracy plot
    if 'metrics/accuracy_top1' in df.columns:
        fig = _fig((10, 6))
        ax = fig.subplots()
        ax.plot(epochs, df['metrics/accuracy_top1'] * 100, 'g-', 
                label='Top-1 Accuracy', linewidth=2)
        if 'metrics/accuracy_top5' in df.columns:
            ax.plot(epochs, df['metrics/accuracy_top5'] * 100, 'orange', 
                    label='Top-5 Accuracy', linewidth=2)
        ax.set_xlabel('Epoch', fontsize=12)
        ax.set_ylabel('Accuracy (%)', fontsize=12)
        ax.set_title('Model Accuracy Over Training', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_ylim([0, 100])
        fig.tight_layout()
        fig.savefig(output_dir / 'training_accuracy.png', dpi=300, bbox_inches='tight')
        plots_created.append('training_accuracy.png')
    
    # 3. Learning rate plot
    if 'lr/pg0' in df.columns:
        fig = _fig((10, 6))
        ax = fig.subplots()
        ax.plot(epochs, df['lr/pg0'], 'purple', linewidth=2)
        ax.set_xlabel('Epoch', fontsize=12)
        ax.set_ylabel('Learning Rate', fontsize=12)
        ax.set_title('Learning Rate Schedule', fontsize=14, fontweight='bold')
        ax.set_yscale('log')
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        fig.savefig(output_dir / 'learning_rate.png', dpi=300, bbox_inches='tight')
        plots_created.append('learning_rate.png')
    
    # 4. Combined metrics plot (2x2 grid)
    fig = _fig((14, 10))
    axes = fig.subplots(2, 2)
    
    # Loss
    if 'train/loss' in df.columns and 'val/loss' in df.columns:
        axes[0, 0].plot(epochs, df['train/loss'], 'b-', label='Train', linewidth=2)
        axes[0, 0].plot(epochs, df['val/loss'], 'r-', label='Validation', linewidth=2)
        axes[0, 0].set_xlabel('Epoch')
        axes[0, 0].set_ylabel('Loss')
        axes[0, 0].set_title('Loss')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
    
    # Accuracy
    if 'metrics/accuracy_top1' in df.columns:
        axes[0, 1].plot(epochs, df['metrics/accuracy_top1'] * 100, 'g-', linewidth=2)
        axes[0, 1].set_xlabel('Epoch')
        axes[0, 1].set_ylabel('Accuracy (%)')
        axes[0, 1].set_title('Top-1 Accuracy')
        axes[0, 1].grid(True, alpha=0.3)
        axes[0, 1].set_ylim([0, 100])
    
    # Learning rate
    if 'lr/pg0' in df.columns:
        axes[1, 0].plot(epochs, df['lr/pg0'], 'purple', linewidth=2)
        axes[1, 0].set_xlabel('Epoch')
        axes[1, 0].set_ylabel('Learning Rate')
        axes[1, 0].set_title('Learning Rate')
        axes[1, 0].set_yscale('log')
        axes[1, 0].grid(True, alpha=0.3)
    
    # Loss difference (overfitting indicator)
    if 'train/loss' in df.columns and 'val/loss' in df.columns:
        loss_diff = np.array(df['val/loss']) - np.array(df['train/loss'])
        axes[1, 1].plot(epochs, loss_diff, 'orange', linewidth=2)
        axes[1, 1].axhline(y=0, color='k', linestyle='--', alpha=0.3)
        axes[1, 1].set_xlabel('Epoch')
        axes[1, 1].set_ylabel('Loss Difference')
        axes[1, 1].set_title('Overfitting Indicator (Val - Train)')
        axes[1, 1].grid(True, alpha=0.3)
    
    fig.tight_layout()
    fig.savefig(output_dir / 'training_summary.png', dpi=300, bbox_inches='tight')
    plots_created.append('training_summary.png')
    
    print(f"  ✓ Generated {len(plots_created)} training curve plots")
    
    return {'plots': plots_created}


def generate_per_class_performance(model_path: Path, val_dataset_dir: Path,
                                   output_dir: Path, class_names: list):
    """
    Generate detailed per-class performance analysis
    
    Returns:
        dict with per-class metrics
    """
    print("\n📊 Generating Per-Class Performance Analysis...")
    
    # Load model
    model = _load_model(model_path)
    
    # Selaraskan urutan kelas dengan model (lihat catatan pada confusion matrix).
    _model_names = model.names
    class_names = [_model_names[i] for i in sorted(_model_names)]
    
    # Collect predictions per class
    class_data = {name: {'correct': 0, 'total': 0, 'confidences': []} 
                  for name in class_names}
    
    for class_dir in val_dataset_dir.iterdir():
        if class_dir.is_dir() and class_dir.name in class_names:
            true_label = class_dir.name
            
            for img_path in list(class_dir.glob('*.jpg')) + list(class_dir.glob('*.jpeg')) + list(class_dir.glob('*.png')):
                if img_path.name.startswith('.'):
                    continue
                
                results = model(str(img_path), verbose=False)
                result = results[0]
                
                probs = result.probs
                pred_idx = int(probs.top1)
                pred_label = class_names[pred_idx]
                confidence = float(probs.top1conf)
                
                class_data[true_label]['total'] += 1
                class_data[true_label]['confidences'].append(confidence)
                
                if pred_label == true_label:
                    class_data[true_label]['correct'] += 1
    
    # Calculate metrics
    results = []
    for class_name in class_names:
        data = class_data[class_name]
        accuracy = data['correct'] / data['total'] if data['total'] > 0 else 0
        mean_conf = np.mean(data['confidences']) if data['confidences'] else 0
        std_conf = np.std(data['confidences']) if data['confidences'] else 0
        
        results.append({
            'class': class_name,
            'total_samples': data['total'],
            'correct': data['correct'],
            'accuracy': accuracy,
            'mean_confidence': mean_conf,
            'std_confidence': std_conf
        })
    
    # Save to file
    with open(output_dir / 'per_class_performance.txt', 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("PER-CLASS PERFORMANCE ANALYSIS\n")
        f.write("="*80 + "\n\n")
        
        f.write(f"{'Class':<20} {'Samples':<10} {'Correct':<10} {'Accuracy':<12} "
               f"{'Mean Conf':<12} {'Std Conf':<12}\n")
        f.write("-"*80 + "\n")
        
        for r in results:
            f.write(f"{r['class']:<20} {r['total_samples']:<10} {r['correct']:<10} "
                   f"{r['accuracy']*100:<11.2f}% {r['mean_confidence']:<12.4f} "
                   f"{r['std_confidence']:<12.4f}\n")
    
    # Create bar plot
    fig = _fig((14, 6))
    ax1, ax2 = fig.subplots(1, 2)
    
    # Accuracy per class
    classes = [r['class'] for r in results]
    accuracies = [r['accuracy'] * 100 for r in results]
    
    ax1.bar(classes, accuracies, color=['#28a745', '#ffc107', '#fd7e14', '#dc3545'])
    ax1.set_ylabel('Accuracy (%)', fontsize=12)
    ax1.set_title('Per-Class Accuracy', fontsize=14, fontweight='bold')
    ax1.set_ylim([0, 100])
    ax1.grid(axis='y', alpha=0.3)
    
    # Mean confidence per class
    mean_confs = [r['mean_confidence'] for r in results]
    
    ax2.bar(classes, mean_confs, color=['#28a745', '#ffc107', '#fd7e14', '#dc3545'])
    ax2.set_ylabel('Mean Confidence', fontsize=12)
    ax2.set_title('Per-Class Mean Confidence', fontsize=14, fontweight='bold')
    ax2.set_ylim([0, 1])
    ax2.grid(axis='y', alpha=0.3)
    
    fig.tight_layout()
    fig.savefig(output_dir / 'per_class_performance.png', dpi=300, bbox_inches='tight')
    
    print(f"  ✓ Per-class performance analysis saved")
    
    return {'results': results}


def generate_training_report(model_path: Path, training_dir: Path, 
                             val_dataset_dir: Path, output_dir: Path,
                             class_names: list):
    """
    Generate comprehensive training report
    
    Returns:
        dict with all report data
    """
    print("\n📋 Generating Comprehensive Training Report...")
    
    # Load training metrics
    results_csv = training_dir / "results.csv"
    df = pd.read_csv(results_csv)
    df.columns = df.columns.str.strip()
    
    # Model info
    model_size_mb = model_path.stat().st_size / (1024 * 1024)
    
    # Final metrics
    final_row = df.iloc[-1]
    
    # Generate report
    with open(output_dir / 'training_report.txt', 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("COMPREHENSIVE TRAINING REPORT\n")
        f.write("="*80 + "\n\n")
        
        f.write("MODEL INFORMATION\n")
        f.write("-"*80 + "\n")
        f.write(f"Model Path: {model_path}\n")
        f.write(f"Model Size: {model_size_mb:.2f} MB\n")
        f.write(f"Training Directory: {training_dir}\n")
        f.write(f"Total Epochs: {len(df)}\n\n")
        
        f.write("FINAL TRAINING METRICS\n")
        f.write("-"*80 + "\n")
        if 'train/loss' in df.columns:
            f.write(f"Final Train Loss: {final_row['train/loss']:.4f}\n")
        if 'val/loss' in df.columns:
            f.write(f"Final Validation Loss: {final_row['val/loss']:.4f}\n")
        if 'metrics/accuracy_top1' in df.columns:
            f.write(f"Final Top-1 Accuracy: {final_row['metrics/accuracy_top1']*100:.2f}%\n")
        if 'metrics/accuracy_top5' in df.columns:
            f.write(f"Final Top-5 Accuracy: {final_row['metrics/accuracy_top5']*100:.2f}%\n")
        
        f.write("\n")
        f.write("BEST METRICS (During Training)\n")
        f.write("-"*80 + "\n")
        if 'val/loss' in df.columns:
            best_loss_epoch = df['val/loss'].idxmin() + 1
            best_loss = df['val/loss'].min()
            f.write(f"Best Validation Loss: {best_loss:.4f} (Epoch {best_loss_epoch})\n")
        
        if 'metrics/accuracy_top1' in df.columns:
            best_acc_epoch = df['metrics/accuracy_top1'].idxmax() + 1
            best_acc = df['metrics/accuracy_top1'].max()
            f.write(f"Best Top-1 Accuracy: {best_acc*100:.2f}% (Epoch {best_acc_epoch})\n")
        
        f.write("\n")
        f.write("TRAINING STABILITY\n")
        f.write("-"*80 + "\n")
        if 'train/loss' in df.columns and 'val/loss' in df.columns:
            loss_diff = final_row['val/loss'] - final_row['train/loss']
            f.write(f"Final Loss Difference (Val - Train): {loss_diff:.4f}\n")
            if loss_diff < 0.05:
                f.write("  → Good: Model is well-fitted\n")
            elif loss_diff < 0.15:
                f.write("  → Acceptable: Slight overfitting\n")
            else:
                f.write("  → Warning: Possible overfitting\n")
        
        f.write("\n")
        f.write("DATASET INFORMATION\n")
        f.write("-"*80 + "\n")
        f.write(f"Validation Dataset: {val_dataset_dir}\n")
        f.write(f"Classes: {', '.join(class_names)}\n")
        
        # Count samples per class
        for class_name in class_names:
            class_dir = val_dataset_dir / class_name
            if class_dir.exists():
                count = len(list(class_dir.glob('*.jpg'))) + \
                       len(list(class_dir.glob('*.jpeg'))) + \
                       len(list(class_dir.glob('*.png')))
                f.write(f"  {class_name}: {count} images\n")
    
    print(f"  ✓ Training report saved")
    
    return {'report_path': output_dir / 'training_report.txt'}


def _smooth_curve(y, f: float = 0.05):
    """
    Smoothing box-filter mengikuti gaya plot results.png Ultralytics.

    Menghasilkan garis tren (rata-rata bergerak) yang ditumpangkan pada nilai
    per-epoch, sehingga legenda tiap subplot punya dua entri yang jelas.
    """
    y = np.asarray(y, dtype=float)
    if len(y) < 3:
        return y
    nf = round(len(y) * f * 2) // 2 + 1  # jumlah elemen filter (ganjil)
    nf = max(nf, 3)
    half = nf // 2
    yp = np.concatenate((np.full(half, y[0]), y, np.full(half, y[-1])))
    return np.convolve(yp, np.ones(nf) / nf, mode="valid")[:len(y)]


def _curve_label(col: str, lang: str):
    """Kembalikan (judul subplot, label sumbu Y) untuk sebuah kolom metrik."""
    en = {
        "train/box_loss": ("Box Loss (Train)", "Loss"),
        "train/cls_loss": ("Cls Loss (Train)", "Loss"),
        "train/dfl_loss": ("DFL Loss (Train)", "Loss"),
        "val/box_loss": ("Box Loss (Validation)", "Loss"),
        "val/cls_loss": ("Cls Loss (Validation)", "Loss"),
        "val/dfl_loss": ("DFL Loss (Validation)", "Loss"),
        "metrics/precision(B)": ("Precision", "Precision"),
        "metrics/recall(B)": ("Recall", "Recall"),
        "metrics/mAP50(B)": ("mAP@0.5", "mAP"),
        "metrics/mAP50-95(B)": ("mAP@0.5:0.95", "mAP"),
        "train/loss": ("Loss (Train)", "Loss"),
        "val/loss": ("Loss (Validation)", "Loss"),
        "metrics/accuracy_top1": ("Top-1 Accuracy", "Accuracy"),
        "metrics/accuracy_top5": ("Top-5 Accuracy", "Accuracy"),
    }
    idn = {
        "train/box_loss": ("Box Loss (Latih)", "Loss"),
        "train/cls_loss": ("Cls Loss (Latih)", "Loss"),
        "train/dfl_loss": ("DFL Loss (Latih)", "Loss"),
        "val/box_loss": ("Box Loss (Validasi)", "Loss"),
        "val/cls_loss": ("Cls Loss (Validasi)", "Loss"),
        "val/dfl_loss": ("DFL Loss (Validasi)", "Loss"),
        "metrics/precision(B)": ("Presisi", "Presisi"),
        "metrics/recall(B)": ("Recall", "Recall"),
        "metrics/mAP50(B)": ("mAP@0,5", "mAP"),
        "metrics/mAP50-95(B)": ("mAP@0,5:0,95", "mAP"),
        "train/loss": ("Loss (Latih)", "Loss"),
        "val/loss": ("Loss (Validasi)", "Loss"),
        "metrics/accuracy_top1": ("Akurasi Top-1", "Akurasi"),
        "metrics/accuracy_top5": ("Akurasi Top-5", "Akurasi"),
    }
    return (idn if lang == "id" else en).get(col, (col, ""))


def generate_labeled_results_curves(results_csv: Path, output_dir: Path,
                                    run_label: str = None, lang: str = "id"):
    """
    Regenerasi kurva pelatihan YOLO dari results.csv dengan LABEL LENGKAP.

    Memperbaiki kekurangan results.png bawaan Ultralytics (tanpa label sumbu,
    legenda hanya di satu subplot). Setiap subplot mendapat: judul, label sumbu
    X (Epoch), label sumbu Y (Loss/Presisi/Recall/mAP/Akurasi), grid, dan
    legenda (nilai per-epoch + garis tren). Mendukung model deteksi (grid 2x5)
    maupun klasifikasi (grid 2x2), dalam Bahasa Indonesia ('id') atau Inggris
    ('en').

    Returns:
        dict berisi nama file, path, task, lang, dan jumlah epoch.
    """
    results_csv = Path(results_csv)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if not results_csv.exists():
        raise FileNotFoundError(f"results.csv tidak ditemukan: {results_csv}")

    df = pd.read_csv(results_csv)
    df.columns = df.columns.str.strip()
    epochs = df["epoch"].tolist() if "epoch" in df.columns else list(range(1, len(df) + 1))
    run_label = run_label or results_csv.parent.name
    n = len(df)

    is_detect = "train/box_loss" in df.columns
    if is_detect:
        layout = ["train/box_loss", "train/cls_loss", "train/dfl_loss",
                  "metrics/precision(B)", "metrics/recall(B)",
                  "val/box_loss", "val/cls_loss", "val/dfl_loss",
                  "metrics/mAP50(B)", "metrics/mAP50-95(B)"]
        nrows, ncols, figsize = 2, 5, (19, 7.5)
        if lang == "id":
            suptitle = f"Kurva Pelatihan YOLOv11n — Deteksi Panel ({run_label}, {n} epoch)"
        else:
            suptitle = f"YOLOv11n Training Curves — Panel Detection ({run_label}, {n} epochs)"
        fname = f"kurva_pelatihan_deteksi_{lang}.png"
    else:
        layout = ["train/loss", "val/loss",
                  "metrics/accuracy_top1", "metrics/accuracy_top5"]
        nrows, ncols, figsize = 2, 2, (11, 8.5)
        if lang == "id":
            suptitle = f"Kurva Pelatihan YOLOv11n-cls — Klasifikasi Kekotoran ({run_label}, {n} epoch)"
        else:
            suptitle = f"YOLOv11n-cls Training Curves — Dirtiness Classification ({run_label}, {n} epochs)"
        fname = f"kurva_pelatihan_klasifikasi_{lang}.png"

    if lang == "id":
        legend_raw, legend_smooth = "Nilai per-epoch", "Tren (rata-rata bergerak)"
    else:
        legend_raw, legend_smooth = "Per-epoch", "Smoothed trend"

    fig = _fig(figsize)
    axes = fig.subplots(nrows, ncols)
    axes = np.array(axes).reshape(-1)

    for i, col in enumerate(layout):
        ax = axes[i]
        if col not in df.columns:
            ax.axis("off")
            continue
        y = np.asarray(df[col], dtype=float)
        title, ylab = _curve_label(col, lang)
        ax.plot(epochs, y, color="#1f77b4", marker="o", markersize=2.5,
                linewidth=1.0, label=legend_raw)
        ax.plot(epochs, _smooth_curve(y), color="#ff7f0e", linestyle=":",
                linewidth=2.0, label=legend_smooth)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Epoch", fontsize=9)
        ax.set_ylabel(ylab, fontsize=9)
        ax.grid(True, alpha=0.3, linestyle="--", linewidth=0.6)
        ax.legend(fontsize=8, loc="best", framealpha=0.9)
        if any(k in col for k in ("precision", "recall", "mAP", "accuracy")):
            ax.set_ylim(-0.02, 1.05)

    for j in range(len(layout), len(axes)):
        axes[j].axis("off")

    fig.suptitle(suptitle, fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    out = output_dir / fname
    fig.savefig(out, dpi=300, bbox_inches="tight")

    print(f"  ✓ Kurva berlabel disimpan: {fname}")
    return {
        "file": fname,
        "path": str(out),
        "task": "detect" if is_detect else "classify",
        "lang": lang,
        "epochs": n,
    }


# Example usage
if __name__ == "__main__":
    # Paths
    model_path = Path("runs/classify/dirt_classification_v1/weights/best.pt")
    val_dataset_dir = Path("dataset/classification/val")
    output_dir = Path("analysis_output")
    output_dir.mkdir(exist_ok=True)
    
    class_names = ['bersih', 'kotor_ringan', 'kotor_sedang', 'kotor_berat']
    
    # Generate all analyses
    cm_analysis = generate_confusion_matrix_analysis(model_path, val_dataset_dir, 
                                                     output_dir, class_names)
    
    error_analysis = generate_error_analysis(model_path, val_dataset_dir,
                                            output_dir, class_names)
    
    # Find a test image
    test_image = next(val_dataset_dir.glob('*/*.jpg'))
    speed_test = generate_inference_speed_test(model_path, test_image, output_dir)
    
    training_dir = model_path.parent.parent
    model_summary = generate_model_summary(model_path, training_dir, output_dir)
    
    print("\n✅ All analyses completed!")
    print(f"   Output directory: {output_dir}")
