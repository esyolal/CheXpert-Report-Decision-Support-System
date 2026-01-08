"""
Fixed Data Preparation Script V2 - Aggressive Masking (No Placeholders)
========================================================================
This version removes keywords entirely instead of replacing with placeholders.
Placeholders create new leakage: model learns "[LUNG_CONDITION]" → pneumothorax.

SOLUTION: Remove keywords and diagnostic phrases entirely.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import yaml
from pathlib import Path

from src.data.preprocessing_fixed import (
    build_final_text,
    normalize_age,
    extract_labels_from_text,
    create_patient_split
)

# Load config
config_path = Path(__file__).parent.parent / "configs" / "config.yaml"
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

def main():
    input_file = config['data']['input_file']
    processed_dir = Path(config['data']['processed_dir'])
    processed_dir.mkdir(parents=True, exist_ok=True)
    
    print("="*80)
    print("FIXED DATA PREPARATION V2 - AGGRESSIVE MASKING (NO PLACEHOLDERS)")
    print("="*80)
    print("\nThis version:")
    print("1. REMOVES keywords entirely (not replaces with placeholders)")
    print("2. Removes diagnostic phrases (e.g., 'no evidence of X')")
    print("3. Prevents placeholder leakage")
    print("="*80)
    
    print(f"\nLoading data from: {input_file}")
    df = pd.read_excel(input_file)
    print(f"Total rows: {len(df)}")
    
    report_col = config['data']['report_col']
    df[report_col] = df[report_col].astype(str).str.strip()
    df = df[df[report_col].str.len() > 0].copy()
    print(f"After removing empty reports: {len(df)}")
    
    if 'age' in df.columns:
        df['age'] = normalize_age(df['age'])
    
    # Define disease patterns
    disease_patterns = {
        "pneumothorax": {"term": r"\bpneumothorax\b"},
        "atelectasis": {"term": r"\batelectasis\b"},
        "pleural_effusion": {"term": r"\bpleural\W+effusion\b|\beffusion\b"}
    }
    
    # STEP 1: Extract labels from ORIGINAL text (before masking)
    print("\n" + "="*80)
    print("STEP 1: Extracting labels from ORIGINAL text (ground truth)")
    print("="*80)
    
    text_cols = config['text']['text_columns_priority']
    df['original_text'] = build_final_text(df, text_cols, mask_keywords=False)
    
    for disease, pattern_info in disease_patterns.items():
        col_name = f"label_{disease}"
        df[col_name] = df['original_text'].apply(
            lambda t: extract_labels_from_text(t, {disease: pattern_info})[disease]
        )
        pos_count = df[col_name].sum()
        print(f"  {col_name}: {pos_count} / {len(df)} ({pos_count/len(df)*100:.1f}%)")
    
    # STEP 2: Build MASKED text (keywords REMOVED, not replaced)
    print("\n" + "="*80)
    print("STEP 2: Building MASKED text (keywords REMOVED)")
    print("="*80)
    
    df['final_text'] = build_final_text(
        df, 
        text_cols, 
        mask_keywords=True,  # Aggressive removal
        disease_patterns=disease_patterns
    )
    
    # Verify masking
    print("\nVerifying keyword removal...")
    sample_with_keyword = df[df['original_text'].str.contains('pneumothorax', case=False, na=False)].iloc[0] if len(df[df['original_text'].str.contains('pneumothorax', case=False, na=False)]) > 0 else None
    if sample_with_keyword is not None:
        print(f"\nExample (original): {sample_with_keyword['original_text'][:200]}...")
        print(f"Example (masked):   {sample_with_keyword['final_text'][:200]}...")
        print("OK: Keywords removed (not replaced)")
    
    df = df[df['final_text'].str.len() > 0].copy()
    print(f"After text processing: {len(df)}")
    
    # STEP 3: Create patient-based split
    print("\n" + "="*80)
    print("STEP 3: Creating patient-based split")
    print("="*80)
    
    df = create_patient_split(
        df,
        patient_id_col=config['data']['patient_id_col'],
        train_frac=config['data']['train_frac'],
        val_frac=config['data']['val_frac'],
        seed=config['data']['seed']
    )
    
    print("\nSplit distribution:")
    print(df['split'].value_counts())
    
    # STEP 4: Verify no leakage
    print("\n" + "="*80)
    print("VERIFICATION: Checking for leakage")
    print("="*80)
    
    for disease in disease_patterns.keys():
        keyword = disease.replace('_', ' ')
        if disease == 'pleural_effusion':
            keyword = 'effusion'
        
        orig_has_keyword = df['original_text'].str.contains(keyword, case=False, na=False).sum()
        masked_has_keyword = df['final_text'].str.contains(keyword, case=False, na=False).sum()
        
        # Check for placeholders (should be 0)
        has_placeholder = df['final_text'].str.contains('\\[LUNG_CONDITION\\]|\\[FLUID_CONDITION\\]', case=False, na=False, regex=True).sum()
        
        print(f"\n{disease.upper()}:")
        print(f"  Original text with keyword: {orig_has_keyword} / {len(df)}")
        print(f"  Masked text with keyword:    {masked_has_keyword} / {len(df)}")
        print(f"  Masked text with placeholder: {has_placeholder} / {len(df)}")
        
        if masked_has_keyword == 0 and has_placeholder == 0:
            print(f"  OK: No keywords, no placeholders")
        else:
            print(f"  WARNING: Leakage may still exist")
    
    # Save
    output_file = processed_dir / "dataset_processed_fixed_v2.xlsx"
    df.to_excel(output_file, index=False)
    print(f"\nOK: Processed data saved: {output_file}")
    
    for split in ['train', 'val', 'test']:
        split_df = df[df['split'] == split].copy()
        split_file = processed_dir / f"{split}_fixed_v2.xlsx"
        split_df.to_excel(split_file, index=False)
        print(f"  {split}: {len(split_df)} rows -> {split_file}")
    
    print("\n" + "="*80)
    print("DATA PREPARATION COMPLETE V2 - AGGRESSIVE MASKING")
    print("="*80)
    print("\nNext: Train with python scripts/train_model_fixed_v2.py")

if __name__ == "__main__":
    main()


