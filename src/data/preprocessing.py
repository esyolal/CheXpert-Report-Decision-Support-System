"""
Fixed Preprocessing Functions - No Label Leakage
=================================================
This module provides preprocessing functions that prevent label leakage
by masking disease keywords in the input text.

SOLUTION: Remove/mask disease keywords from text before training,
while keeping labels extracted from original text (for ground truth).
"""

import pandas as pd
import numpy as np
from typing import List, Optional
import re


def clean_text(x) -> str:
    """Clean text field"""
    if pd.isna(x):
        return ""
    return str(x).strip()


def mask_disease_keywords(text: str, disease_patterns: dict) -> str:
    """
    Remove disease keywords from text to prevent label leakage.
    
    CRITICAL: This function REMOVES keywords entirely (not replaces with placeholders).
    Placeholders create new leakage: model learns "[LUNG_CONDITION]" → pneumothorax.
    
    Strategy: Remove keywords and surrounding context phrases entirely.
    
    Args:
        text: Input text containing disease mentions
        disease_patterns: Dictionary of disease names and their regex patterns
        
    Returns:
        Text with disease keywords and diagnostic phrases removed
    """
    if not text:
        return ""
    
    masked_text = text
    
    # List of patterns to remove (not replace!)
    # Remove entire phrases that contain disease mentions
    removal_patterns = [
        # Pneumothorax patterns
        r'\bno\s+evidence\s+of\s+pneumothorax\b',
        r'\bwithout\s+pneumothorax\b',
        r'\bnegative\s+for\s+pneumothorax\b',
        r'\babsent\s+pneumothorax\b',
        r'\bfree\s+of\s+pneumothorax\b',
        r'\bpneumothorax\b',
        r'\bpneumothoraces\b',
        
        # Atelectasis patterns
        r'\bno\s+evidence\s+of\s+atelectasis\b',
        r'\bwithout\s+atelectasis\b',
        r'\bnegative\s+for\s+atelectasis\b',
        r'\babsent\s+atelectasis\b',
        r'\batelectasis\b',
        r'\batelectases\b',
        
        # Pleural effusion patterns
        r'\bno\s+evidence\s+of\s+pleural\s+effusion\b',
        r'\bwithout\s+pleural\s+effusion\b',
        r'\bnegative\s+for\s+pleural\s+effusion\b',
        r'\babsent\s+pleural\s+effusion\b',
        r'\bfree\s+of\s+pleural\s+effusion\b',
        r'\bpleural\s+effusion\b',
        r'\bpleural\s+effusions\b',
        r'\beffusion\b',
        r'\beffusions\b',
        
        # Also remove "pleural" standalone if it appears in diagnostic context
        # But be careful - only remove if it's clearly diagnostic
    ]
    
    # Remove patterns (case-insensitive)
    for pattern in removal_patterns:
        masked_text = re.sub(pattern, '', masked_text, flags=re.IGNORECASE)
    
    # Clean up extra whitespace
    masked_text = re.sub(r'\s+', ' ', masked_text)
    masked_text = masked_text.strip()
    
    return masked_text


def build_final_text(df: pd.DataFrame, text_columns: List[str] = None, mask_keywords: bool = False, disease_patterns: dict = None) -> pd.Series:
    """
    Build final text from multiple columns.
    
    Args:
        df: DataFrame with text columns
        text_columns: Priority order of text columns to use
        mask_keywords: If True, mask disease keywords to prevent leakage
        disease_patterns: Dictionary of disease patterns for masking
        
    Returns:
        Series of final text (with optional keyword masking)
    """
    if text_columns is None:
        text_columns = ["section_impression", "section_findings", "report"]
    
    if "final_text" in df.columns and not mask_keywords:
        return df["final_text"].apply(clean_text)
    
    imp = df.get("section_impression", pd.Series([""] * len(df))).apply(clean_text)
    fin = df.get("section_findings", pd.Series([""] * len(df))).apply(clean_text)
    rep = df.get("report", pd.Series([""] * len(df))).apply(clean_text)
    
    # Use findings first, then impression, then full report
    # Findings are less likely to contain explicit diagnoses
    combo = (fin + "\n" + imp).str.strip()
    final = combo.where(combo.str.len() > 0, rep)
    
    # Mask keywords if requested
    if mask_keywords and disease_patterns:
        final = final.apply(lambda t: mask_disease_keywords(t, disease_patterns))
    
    return final


def normalize_age(age_series: pd.Series) -> pd.Series:
    """
    Normalize age values (fix common errors like 620 -> 62)
    """
    age_series = pd.to_numeric(age_series, errors="coerce")
    mask = age_series > 150
    age_series.loc[mask] = age_series.loc[mask] / 10
    return age_series


def extract_labels_from_text(
    text: str, 
    disease_patterns: dict,
    neg_window: str = r"(?:\bno\b|\bno evidence of\b|\bwithout\b|\bnegative for\b|\babsent\b|\bfree of\b)",
    gap: str = r"(?:\W+\w+){0,4}?"
) -> dict:
    """
    Extract disease labels from text using regex patterns.
    
    NOTE: This function extracts labels from ORIGINAL text (before masking).
    Labels are used as ground truth, but the model trains on MASKED text.
    This prevents label leakage while maintaining valid ground truth labels.
    """
    if not text:
        return {disease: 0 for disease in disease_patterns.keys()}
    
    labels = {}
    text_lower = text.lower()
    
    for disease, pattern_info in disease_patterns.items():
        term_pattern = pattern_info.get("term", pattern_info)
        
        if not re.search(term_pattern, text_lower, flags=re.IGNORECASE):
            labels[disease] = 0
            continue
        
        neg_pattern = re.compile(
            rf"{neg_window}{gap}(?:{term_pattern})", 
            flags=re.IGNORECASE
        )
        
        if neg_pattern.search(text):
            labels[disease] = 0
        else:
            labels[disease] = 1
    
    return labels


def create_patient_split(
    df: pd.DataFrame,
    patient_id_col: str,
    train_frac: float = 0.70,
    val_frac: float = 0.15,
    seed: int = 42
) -> pd.DataFrame:
    """
    Create patient-based train/val/test split to prevent data leakage.
    """
    df = df.copy()
    df[patient_id_col] = df[patient_id_col].astype(str)
    patients = df[patient_id_col].dropna().unique()
    
    rng = np.random.default_rng(seed)
    rng.shuffle(patients)
    
    n = len(patients)
    n_train = int(n * train_frac)
    n_val = int(n * val_frac)
    
    train_patients = set(patients[:n_train])
    val_patients = set(patients[n_train:n_train + n_val])
    test_patients = set(patients[n_train + n_val:])
    
    def assign_split(pid: str) -> str:
        if pid in train_patients:
            return "train"
        if pid in val_patients:
            return "val"
        return "test"
    
    df["split"] = df[patient_id_col].apply(assign_split)
    
    train_ids = set(df.loc[df["split"] == "train", patient_id_col].unique())
    val_ids = set(df.loc[df["split"] == "val", patient_id_col].unique())
    test_ids = set(df.loc[df["split"] == "test", patient_id_col].unique())
    
    assert train_ids.isdisjoint(val_ids), "Leakage: train-val overlap!"
    assert train_ids.isdisjoint(test_ids), "Leakage: train-test overlap!"
    assert val_ids.isdisjoint(test_ids), "Leakage: val-test overlap!"
    
    return df

