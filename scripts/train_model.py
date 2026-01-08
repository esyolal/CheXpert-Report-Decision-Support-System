"""
Fixed Model Training Script V2 - Aggressive Masking (No Placeholders)
======================================================================
This script trains using V2 data with aggressive keyword removal.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import yaml
from pathlib import Path

from src.models.trainer import ChestXRayTrainer

# Load config
config_path = Path(__file__).parent.parent / "configs" / "config.yaml"
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

def main():
    # Use V2 fixed processed data
    processed_file = Path(config['data']['processed_dir']) / "dataset_processed.xlsx"
    
    if not processed_file.exists():
        print(f"ERROR: V2 fixed processed data not found: {processed_file}")
        print("Please run scripts/prepare_data_fixed_v2.py first")
        return
    
    print(f"Loading V2 fixed processed data: {processed_file}")
    df = pd.read_excel(processed_file)
    
    train_df = df[df['split'] == 'train'].copy()
    val_df = df[df['split'] == 'val'].copy()
    test_df = df[df['split'] == 'test'].copy()
    
    print(f"\nData splits:")
    print(f"  Train: {len(train_df)}")
    print(f"  Val:   {len(val_df)}")
    print(f"  Test:  {len(test_df)}")
    
    label_cols = [f"label_{disease}" for disease in config['labels']['diseases']]
    
    trainer = ChestXRayTrainer(
        model_name=config['model']['base_model'],
        label_cols=label_cols,
        text_max_len=config['text']['max_length'],
        output_dir=config['training']['output_dir'],
        seed=config['data']['seed']
    )
    
    print("\n" + "="*80)
    print("TRAINING MODEL V2 - AGGRESSIVE MASKING (NO PLACEHOLDERS)")
    print("="*80)
    print("\nKey differences:")
    print("- Keywords REMOVED (not replaced with placeholders)")
    print("- Diagnostic phrases removed")
    print("- Expected: Realistic AUC (0.85-0.95) if no leakage")
    print("="*80)
    
    learning_rate = float(config['training']['learning_rate']) if isinstance(config['training']['learning_rate'], str) else config['training']['learning_rate']
    warmup_ratio = float(config['training']['warmup_ratio']) if isinstance(config['training']['warmup_ratio'], str) else config['training']['warmup_ratio']
    
    results = trainer.train(
        train_df=train_df,
        val_df=val_df,
        test_df=test_df,
        batch_size=int(config['training']['batch_size']),
        gradient_accumulation_steps=int(config['training']['gradient_accumulation_steps']),
        learning_rate=learning_rate,
        num_epochs=int(config['training']['num_epochs']),
        warmup_ratio=warmup_ratio
    )
    
    print("\n" + "="*80)
    print("TRAINING COMPLETE V2")
    print("="*80)
    print("\nModel saved to:", config['training']['output_dir'] + "_fixed_v2")
    print("\nReview metrics:")
    print("- If AUC ~0.85-0.95: Genuine clinical understanding (GOOD)")
    print("- If AUC still ~1.00: Further investigation needed")

if __name__ == "__main__":
    main()


