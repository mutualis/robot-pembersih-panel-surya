"""
Confidence Score Analysis and Ablation Study
For weighted score formula optimization
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from typing import Dict, List, Tuple
import pandas as pd


def calculate_weighted_score(weight: float, confidence: float, alpha: float = 0.7) -> float:
    """
    Calculate weighted score using hybrid formula
    
    Args:
        weight: Category weight (0, 1, 2, 3)
        confidence: Confidence score (0-1)
        alpha: Deterministic component ratio (default 0.7 for 70:30)
    
    Returns:
        Weighted score
    """
    return 100 * weight * (alpha + (1 - alpha) * confidence)


def analyze_confidence_distribution(confidences: List[float], 
                                   categories: List[str]) -> Dict:
    """
    Analyze confidence score distribution
    
    Args:
        confidences: List of confidence scores
        categories: List of corresponding categories
    
    Returns:
        Dictionary with statistics
    """
    confidences = np.array(confidences)
    
    # Overall statistics
    stats = {
        'mean': np.mean(confidences),
        'median': np.median(confidences),
        'std': np.std(confidences),
        'min': np.min(confidences),
        'max': np.max(confidences)
    }
    
    # Distribution by range
    ranges = {
        'very_high': np.sum(confidences >= 0.9),
        'high': np.sum((confidences >= 0.8) & (confidences < 0.9)),
        'medium': np.sum((confidences >= 0.7) & (confidences < 0.8)),
        'low': np.sum(confidences < 0.7)
    }
    
    total = len(confidences)
    percentages = {k: (v / total * 100) for k, v in ranges.items()}
    
    # Per-class statistics
    unique_categories = list(set(categories))
    per_class = {}
    
    for cat in unique_categories:
        mask = np.array(categories) == cat
        cat_conf = confidences[mask]
        per_class[cat] = {
            'mean': np.mean(cat_conf),
            'median': np.median(cat_conf),
            'min': np.min(cat_conf),
            'max': np.max(cat_conf)
        }
    
    return {
        'overall': stats,
        'distribution': ranges,
        'percentages': percentages,
        'per_class': per_class
    }


def plot_confidence_histogram(confidences: List[float],
                              save_path: str = None,
                              use_percentage: bool = True):
    """
    Plot confidence score histogram

    Args:
        confidences: List of confidence scores
        save_path: Path to save figure (optional)
        use_percentage: If True, y-axis shows percentage (default True)
    """
    # Figure thread-safe (Agg, tanpa Tk manager) agar aman dipanggil dari worker thread
    fig = Figure(figsize=(10, 6))
    FigureCanvasAgg(fig)
    ax = fig.subplots()

    bins = [0, 0.6, 0.7, 0.8, 0.9, 1.0]

    if use_percentage:
        weights = [100 / len(confidences)] * len(confidences)
        counts, edges, patches = ax.hist(confidences, bins=bins,
                                         weights=weights,
                                         edgecolor='black', alpha=0.7)
    else:
        counts, edges, patches = ax.hist(confidences, bins=bins,
                                         edgecolor='black', alpha=0.7)

    # Color code the bars
    colors = ['red', 'orange', 'yellow', 'lightgreen', 'green']
    for patch, color in zip(patches, colors[:len(patches)]):
        patch.set_facecolor(color)

    # Add threshold lines
    ax.axvline(x=0.7, color='red', linestyle='--', linewidth=2,
               label='Threshold: 0.7')
    ax.axvline(x=0.8, color='orange', linestyle='--', linewidth=2,
               label='Threshold: 0.8')
    ax.axvline(x=0.9, color='green', linestyle='--', linewidth=2,
               label='Threshold: 0.9')

    ax.set_xlabel('Confidence Score', fontsize=12)
    ax.set_ylabel('Persentase Sampel (%)' if use_percentage else 'Number of Samples', fontsize=12)
    ax.set_title('Distribution of Confidence Scores on Validation Dataset',
                 fontsize=14, fontweight='bold')
    ax.legend()
    ax.grid(axis='y', alpha=0.3)

    if save_path:
        fig.savefig(save_path, dpi=300, bbox_inches='tight')
    return fig


def compare_formulas(weight: float, confidences: List[float]) -> pd.DataFrame:
    """
    Compare three weighted score formulas
    
    Args:
        weight: Category weight
        confidences: List of confidence values to test
    
    Returns:
        DataFrame with comparison results
    """
    results = []
    
    for conf in confidences:
        deterministic = 100 * weight
        hybrid = 100 * weight * (0.7 + 0.3 * conf)
        full_conf = 100 * weight * conf
        
        results.append({
            'confidence': conf,
            'deterministic': deterministic,
            'hybrid': hybrid,
            'full_confidence': full_conf
        })
    
    return pd.DataFrame(results)


def ablation_study(weight: float, 
                   conf_min: float = 0.7, 
                   conf_max: float = 1.0) -> pd.DataFrame:
    """
    Perform ablation study on alpha parameter
    
    Args:
        weight: Category weight
        conf_min: Minimum confidence
        conf_max: Maximum confidence
    
    Returns:
        DataFrame with ablation results
    """
    alphas = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    results = []
    
    for alpha in alphas:
        score_min = 100 * weight * (alpha + (1 - alpha) * conf_min)
        score_max = 100 * weight * (alpha + (1 - alpha) * conf_max)
        
        # Calculate metrics
        separation = score_min  # Distance from zero
        modulation_range = score_max - score_min
        
        # Robustness: percentage of range that stays in correct strategy
        # For weight=2 (kotor sedang), correct range is 140-200
        if weight == 2:
            correct_min = 140
            correct_max = 200
            in_range = (score_min >= correct_min) and (score_max <= correct_max)
            robustness = 100.0 if in_range else 0.0
        else:
            robustness = 100.0  # Simplified for other weights
        
        total_score = separation + modulation_range + robustness
        
        results.append({
            'alpha': alpha,
            'ratio': f"{int(alpha*100)}:{int((1-alpha)*100)}",
            'score_min': round(score_min, 1),
            'score_max': round(score_max, 1),
            'separation': round(separation, 1),
            'modulation_range': round(modulation_range, 1),
            'robustness': round(robustness, 1),
            'total_score': round(total_score, 1)
        })
    
    return pd.DataFrame(results)


def plot_ablation_ranges(save_path: str = None):
    """
    Plot score ranges for different alpha values
    
    Args:
        save_path: Path to save figure (optional)
    """
    alphas = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    categories = ['Kotor Ringan', 'Kotor Sedang', 'Kotor Berat']
    weights = [1, 2, 3]
    conf_min, conf_max = 0.7, 1.0
    
    fig = Figure(figsize=(12, 8))
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    
    x = np.arange(len(categories))
    width = 0.12
    
    colors = plt.cm.viridis(np.linspace(0, 1, len(alphas)))
    
    for i, alpha in enumerate(alphas):
        mins = []
        maxs = []
        
        for w in weights:
            score_min = 100 * w * (alpha + (1 - alpha) * conf_min)
            score_max = 100 * w * (alpha + (1 - alpha) * conf_max)
            mins.append(score_min)
            maxs.append(score_max)
        
        offset = (i - len(alphas)/2) * width
        
        # Plot as error bars
        means = [(mi + ma) / 2 for mi, ma in zip(mins, maxs)]
        errors = [(ma - mi) / 2 for mi, ma in zip(mins, maxs)]
        
        label = f'α={alpha} ({"70:30" if alpha == 0.7 else f"{int(alpha*100)}:{int((1-alpha)*100)}"})'
        ax.bar(x + offset, means, width, yerr=errors, 
               label=label, color=colors[i], alpha=0.8,
               capsize=5, edgecolor='black', linewidth=0.5)
    
    ax.set_xlabel('Category', fontsize=12, fontweight='bold')
    ax.set_ylabel('Weighted Score', fontsize=12, fontweight='bold')
    ax.set_title('Score Ranges for Different α Values', 
                 fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(categories)
    ax.legend(loc='upper left', fontsize=9)
    ax.grid(axis='y', alpha=0.3)
    
    # Highlight α=0.7
    ax.axhline(y=120, color='red', linestyle='--', alpha=0.3, 
               label='Strategy Threshold')
    ax.axhline(y=220, color='red', linestyle='--', alpha=0.3)
    
    if save_path:
        fig.savefig(save_path, dpi=300, bbox_inches='tight')
    return fig


# Example usage
if __name__ == "__main__":
    # Generate sample data (replace with actual validation data)
    np.random.seed(42)
    
    # Simulate confidence scores (92% > 0.9, 7% 0.8-0.9, 1% 0.7-0.8)
    n_samples = 560
    confidences = []
    categories = []
    
    for _ in range(int(n_samples * 0.92)):
        confidences.append(np.random.uniform(0.9, 0.999))
        categories.append(np.random.choice(['bersih', 'kotor_ringan', 
                                           'kotor_sedang', 'kotor_berat']))
    
    for _ in range(int(n_samples * 0.07)):
        confidences.append(np.random.uniform(0.8, 0.9))
        categories.append(np.random.choice(['kotor_ringan', 'kotor_sedang']))
    
    for _ in range(int(n_samples * 0.01)):
        confidences.append(np.random.uniform(0.7, 0.8))
        categories.append('kotor_ringan')
    
    # Analyze distribution
    print("=== Confidence Distribution Analysis ===")
    stats = analyze_confidence_distribution(confidences, categories)
    print(f"\nOverall Statistics:")
    print(f"  Mean: {stats['overall']['mean']:.3f}")
    print(f"  Median: {stats['overall']['median']:.3f}")
    print(f"  Std Dev: {stats['overall']['std']:.3f}")
    print(f"  Min: {stats['overall']['min']:.3f}")
    print(f"  Max: {stats['overall']['max']:.3f}")
    
    print(f"\nDistribution by Range:")
    for range_name, percentage in stats['percentages'].items():
        print(f"  {range_name}: {percentage:.1f}%")
    
    # Plot histogram
    plot_confidence_histogram(confidences, 
                             save_path='confidence_histogram.png')
    
    # Compare formulas
    print("\n=== Formula Comparison (Kotor Sedang, w=2) ===")
    comparison = compare_formulas(2, [0.72, 0.75, 0.85, 0.95])
    print(comparison.to_string(index=False))
    
    # Ablation study
    print("\n=== Ablation Study (Kotor Sedang, w=2) ===")
    ablation = ablation_study(2)
    print(ablation.to_string(index=False))
    
    # Plot ablation ranges
    plot_ablation_ranges(save_path='ablation_ranges.png')
    
    print("\n✅ Analysis complete! Check generated PNG files.")
