import sys
import os
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from sklearn.metrics import roc_curve, auc, confusion_matrix, classification_report
import yaml

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

config_path = Path(__file__).parent.parent / "configs" / "config.yaml"
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

diseases = config['labels']['diseases']
output_dir = Path("figures")
output_dir.mkdir(exist_ok=True)

sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 8)
plt.rcParams['font.size'] = 11

def load_training_history(checkpoint_dir):
    trainer_state_path = Path(checkpoint_dir) / "trainer_state.json"
    if not trainer_state_path.exists():
        return None
    
    with open(trainer_state_path, 'r') as f:
        trainer_state = json.load(f)
    
    log_history = trainer_state.get('log_history', [])
    
    train_losses = []
    eval_losses = []
    eval_aucs = {disease: [] for disease in diseases}
    steps = []
    epochs = []
    
    for entry in log_history:
        if 'loss' in entry and 'eval_loss' not in entry:
            train_losses.append(entry['loss'])
            steps.append(entry.get('step', len(train_losses)))
            epochs.append(entry.get('epoch', 0))
        
        if 'eval_loss' in entry:
            eval_losses.append(entry['eval_loss'])
            for disease in diseases:
                key = f"eval_auc_{disease}"
                if key in entry:
                    eval_aucs[disease].append(entry[key])
    
    return {
        'train_losses': train_losses,
        'eval_losses': eval_losses,
        'eval_aucs': eval_aucs,
        'steps': steps[:len(train_losses)],
        'epochs': epochs[:len(train_losses)]
    }

def plot_training_curves(history, output_path):
    if history is None:
        print("No training history found")
        return
    
    fig, axes = plt.subplots(2, 2, figsize=(15, 12))
    
    steps = history['steps']
    train_losses = history['train_losses']
    eval_losses = history['eval_losses']
    
    axes[0, 0].plot(steps, train_losses, label='Training Loss', linewidth=2, color='#2E86AB')
    if eval_losses:
        # Eval happens at end of each epoch, so we need to map eval points to training steps
        # Assuming eval happens at regular intervals
        eval_interval = len(steps) // max(len(eval_losses), 1) if len(eval_losses) > 0 else len(steps)
        eval_steps = [steps[min(i * eval_interval, len(steps) - 1)] for i in range(len(eval_losses))]
        if len(eval_steps) != len(eval_losses):
            # Fallback: use last N steps
            eval_steps = steps[-len(eval_losses):] if len(eval_losses) <= len(steps) else steps
        axes[0, 0].plot(eval_steps[:len(eval_losses)], eval_losses, label='Validation Loss', linewidth=2, color='#A23B72', marker='o', markersize=4)
    axes[0, 0].set_xlabel('Training Steps', fontsize=12)
    axes[0, 0].set_ylabel('Loss', fontsize=12)
    axes[0, 0].set_title('Training and Validation Loss', fontsize=14, fontweight='bold')
    axes[0, 0].legend()
    axes[0, 0].grid(True, alpha=0.3)
    
    axes[0, 1].plot(steps, train_losses, label='Training Loss', linewidth=2, color='#2E86AB')
    axes[0, 1].set_xlabel('Training Steps', fontsize=12)
    axes[0, 1].set_ylabel('Loss', fontsize=12)
    axes[0, 1].set_title('Training Loss (Detailed)', fontsize=14, fontweight='bold')
    axes[0, 1].legend()
    axes[0, 1].grid(True, alpha=0.3)
    
    for disease in diseases:
        if disease in history['eval_aucs'] and len(history['eval_aucs'][disease]) > 0:
            aucs = history['eval_aucs'][disease]
            eval_steps = steps[-len(aucs):] if len(aucs) < len(steps) else steps
            axes[1, 0].plot(eval_steps, aucs, label=disease.replace('_', ' ').title(), linewidth=2, marker='o', markersize=4)
    
    axes[1, 0].set_xlabel('Training Steps', fontsize=12)
    axes[1, 0].set_ylabel('AUC Score', fontsize=12)
    axes[1, 0].set_title('Validation AUC by Disease', fontsize=14, fontweight='bold')
    axes[1, 0].legend()
    axes[1, 0].grid(True, alpha=0.3)
    axes[1, 0].set_ylim([0.95, 1.0])
    
    if eval_losses:
        epochs_list = list(range(1, len(eval_losses) + 1))
        axes[1, 1].plot(epochs_list, eval_losses, marker='o', linewidth=2, markersize=8, color='#A23B72')
        axes[1, 1].set_xlabel('Epoch', fontsize=12)
        axes[1, 1].set_ylabel('Validation Loss', fontsize=12)
        axes[1, 1].set_title('Validation Loss by Epoch', fontsize=14, fontweight='bold')
        axes[1, 1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {output_path}")

def plot_roc_curves(df, output_path):
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    
    for idx, disease in enumerate(diseases):
        ax = axes[idx]
        
        y_true = df[f'label_{disease}'].values
        y_score = df[f'prob_{disease}'].values
        
        fpr, tpr, _ = roc_curve(y_true, y_score)
        roc_auc = auc(fpr, tpr)
        
        ax.plot(fpr, tpr, color='#2E86AB', lw=3, label=f'ROC (AUC = {roc_auc:.4f})')
        ax.plot([0, 1], [0, 1], color='gray', lw=2, linestyle='--', label='Random')
        ax.set_xlim([0.0, 1.0])
        ax.set_ylim([0.0, 1.05])
        ax.set_xlabel('False Positive Rate', fontsize=12)
        ax.set_ylabel('True Positive Rate', fontsize=12)
        ax.set_title(f'{disease.replace("_", " ").title()}\nROC Curve', fontsize=13, fontweight='bold')
        ax.legend(loc="lower right", fontsize=10)
        ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {output_path}")

def plot_confusion_matrices(df, output_path):
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    
    for idx, disease in enumerate(diseases):
        ax = axes[idx]
        
        y_true = df[f'label_{disease}'].values
        y_pred = df[f'pred_{disease}'].values
        
        cm = confusion_matrix(y_true, y_pred)
        
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=ax, 
                   cbar_kws={'label': 'Count'}, vmin=0, vmax=cm.max())
        ax.set_xlabel('Predicted', fontsize=12)
        ax.set_ylabel('Actual', fontsize=12)
        ax.set_title(f'{disease.replace("_", " ").title()}\nConfusion Matrix', fontsize=13, fontweight='bold')
        ax.set_xticklabels(['Negative', 'Positive'])
        ax.set_yticklabels(['Negative', 'Positive'])
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {output_path}")

def plot_metrics_comparison(df, output_path):
    metrics_data = []
    
    for disease in diseases:
        y_true = df[f'label_{disease}'].values
        y_pred = df[f'pred_{disease}'].values
        y_score = df[f'prob_{disease}'].values
        
        fpr, tpr, _ = roc_curve(y_true, y_score)
        roc_auc = auc(fpr, tpr)
        
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        metrics_data.append({
            'Disease': disease.replace('_', ' ').title(),
            'AUC': roc_auc,
            'Precision': precision,
            'Recall': recall,
            'F1-Score': f1
        })
    
    metrics_df = pd.DataFrame(metrics_data)
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 12))
    
    x = np.arange(len(diseases))
    width = 0.6
    
    axes[0, 0].bar(x, metrics_df['AUC'], width, color='#2E86AB', alpha=0.8)
    axes[0, 0].set_ylabel('AUC Score', fontsize=12)
    axes[0, 0].set_title('ROC-AUC by Disease', fontsize=14, fontweight='bold')
    axes[0, 0].set_xticks(x)
    axes[0, 0].set_xticklabels([d.replace('_', ' ').title() for d in diseases], rotation=0)
    # Dynamic y-axis: use 0.95 as base, show range from min-0.01 to 1.0
    auc_min = metrics_df['AUC'].min()
    axes[0, 0].set_ylim([max(0.95, auc_min - 0.01), 1.0])
    axes[0, 0].grid(True, alpha=0.3, axis='y')
    for i, v in enumerate(metrics_df['AUC']):
        axes[0, 0].text(i, v + 0.0001, f'{v:.4f}', ha='center', va='bottom', fontsize=10)
    
    axes[0, 1].bar(x, metrics_df['F1-Score'], width, color='#A23B72', alpha=0.8)
    axes[0, 1].set_ylabel('F1-Score', fontsize=12)
    axes[0, 1].set_title('F1-Score by Disease', fontsize=14, fontweight='bold')
    axes[0, 1].set_xticks(x)
    axes[0, 1].set_xticklabels([d.replace('_', ' ').title() for d in diseases], rotation=0)
    # Dynamic y-axis: use 0.95 as base, show range from min-0.01 to 1.0
    f1_min = metrics_df['F1-Score'].min()
    axes[0, 1].set_ylim([max(0.95, f1_min - 0.01), 1.0])
    axes[0, 1].grid(True, alpha=0.3, axis='y')
    for i, v in enumerate(metrics_df['F1-Score']):
        axes[0, 1].text(i, v + 0.0001, f'{v:.4f}', ha='center', va='bottom', fontsize=10)
    
    x2 = np.arange(len(diseases))
    width2 = 0.35
    
    axes[1, 0].bar(x2 - width2/2, metrics_df['Precision'], width2, label='Precision', color='#F18F01', alpha=0.8)
    axes[1, 0].bar(x2 + width2/2, metrics_df['Recall'], width2, label='Recall', color='#C73E1D', alpha=0.8)
    axes[1, 0].set_ylabel('Score', fontsize=12)
    axes[1, 0].set_title('Precision and Recall by Disease', fontsize=14, fontweight='bold')
    axes[1, 0].set_xticks(x2)
    axes[1, 0].set_xticklabels([d.replace('_', ' ').title() for d in diseases], rotation=0)
    # Dynamic y-axis: use 0.95 as base, show range from min-0.01 to 1.0
    pr_min = min(metrics_df['Precision'].min(), metrics_df['Recall'].min())
    axes[1, 0].set_ylim([max(0.95, pr_min - 0.01), 1.0])
    axes[1, 0].legend()
    axes[1, 0].grid(True, alpha=0.3, axis='y')
    
    metrics_melted = metrics_df.melt(id_vars=['Disease'], 
                                     value_vars=['AUC', 'Precision', 'Recall', 'F1-Score'],
                                     var_name='Metric', value_name='Score')
    
    sns.barplot(data=metrics_melted, x='Disease', y='Score', hue='Metric', ax=axes[1, 1], palette='Set2')
    axes[1, 1].set_title('All Metrics Comparison', fontsize=14, fontweight='bold')
    axes[1, 1].set_ylabel('Score', fontsize=12)
    axes[1, 1].set_xlabel('Disease', fontsize=12)
    # Dynamic y-axis: use 0.95 as base, show range from min-0.01 to 1.0
    all_metrics_min = metrics_melted['Score'].min()
    axes[1, 1].set_ylim([max(0.95, all_metrics_min - 0.01), 1.0])
    axes[1, 1].tick_params(axis='x', rotation=0)
    axes[1, 1].legend(title='Metric', title_fontsize=10, fontsize=9)
    axes[1, 1].grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {output_path}")

def plot_prediction_distribution(df, output_path):
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    
    for idx, disease in enumerate(diseases):
        ax = axes[idx]
        
        prob_col = f'prob_{disease}'
        label_col = f'label_{disease}'
        
        positive_probs = df[df[label_col] == 1][prob_col].values
        negative_probs = df[df[label_col] == 0][prob_col].values
        
        ax.hist(negative_probs, bins=50, alpha=0.6, label='Negative', color='#2E86AB', density=True)
        ax.hist(positive_probs, bins=50, alpha=0.6, label='Positive', color='#A23B72', density=True)
        ax.axvline(x=0.5, color='red', linestyle='--', linewidth=2, label='Threshold (0.5)')
        ax.set_xlabel('Predicted Probability', fontsize=12)
        ax.set_ylabel('Density', fontsize=12)
        ax.set_title(f'{disease.replace("_", " ").title()}\nPrediction Distribution', fontsize=13, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {output_path}")

def main():
    print("="*60)
    print("GENERATING MODEL VISUALIZATIONS")
    print("="*60)
    
    checkpoint_dir = Path(config['training']['output_dir'])
    
    latest_checkpoint = None
    if checkpoint_dir.is_dir():
        checkpoint_dirs = [d for d in checkpoint_dir.iterdir() 
                          if d.is_dir() and d.name.startswith('checkpoint-')]
        if checkpoint_dirs:
            import re
            def get_checkpoint_num(path):
                match = re.search(r'checkpoint-(\d+)', path.name)
                return int(match.group(1)) if match else 0
            latest_checkpoint = max(checkpoint_dirs, key=get_checkpoint_num)
    
    if latest_checkpoint is None:
        print("No checkpoint found!")
        return
    
    print(f"Using checkpoint: {latest_checkpoint.name}")
    
    history = load_training_history(latest_checkpoint)
    if history:
        plot_training_curves(history, output_dir / "training_curves.png")
    
    predictions_file = checkpoint_dir / "test_predictions.csv"
    if not predictions_file.exists():
        print(f"Predictions file not found: {predictions_file}")
        return
    
    df = pd.read_csv(predictions_file)
    print(f"\nLoaded predictions: {len(df)} samples")
    
    plot_roc_curves(df, output_dir / "roc_curves.png")
    plot_confusion_matrices(df, output_dir / "confusion_matrices.png")
    plot_metrics_comparison(df, output_dir / "metrics_comparison.png")
    plot_prediction_distribution(df, output_dir / "prediction_distribution.png")
    
    print("\n" + "="*60)
    print("ALL VISUALIZATIONS GENERATED")
    print("="*60)
    print(f"Figures saved in: {output_dir}")

if __name__ == "__main__":
    main()



