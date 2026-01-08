import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import yaml
import re
from pathlib import Path

from src.models.inference import ChestXRayInference, ClinicalDecisionSupport

# Load config
config_path = Path(__file__).parent.parent / "configs" / "config.yaml"
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

def get_checkpoint_num(path):
    match = re.search(r'checkpoint-(\d+)', path.name)
    return int(match.group(1)) if match else 0

def main():
    print("Loading model...")
    model_path = config['inference']['model_path']
    model_path_obj = Path(model_path)
    
    if model_path_obj.is_dir():
        checkpoint_dirs = [d for d in model_path_obj.iterdir() 
                          if d.is_dir() and d.name.startswith('checkpoint-')]
        if checkpoint_dirs:
            latest_checkpoint = max(checkpoint_dirs, key=get_checkpoint_num)
            model_path = str(latest_checkpoint)
            print(f"Using latest checkpoint: {latest_checkpoint.name}")
        else:
            for subdir in model_path_obj.iterdir():
                if subdir.is_dir():
                    sub_checkpoints = [d for d in subdir.iterdir() 
                                      if d.is_dir() and d.name.startswith('checkpoint-')]
                    if sub_checkpoints:
                        latest_checkpoint = max(sub_checkpoints, key=get_checkpoint_num)
                        model_path = str(latest_checkpoint)
                        print(f"Using latest checkpoint: {latest_checkpoint.name}")
                        break
    
    inference_engine = ChestXRayInference(
        model_path=model_path,
        diseases=config['labels']['diseases'],
        device=config['inference']['device'],
        max_length=config['text']['max_length']
    )
    
    cds = ClinicalDecisionSupport(
        inference_engine=inference_engine,
        critical_diseases=config['labels']['critical_diseases'],
        urgency_weights=config['cds']['urgency_weights'],
        risk_weights=config['cds']['risk_weights']
    )
    
    sample_report = """
    IMPRESSION:
    1. LARGE RIGHT-SIDED PNEUMOTHORAX WITH MEDIASTINAL SHIFT.
    2. BILATERAL PLEURAL EFFUSIONS, LARGER ON THE RIGHT.
    3. BILATERAL LOWER LOBE ATELECTASIS.
    
    RECOMMENDATION: IMMEDIATE CHEST TUBE PLACEMENT RECOMMENDED.
    """
    
    print("\n" + "="*60)
    print("EXAMPLE REPORT ANALYSIS")
    print("="*60)
    
    analysis = cds.analyze_report(
        text=sample_report,
        age=65,
        bmi=28.5
    )
    
    print(f"\nDisease Predictions:")
    for disease, prob in analysis['disease_predictions'].items():
        print(f"  {disease}: {prob:.1%}")
    
    print(f"\nUrgency Score: {analysis['urgency_score']}/100")
    print(f"Urgency Level: {analysis['urgency_level'].upper()}")
    print(f"Risk Score: {analysis['risk_factors']['total_risk_score']:.3f}")
    print(f"\nRecommendation: {analysis['recommendation']}")
    
    print("\n" + "="*60)
    print("BATCH ANALYSIS")
    print("="*60)
    
    try:
        processed_file = Path(config['data']['processed_dir']) / "dataset_processed.xlsx"
        df = pd.read_excel(processed_file)
        test_df = df[df['split'] == 'test'].head(10).copy()
        
        print(f"\nAnalyzing {len(test_df)} test reports...")
        
        results = []
        for idx, row in test_df.iterrows():
            analysis = cds.analyze_report(
                text=row.get('final_text', row.get('report', '')),
                age=row.get('age'),
                bmi=row.get('recent_bmi'),
                patient_id=row.get('deid_patient_id')
            )
            
            result_row = {
                'patient_id': analysis['patient_id'],
                'urgency_score': analysis['urgency_score'],
                'urgency_level': analysis['urgency_level'],
                'risk_score': analysis['risk_factors']['total_risk_score'],
                'positive_findings': ', '.join(analysis['positive_findings']) if analysis['positive_findings'] else 'None'
            }
            results.append(result_row)
        
        results_df = pd.DataFrame(results)
        
        print("\nHigh Priority Reports (urgency_score > 50):")
        high_priority = results_df[results_df['urgency_score'] > 50].sort_values('urgency_score', ascending=False)
        print(high_priority.to_string(index=False))
        
        output_file = Path("data") / "inference_results.xlsx"
        results_df.to_excel(output_file, index=False)
        print(f"\nResults saved: {output_file}")
        
    except Exception as e:
        print(f"Batch analysis error: {e}")

if __name__ == "__main__":
    main()

