import streamlit as st
import pandas as pd
from pathlib import Path
import sys
import yaml
import re

sys.path.append(str(Path(__file__).parent))

from src.models.inference import ChestXRayInference, ClinicalDecisionSupport
st.set_page_config(
    page_title="CheXpert Report Decision Support",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_resource
def load_model():
    config_path = Path("configs/config.yaml")
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    def get_checkpoint_num(path):
        match = re.search(r'checkpoint-(\d+)', path.name)
        return int(match.group(1)) if match else 0
    
    model_path = Path(config['inference']['model_path'])
    if model_path.is_dir():
        checkpoint_dirs = [d for d in model_path.iterdir() 
                         if d.is_dir() and d.name.startswith('checkpoint-')]
        if checkpoint_dirs:
            latest_checkpoint = max(checkpoint_dirs, key=get_checkpoint_num)
            model_path = str(latest_checkpoint)
        else:
            for subdir in model_path.iterdir():
                if subdir.is_dir():
                    sub_checkpoints = [d for d in subdir.iterdir() 
                                      if d.is_dir() and d.name.startswith('checkpoint-')]
                    if sub_checkpoints:
                        latest_checkpoint = max(sub_checkpoints, key=get_checkpoint_num)
                        model_path = str(latest_checkpoint)
                        break
    inference = ChestXRayInference(
        model_path=model_path,
        diseases=config['labels']['diseases'],
        device=config['inference']['device'],
        max_length=config['text']['max_length']
    )
    
    cds = ClinicalDecisionSupport(
        inference_engine=inference,
        critical_diseases=config['labels']['critical_diseases'],
        urgency_weights=config['cds']['urgency_weights'],
        risk_weights=config['cds']['risk_weights']
    )
    
    return cds, config

def main():
    st.title("🏥 Chest X-ray Report Analysis System")
    st.markdown("**AI-Powered Clinical Decision Support for Radiology Reports**")
    
    with st.spinner("Loading AI model..."):
        cds, config = load_model()
    st.success("✅ Model loaded successfully!")
    
    st.sidebar.header("⚙️ Settings")
    tab1, tab2, tab3 = st.tabs(["📝 Single Report", "📊 Batch Analysis", "ℹ️ About"])
    
    with tab1:
        st.header("Single Report Analysis")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("Report Text")
            report_text = st.text_area(
                "Enter or paste radiology report:",
                height=300,
                placeholder="""IMPRESSION:
1. LARGE RIGHT-SIDED PNEUMOTHORAX WITH MEDIASTINAL SHIFT.
2. BILATERAL PLEURAL EFFUSIONS, LARGER ON THE RIGHT.
3. BILATERAL LOWER LOBE ATELECTASIS.

RECOMMENDATION: IMMEDIATE CHEST TUBE PLACEMENT RECOMMENDED."""
            )
        
        with col2:
            st.subheader("Patient Information")
            age = st.number_input("Age", min_value=0, max_value=120, value=65, step=1)
            sex = st.selectbox("Sex", ["Male", "Female", "Other"])
            bmi = st.number_input("BMI", min_value=10.0, max_value=50.0, value=28.5, step=0.1)
            patient_id = st.text_input("Patient ID (optional)", value="")
        
        if st.button("🔍 Analyze Report", type="primary", use_container_width=True):
            if not report_text.strip():
                st.error("⚠️ Please enter a report text!")
            else:
                with st.spinner("Analyzing report..."):
                    analysis = cds.analyze_report(
                        text=report_text,
                        age=float(age),
                        bmi=float(bmi),
                        patient_id=patient_id if patient_id else None
                    )
                
                st.success("✅ Analysis Complete!")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    urgency_level = analysis['urgency_level'].upper()
                    urgency_color = {
                        'CRITICAL': '🔴',
                        'HIGH': '🟠',
                        'MEDIUM': '🟡',
                        'LOW': '🟢'
                    }
                    st.metric(
                        "Urgency Level",
                        f"{urgency_color.get(urgency_level, '⚪')} {urgency_level}",
                        f"Score: {analysis['urgency_score']}/100"
                    )
                
                with col2:
                    st.metric(
                        "Risk Score",
                        f"{analysis['risk_factors']['total_risk_score']:.3f}",
                        "0.0 - 1.0"
                    )
                
                with col3:
                    st.metric(
                        "Positive Findings",
                        len(analysis['positive_findings']),
                        "Diseases detected"
                    )
                
                st.subheader("📊 Disease Predictions")
                disease_data = []
                for disease, prob in analysis['disease_predictions'].items():
                    disease_data.append({
                        'Disease': disease.replace('_', ' ').title(),
                        'Probability': f"{prob:.1%}",
                        'Status': '✅ Positive' if prob > 0.5 else '❌ Negative'
                    })
                
                df_diseases = pd.DataFrame(disease_data)
                st.dataframe(df_diseases, use_container_width=True, hide_index=True)
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("Disease Probabilities")
                    chart_data = pd.DataFrame({
                        'Disease': [d.replace('_', ' ').title() for d in analysis['disease_predictions'].keys()],
                        'Probability': list(analysis['disease_predictions'].values())
                    })
                    st.bar_chart(chart_data.set_index('Disease'))
                
                with col2:
                    st.subheader("Risk Factors")
                    risk_data = {
                        'Disease Burden': analysis['risk_factors']['disease_burden'],
                        'Age Risk': analysis['risk_factors']['age_risk'],
                        'BMI Risk': analysis['risk_factors']['bmi_risk']
                    }
                    risk_df = pd.DataFrame({
                        'Factor': list(risk_data.keys()),
                        'Value': list(risk_data.values())
                    })
                    st.bar_chart(risk_df.set_index('Factor'))
                
                st.subheader("💡 Clinical Recommendation")
                urgency_colors = {
                    'critical': '🔴',
                    'high': '🟠',
                    'medium': '🟡',
                    'low': '🟢'
                }
                urgency_icon = urgency_colors.get(analysis['urgency_level'], '⚪')
                st.info(f"{urgency_icon} **{analysis['recommendation']}**")
                
                if analysis['positive_findings']:
                    st.subheader("🔍 Positive Findings")
                    findings_text = ", ".join([f.replace('_', ' ').title() for f in analysis['positive_findings']])
                    st.write(f"**Detected:** {findings_text}")
    
    with tab2:
        st.header("Batch Report Analysis")
        
        st.info("📤 Upload an Excel file with reports or analyze from processed dataset")
        
        option = st.radio(
            "Choose input method:",
            ["Upload Excel File", "Use Processed Dataset"],
            horizontal=True
        )
        
        if option == "Upload Excel File":
            uploaded_file = st.file_uploader(
                "Upload Excel file",
                type=['xlsx', 'xls'],
                help="File should contain 'report' or 'final_text' column"
            )
            
            if uploaded_file:
                df = pd.read_excel(uploaded_file)
                st.success(f"✅ Loaded {len(df)} reports")
                
                with st.expander("📋 Preview Data"):
                    st.dataframe(df.head(), use_container_width=True)
                
                if st.button("🔍 Analyze All Reports", type="primary"):
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    results = []
                    total = len(df)
                    
                    for idx, row in df.iterrows():
                        status_text.text(f"Processing {idx+1}/{total}...")
                        progress_bar.progress((idx + 1) / total)
                        
                        text_col = 'final_text' if 'final_text' in df.columns else 'report'
                        analysis = cds.analyze_report(
                            text=str(row.get(text_col, '')),
                            age=row.get('age'),
                            bmi=row.get('recent_bmi'),
                            patient_id=str(row.get('deid_patient_id', f'report_{idx}'))
                        )
                        
                        results.append({
                            'Patient ID': analysis['patient_id'],
                            'Urgency Score': analysis['urgency_score'],
                            'Urgency Level': analysis['urgency_level'].upper(),
                            'Risk Score': round(analysis['risk_factors']['total_risk_score'], 3),
                            'Pneumothorax': f"{analysis['disease_predictions']['pneumothorax']:.1%}",
                            'Atelectasis': f"{analysis['disease_predictions']['atelectasis']:.1%}",
                            'Pleural Effusion': f"{analysis['disease_predictions']['pleural_effusion']:.1%}",
                            'Positive Findings': ', '.join(analysis['positive_findings']) if analysis['positive_findings'] else 'None'
                        })
                    
                    results_df = pd.DataFrame(results)
                    
                    st.success(f"✅ Analyzed {len(results)} reports!")
                    st.subheader("📊 Analysis Results")
                    st.dataframe(results_df, use_container_width=True, hide_index=True)
                    
                    st.subheader("🚨 High Priority Reports (Urgency > 50)")
                    high_priority = results_df[results_df['Urgency Score'] > 50].sort_values('Urgency Score', ascending=False)
                    if len(high_priority) > 0:
                        st.dataframe(high_priority, use_container_width=True, hide_index=True)
                    else:
                        st.info("No high priority reports found.")
                    
                    csv = results_df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Results (CSV)",
                        data=csv,
                        file_name="analysis_results.csv",
                        mime="text/csv"
                    )
        
        else:
            processed_file = Path(config['data']['processed_dir']) / "dataset_processed.xlsx"
            
            if processed_file.exists():
                st.info(f"📁 Using dataset: {processed_file}")
                
                num_reports = st.slider("Number of reports to analyze", 1, 100, 10)
                split_filter = st.selectbox("Filter by split", ["All", "train", "val", "test"])
                
                if st.button("🔍 Analyze from Dataset", type="primary"):
                    df = pd.read_excel(processed_file)
                    
                    if split_filter != "All":
                        df = df[df['split'] == split_filter]
                    
                    df_sample = df.head(num_reports)
                    
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    results = []
                    total = len(df_sample)
                    
                    for idx, row in df_sample.iterrows():
                        status_text.text(f"Processing {idx+1}/{total}...")
                        progress_bar.progress((idx + 1) / total)
                        
                        analysis = cds.analyze_report(
                            text=row.get('final_text', row.get('report', '')),
                            age=row.get('age'),
                            bmi=row.get('recent_bmi'),
                            patient_id=str(row.get('deid_patient_id', f'report_{idx}'))
                        )
                        
                        results.append({
                            'Patient ID': analysis['patient_id'],
                            'Urgency Score': analysis['urgency_score'],
                            'Urgency Level': analysis['urgency_level'].upper(),
                            'Risk Score': round(analysis['risk_factors']['total_risk_score'], 3),
                            'Pneumothorax': f"{analysis['disease_predictions']['pneumothorax']:.1%}",
                            'Atelectasis': f"{analysis['disease_predictions']['atelectasis']:.1%}",
                            'Pleural Effusion': f"{analysis['disease_predictions']['pleural_effusion']:.1%}",
                            'Positive Findings': ', '.join(analysis['positive_findings']) if analysis['positive_findings'] else 'None'
                        })
                    
                    results_df = pd.DataFrame(results)
                    
                    st.success(f"✅ Analyzed {len(results)} reports!")
                    st.dataframe(results_df, use_container_width=True, hide_index=True)
                    
                    # Download
                    csv = results_df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Results (CSV)",
                        data=csv,
                        file_name="analysis_results.csv",
                        mime="text/csv"
                    )
            else:
                st.warning(f"⚠️ Processed dataset not found at {processed_file}")
    
    with tab3:
        st.header("ℹ️ About This System")
        
        st.markdown("""
        ### 🏥 Chest X-ray Report Analysis System
        
        This AI-powered system analyzes chest X-ray radiology reports to:
        
        - **Detect Diseases**: Pneumothorax, Atelectasis, Pleural Effusion
        - **Assess Urgency**: Priority scoring for clinical workflow
        - **Calculate Risk**: Patient risk assessment based on findings and demographics
        - **Provide Recommendations**: Clinical decision support
        
        ### 🧠 Model Information
        
        - **Base Model**: ClinicalBERT (Bio_ClinicalBERT)
        - **Task**: Multi-label Classification
        - **Performance**: AUC > 0.99, F1 > 0.99
        
        ### 📊 Features
        
        - Single report analysis
        - Batch processing
        - Clinical decision support
        - Risk scoring
        - Urgency prioritization
        
        ### 🔧 Technical Details
        
        - **Framework**: PyTorch, Transformers
        - **UI**: Streamlit
        - **GPU Support**: CUDA-enabled
        - **Mixed Precision**: FP16 training
        
        ### 📝 Usage
        
        1. **Single Report**: Paste a report and get instant analysis
        2. **Batch Analysis**: Upload Excel file or use processed dataset
        3. **Results**: View predictions, urgency scores, and recommendations
        
        ### ⚠️ Disclaimer
        
        This system is for research and educational purposes. 
        Always consult with qualified medical professionals for clinical decisions.
        """)

if __name__ == "__main__":
    main()

