import os
import numpy as np
import pandas as pd
import torch
from datasets import Dataset
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    TrainingArguments,
    Trainer,
    DataCollatorWithPadding,
    set_seed
)
from sklearn.metrics import roc_auc_score, f1_score
from typing import List, Dict


class ChestXRayTrainer:
    def __init__(
        self,
        model_name: str,
        label_cols: List[str],
        text_max_len: int = 256,
        output_dir: str = "models/checkpoints",
        seed: int = 42
    ):
        self.model_name = model_name
        self.label_cols = label_cols
        self.text_max_len = text_max_len
        self.output_dir = output_dir
        self.seed = seed
        
        set_seed(seed)
        os.makedirs(output_dir, exist_ok=True)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        if torch.cuda.is_available():
            print(f"✓ Using GPU: {torch.cuda.get_device_name(0)}")
            print(f"  CUDA Version: {torch.version.cuda}")
            print(f"  GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB")
        else:
            print("⚠ WARNING: CUDA not available. Training will use CPU (very slow).")
        
    def make_dataset(self, df: pd.DataFrame) -> Dataset:
        labels = df[self.label_cols].astype(np.float32).values
        ds = Dataset.from_dict({
            "text": df["final_text"].tolist(),
            "labels": labels.tolist()
        })
        return ds
    
    def compute_metrics(self, eval_pred):
        """
        Compute evaluation metrics.
        
        NOTE: ROC-AUC computation is correct (uses probabilities, not binary predictions).
        However, if labels were extracted from input text (label leakage), perfect AUC
        scores are expected but not meaningful. See EVALUATION_AUDIT_REPORT.md
        """
        logits, labels = eval_pred
        probs = 1 / (1 + np.exp(-logits))
        preds = (probs >= 0.5).astype(int)
        
        aucs = {}
        for i, name in enumerate(self.label_cols):
            y_true = labels[:, i]
            y_score = probs[:, i]  # Using probabilities (correct for ROC-AUC)
            try:
                auc = roc_auc_score(y_true, y_score)
            except ValueError:
                auc = np.nan
            aucs[f"auc_{name.replace('label_', '')}"] = auc
        
        auc_vals = [v for v in aucs.values() if not np.isnan(v)]
        aucs["auc_macro"] = float(np.mean(auc_vals)) if len(auc_vals) else np.nan
        
        f1_macro = f1_score(labels, preds, average="macro", zero_division=0)
        f1_micro = f1_score(labels, preds, average="micro", zero_division=0)
        
        return {**aucs, "f1_macro": float(f1_macro), "f1_micro": float(f1_micro)}
    
    def train(
        self,
        train_df: pd.DataFrame,
        val_df: pd.DataFrame,
        test_df: pd.DataFrame,
        batch_size: int = 8,
        gradient_accumulation_steps: int = 2,
        learning_rate: float = 2e-5,
        num_epochs: int = 2,
        warmup_ratio: float = 0.06,
        **kwargs
    ) -> Dict:
        learning_rate = float(learning_rate) if isinstance(learning_rate, str) else learning_rate
        warmup_ratio = float(warmup_ratio) if isinstance(warmup_ratio, str) else warmup_ratio
        train_ds = self.make_dataset(train_df)
        val_ds = self.make_dataset(val_df)
        test_ds = self.make_dataset(test_df)
        
        tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        
        def tokenize(batch):
            return tokenizer(
                batch["text"],
                truncation=True,
                max_length=self.text_max_len
            )
        
        train_ds = train_ds.map(tokenize, batched=True, remove_columns=["text"])
        val_ds = val_ds.map(tokenize, batched=True, remove_columns=["text"])
        test_ds = test_ds.map(tokenize, batched=True, remove_columns=["text"])
        
        data_collator = DataCollatorWithPadding(tokenizer=tokenizer)
        
        model = AutoModelForSequenceClassification.from_pretrained(
            self.model_name,
            num_labels=len(self.label_cols),
            problem_type="multi_label_classification",
            use_safetensors=True
        )
        
        use_fp16 = torch.cuda.is_available()
        dataloader_num_workers = 4 if torch.cuda.is_available() else 0
        dataloader_pin_memory = torch.cuda.is_available()
        
        if torch.cuda.is_available():
            print(f"\nGPU Optimizations:")
            print(f"  Mixed Precision (FP16): {use_fp16}")
            print(f"  DataLoader Workers: {dataloader_num_workers}")
            print(f"  Pin Memory: {dataloader_pin_memory}")
        
        args = TrainingArguments(
            output_dir=self.output_dir,
            eval_strategy="epoch",
            save_strategy="epoch",
            logging_strategy="steps",
            logging_steps=200,
            learning_rate=learning_rate,
            per_device_train_batch_size=batch_size,
            per_device_eval_batch_size=batch_size,
            gradient_accumulation_steps=gradient_accumulation_steps,
            num_train_epochs=num_epochs,
            warmup_ratio=warmup_ratio,
            weight_decay=0.01,
            fp16=use_fp16,
            dataloader_num_workers=dataloader_num_workers,
            dataloader_pin_memory=dataloader_pin_memory,
            load_best_model_at_end=True,
            metric_for_best_model="auc_macro",
            greater_is_better=True,
            report_to="none",
            save_total_limit=2,
            seed=self.seed,
            **kwargs
        )
        
        trainer = Trainer(
            model=model,
            args=args,
            train_dataset=train_ds,
            eval_dataset=val_ds,
            processing_class=tokenizer,  # Updated from tokenizer to processing_class
            data_collator=data_collator,
            compute_metrics=self.compute_metrics
        )
        
        trainer.train()
        
        print("\n=== VALIDATION EVALUATION ===")
        val_metrics = trainer.evaluate()
        for k, v in val_metrics.items():
            print(f"{k}: {v:.4f}")
        
        print("\n=== TEST EVALUATION ===")
        test_out = trainer.predict(test_ds)
        test_metrics = test_out.metrics
        for k, v in test_metrics.items():
            print(f"{k}: {v:.4f}")
        
        logits = test_out.predictions
        probs = 1 / (1 + np.exp(-logits))
        preds = (probs >= 0.5).astype(int)
        
        out_df = test_df.reset_index(drop=True).copy()
        for i, name in enumerate(self.label_cols):
            short = name.replace("label_", "")
            out_df[f"prob_{short}"] = probs[:, i]
            out_df[f"pred_{short}"] = preds[:, i]
        
        pred_path = os.path.join(self.output_dir, "test_predictions.csv")
        out_df.to_csv(pred_path, index=False, encoding="utf-8")
        print(f"\nPredictions saved: {pred_path}")
        
        return {
            "trainer": trainer,
            "tokenizer": tokenizer,
            "val_metrics": val_metrics,
            "test_metrics": test_metrics
        }

