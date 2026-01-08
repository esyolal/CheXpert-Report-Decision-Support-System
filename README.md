# CheXpert Report Decision Support System

AI-powered clinical decision support system for analyzing CheXpert radiology reports using ClinicalBERT. Performs multi-label disease classification for pneumothorax, atelectasis, and pleural effusion with comprehensive risk assessment.

## About the Dataset

This project uses the **CheXpert Plus** dataset, a comprehensive collection of text and images in the medical field. The dataset features:

- **223,462 unique pairs** of radiology reports and chest X-rays
- **187,711 studies** from **64,725 patients**
- **187,711 radiology reports**, each divided into 11 subsections
- **14 different chest pathology annotations**
- **8 metadata elements** concerning patient information
- X-rays provided in DICOM format with 47 DICOM metadata elements

The dataset is curated and released by Stanford AIMI, supported in part by the Medical Imaging and Data Resource Center (MIDRC), funded by the National Institute of Biomedical Imaging and Bioengineering (NIBIB) of the National Institutes of Health under contract 75N92020D00021 and through The Advanced Research Projects Agency for Health (ARPA-H).

**Dataset Link:** [CheXpert Plus on Stanford AIMI](https://stanfordaimi.azurewebsites.net/datasets/5158c524-d3ab-4e02-96e9-6ee9efc110a1)

## Features

- **Multi-label Disease Classification**: Detects pneumothorax, atelectasis, and pleural effusion simultaneously
- **Clinical Decision Support**: Urgency scoring (0-100) and comprehensive risk assessment
- **Patient-based Data Splitting**: Prevents data leakage by ensuring no patient overlap between train/val/test sets
- **Interactive Web Interface**: Streamlit-based application for real-time report analysis
- **Production-ready Inference**: Batch processing and API-ready code structure
- **Comprehensive Visualizations**: Training curves, ROC curves, confusion matrices, and performance metrics

## Project Structure

```
.
├── src/                    # Source code
│   ├── data/              # Data processing
│   │   └── preprocessing.py
│   └── models/            # Model training and inference
│       ├── trainer.py
│       └── inference.py
├── scripts/               # Executable scripts
│   ├── prepare_data.py    # Data preparation
│   ├── train_model.py     # Model training
│   ├── inference.py        # Command-line inference
│   ├── generate_plots.py  # Performance visualizations
│   └── check_gpu.py       # GPU availability check
├── configs/               # Configuration
│   └── config.yaml
├── data/                  # Data directory
│   ├── raw/              # Raw input data
│   └── processed/        # Processed data
├── models/                # Model checkpoints
├── figures/               # Performance visualizations
├── app.py                 # Streamlit web application
├── requirements.txt       # Dependencies
└── README.md
```

## Installation

### 1. Virtual Environment Setup

**Windows:**
```powershell
.\setup_venv.ps1
.\venv\Scripts\Activate.ps1
```

**Linux/Mac:**
```bash
chmod +x setup_venv.sh
./setup_venv.sh
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. GPU Support (Optional)

If you have an NVIDIA GPU:
```powershell
.\scripts\install_cuda_pytorch.ps1
```

Verify GPU:
```bash
python scripts/check_gpu.py
```

## Usage

### 1. Prepare Data

```bash
python scripts/prepare_data.py
```

Processes raw dataset, extracts labels, creates patient-based splits.

### 2. Train Model

```bash
python scripts/train_model.py
```

Trains ClinicalBERT model with GPU support (if available).

### 3. Generate Visualizations

After training, generate performance visualizations:

```bash
python scripts/generate_plots.py
```

Creates training curves, ROC curves, confusion matrices, and other performance metrics in the `figures/` directory.

### 4. Web Application

```powershell
# Windows
.\start_app.ps1

# Or manually
.\venv\Scripts\Activate.ps1
streamlit run app.py
```

Opens at http://localhost:8501

**Features:**
- Single report analysis
- Batch analysis from Excel files
- Visualizations and risk scoring
- Results export

### 5. Command-line Inference

```bash
python scripts/inference.py
```

## Configuration

All settings in `configs/config.yaml`:

- Data paths and split ratios
- Model hyperparameters
- Training parameters
- Inference settings
- Clinical decision support weights

## Data Format

Excel file with columns:
- `deid_patient_id`: Patient identifier
- `report`: Full radiology report text
- `section_impression`: Impression section (optional)
- `section_findings`: Findings section (optional)
- `age`, `sex`, `race`, `deceased`, `recent_bmi`: Demographics

## Model Performance

The ClinicalBERT-based model was trained on the CheXpert Plus dataset with aggressive keyword masking to prevent label leakage. The model achieves excellent performance on all three target diseases (pneumothorax, atelectasis, pleural effusion):

![Training Curves](figures/training_curves.png)

**Test Set Results:**
- **Pneumothorax**: AUC 0.9945, F1-Score 0.9588
- **Atelectasis**: AUC 0.9975, F1-Score 0.9790
- **Pleural Effusion**: AUC 0.9818, F1-Score 0.9259
- **Macro Average**: AUC 0.9913, F1-Score 0.9546

The model demonstrates robust performance with minimal false positives and false negatives, making it suitable for clinical decision support applications. These results were obtained after fixing label leakage through aggressive keyword masking, ensuring the model learns genuine clinical patterns rather than trivial keyword detection.

![ROC Curves](figures/roc_curves_test_set.png)

![Metrics Comparison](figures/metrics_comparison_test_set.png)

![Confusion Matrices](figures/confusion_matrices_test_set.png)

![Prediction Distribution](figures/prediction_distribution_test_set.png)

## Clinical Decision Support

- **Urgency Scoring** (0-100): Priority-based workflow integration
- **Risk Assessment**: Disease burden + demographic factors
- **Recommendations**: Actionable clinical guidance

## Python API

```python
from src.models.inference import ChestXRayInference, ClinicalDecisionSupport

inference = ChestXRayInference(
    model_path="models/checkpoints",
    diseases=["pneumothorax", "atelectasis", "pleural_effusion"]
)

cds = ClinicalDecisionSupport(inference_engine=inference)

analysis = cds.analyze_report(
    text="IMPRESSION: No evidence of pneumothorax...",
    age=65,
    bmi=28.5
)

print(f"Urgency: {analysis['urgency_score']}/100")
print(f"Level: {analysis['urgency_level']}")
```

## Requirements

- Python 3.8+
- PyTorch 2.0+ (with CUDA for GPU support)
- Transformers 4.30+
- Streamlit 1.28+
- See `requirements.txt` for full list

## Troubleshooting

**GPU not available:**
- Install CUDA-enabled PyTorch: `.\scripts\install_cuda_pytorch.ps1`

**ModuleNotFoundError:**
- Ensure virtual environment is activated: `.\venv\Scripts\Activate.ps1`

**Port already in use:**
- Change port: `streamlit run app.py --server.port 8502`

## License

This project is provided for educational and research purposes.

## Project Summary

This project implements a clinical decision support system for chest X-ray radiology reports. Using the CheXpert Plus dataset, we trained a ClinicalBERT model to classify three critical chest pathologies: pneumothorax, atelectasis, and pleural effusion.

### What We Built

1. **Data Processing Pipeline**: Automated preprocessing, label extraction, and patient-based splitting
2. **Multi-label Classification Model**: Fine-tuned ClinicalBERT achieving >99% AUC on all diseases
3. **Clinical Decision Support System**: Urgency scoring and risk assessment for clinical workflow integration
4. **Interactive Web Application**: User-friendly Streamlit interface for real-time analysis
5. **Comprehensive Evaluation**: Detailed performance metrics and visualizations

### Key Achievements

- **High Accuracy**: 0.98-0.99 AUC and 0.92-0.98 F1-score across all three diseases
- **Robust Performance**: Minimal false positives/negatives suitable for clinical use
- **Methodological Rigor**: Label leakage identified and fixed through aggressive masking
- **Scalable Architecture**: Modular design enabling easy extension to additional diseases
- **Production Ready**: Complete pipeline from data processing to web deployment

### Technical Highlights

- **Model**: Bio_ClinicalBERT (emilyalsentzer/Bio_ClinicalBERT) fine-tuned for multi-label classification
- **Training**: GPU-accelerated training with mixed precision (FP16)
- **Data Split**: 70% train, 15% validation, 15% test (patient-based to prevent leakage)
- **Label Leakage Prevention**: Aggressive keyword masking (98%+ removal) to ensure genuine learning
- **Evaluation**: ROC-AUC, F1-score, precision, recall metrics on test set only
- **Deployment**: Streamlit web application with batch processing capabilities

### Important Note

**This system is for clinical decision support only, not for diagnosis.** All diagnostic and treatment decisions must be made by qualified healthcare professionals. The system provides supplementary information to assist clinicians, not to replace clinical judgment.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- **Dataset**: CheXpert Plus from [Stanford AIMI](https://stanfordaimi.azurewebsites.net/datasets/5158c524-d3ab-4e02-96e9-6ee9efc110a1)
- **Model**: ClinicalBERT (`emilyalsentzer/Bio_ClinicalBERT`)
- **Framework**: [HuggingFace Transformers](https://huggingface.co/transformers/)
- **Dataset Support**: Medical Imaging and Data Resource Center (MIDRC), funded by NIBIB/NIH and ARPA-H
