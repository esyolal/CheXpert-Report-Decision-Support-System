import torch
import numpy as np
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from typing import Dict, List, Optional, Tuple
import pandas as pd
from pathlib import Path
import re


def get_checkpoint_num(path: Path) -> int:
    """Extract checkpoint number from path name."""
    match = re.search(r'checkpoint-(\d+)', path.name)
    return int(match.group(1)) if match else 0


class ChestXRayInference:
    def __init__(
        self,
        model_path: str,
        diseases: List[str],
        device: Optional[str] = None,
        max_length: int = 256
    ):
        self.diseases = diseases
        self.max_length = max_length
        
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)
        
        model_path = Path(model_path)
        
        if (model_path.is_dir() and (model_path / "config.json").exists()) or \
           (model_path.is_dir() and model_path.name.startswith('checkpoint-')):
            self.model_path = str(model_path)
            print(f"Using checkpoint: {model_path.name}")
        elif model_path.is_dir():
            checkpoint_dirs = [d for d in model_path.iterdir() 
                              if d.is_dir() and d.name.startswith('checkpoint-')]
            if checkpoint_dirs:
                latest_checkpoint = max(checkpoint_dirs, key=get_checkpoint_num)
                self.model_path = str(latest_checkpoint)
                print(f"Found latest checkpoint: {latest_checkpoint.name}")
            else:
                for subdir in model_path.iterdir():
                    if subdir.is_dir():
                        sub_checkpoints = [d for d in subdir.iterdir() 
                                          if d.is_dir() and d.name.startswith('checkpoint-')]
                        if sub_checkpoints:
                            latest_checkpoint = max(sub_checkpoints, key=get_checkpoint_num)
                            self.model_path = str(latest_checkpoint)
                            print(f"Found latest checkpoint: {latest_checkpoint.name}")
                            break
                else:
                    raise ValueError(f"No checkpoint found in {model_path}")
        else:
            self.model_path = str(model_path)
        
        print(f"Loading model from: {self.model_path}")
        
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_path)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            self.model_path,
            use_safetensors=True
        )
        self.model.to(self.device)
        self.model.eval()
    
    def predict(self, text: str) -> Dict[str, float]:
        inputs = self.tokenizer(
            text,
            truncation=True,
            max_length=self.max_length,
            padding=True,
            return_tensors="pt"
        ).to(self.device)
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits
            probs = torch.sigmoid(logits).cpu().numpy()[0]
        
        return {disease: float(prob) for disease, prob in zip(self.diseases, probs)}
    
    def predict_batch(self, texts: List[str], batch_size: int = 16) -> List[Dict[str, float]]:
        results = []
        
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            inputs = self.tokenizer(
                batch_texts,
                truncation=True,
                max_length=self.max_length,
                padding=True,
                return_tensors="pt"
            ).to(self.device)
            
            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits
                probs = torch.sigmoid(logits).cpu().numpy()
            
            for prob_row in probs:
                result = {disease: float(prob) for disease, prob in zip(self.diseases, prob_row)}
                results.append(result)
        
        return results


class ClinicalDecisionSupport:
    def __init__(
        self,
        inference_engine: ChestXRayInference,
        critical_diseases: List[str] = None,
        urgency_weights: Dict[str, float] = None,
        risk_weights: Dict[str, float] = None
    ):
        self.inference = inference_engine
        self.critical_diseases = critical_diseases or []
        
        default_urgency_weights = {
            "critical_disease": 50.0,
            "normal_disease": 25.0,
            "multi_disease_bonus": 10.0
        }
        self.urgency_weights = urgency_weights or default_urgency_weights
        
        default_risk_weights = {
            "disease_burden": 0.5,
            "age_risk": 0.2,
            "bmi_risk": 0.2,
            "mortality_risk": 0.1
        }
        self.risk_weights = risk_weights or default_risk_weights
    
    def calculate_urgency_score(self, predictions: Dict[str, float]) -> Tuple[float, str]:
        score = 0.0
        
        for disease in self.critical_diseases:
            if disease in predictions:
                prob = predictions[disease]
                score += prob * self.urgency_weights["critical_disease"]
        
        for disease in self.inference.diseases:
            if disease not in self.critical_diseases and disease in predictions:
                prob = predictions[disease]
                score += prob * self.urgency_weights["normal_disease"]
        
        active_diseases = sum(1 for p in predictions.values() if p > 0.5)
        if active_diseases > 1:
            score += self.urgency_weights["multi_disease_bonus"]
        
        score = min(100, score)
        
        if score >= 70:
            level = "critical"
        elif score >= 50:
            level = "high"
        elif score >= 25:
            level = "medium"
        else:
            level = "low"
        
        return score, level
    
    def calculate_risk_score(
        self,
        predictions: Dict[str, float],
        age: Optional[float] = None,
        bmi: Optional[float] = None
    ) -> Dict[str, float]:
        risk_factors = {}
        
        disease_risk = sum(predictions.values()) / len(predictions)
        risk_factors["disease_burden"] = disease_risk
        
        if age is not None and not pd.isna(age):
            age_risk = max(0, (age - 65) / 35) if age > 65 else 0
            risk_factors["age_risk"] = max(0, age_risk)
        else:
            risk_factors["age_risk"] = 0.0
        
        if bmi is not None and not pd.isna(bmi):
            if bmi < 18.5 or bmi > 30:
                bmi_risk = abs(bmi - 24.5) / 20
            else:
                bmi_risk = 0
            risk_factors["bmi_risk"] = bmi_risk
        else:
            risk_factors["bmi_risk"] = 0.0
        
        total_risk = (
            disease_risk * self.risk_weights["disease_burden"] +
            risk_factors["age_risk"] * self.risk_weights["age_risk"] +
            risk_factors["bmi_risk"] * self.risk_weights["bmi_risk"]
        )
        risk_factors["total_risk_score"] = min(1.0, total_risk)
        
        return risk_factors
    
    def analyze_report(
        self,
        text: str,
        age: Optional[float] = None,
        bmi: Optional[float] = None,
        patient_id: Optional[str] = None
    ) -> Dict:
        predictions = self.inference.predict(text)
        urgency_score, urgency_level = self.calculate_urgency_score(predictions)
        risk_factors = self.calculate_risk_score(predictions, age, bmi)
        positive_findings = [disease for disease, prob in predictions.items() if prob > 0.5]
        recommendation = self._get_recommendation(urgency_level, positive_findings)
        
        return {
            "patient_id": patient_id or "unknown",
            "disease_predictions": predictions,
            "positive_findings": positive_findings,
            "urgency_score": urgency_score,
            "urgency_level": urgency_level,
            "risk_factors": risk_factors,
            "recommendation": recommendation
        }
    
    def _get_recommendation(self, urgency_level: str, positive_findings: List[str]) -> str:
        recommendations = {
            "critical": "ACİL İNCELEME GEREKLİ - Kritik bulgular tespit edildi",
            "high": "Öncelikli inceleme önerilir - Yüksek risk faktörleri mevcut",
            "medium": "Rutin takip önerilir - Orta düzey bulgular",
            "low": "Normal takip - Düşük risk"
        }
        return recommendations.get(urgency_level, "Değerlendirme gerekli")
