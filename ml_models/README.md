# MedVision AI — Medical Imaging ML Pipeline (`ml_models/`)

## Selected Pretrained Model
- **Model Name**: `densenet121-res224-all` (via `torchxrayvision`)
- **Architecture**: 121-layer Densely Connected Convolutional Network (DenseNet-121)
- **Training Datasets**: Combined multi-institutional chest radiograph cohorts (NIH ChestX-ray14, Stanford CheXpert, MIT MIMIC-CXR, PadChest, RSNA Pneumonia Challenge)
- **Input Image Requirements**:
  - Accepted upload formats: PNG, JPG, JPEG
  - Preprocessing: Grayscale conversion, center-square crop, bilinear resize to `224x224`, intensity normalization to `[-1024, 1024]` matching TorchXRayVision training distribution.
- **Supported Pathology Predictions**:
  - `Atelectasis`, `Cardiomegaly`, `Consolidation`, `Edema`, `Pleural Effusion` (`Effusion`), `Pneumonia`, `Pneumothorax`, `Lung Opacity`
- **Explainability**:
  - Genuine Gradient-weighted Class Activation Mapping (**Grad-CAM**) extracted from the final convolutional feature block (`model.features`) with respect to the top predicted pathology score.
  - Clearly labeled as model attention visualization, not clinically validated lesion segmentation.
- **License & Citation**:
  - TorchXRayVision is released under the Apache-2.0 License (`ml_models` / Cohen et al., 2022).
- **Limitations**:
  - Model outputs are uncalibrated across unseen hospital scanners/populations and are strictly **preliminary decision-support signals**, never confirmed diagnoses.
  - External weights (`~/.torchxrayvision/models_data/`) are downloaded automatically on first inference if internet access is present, or can be pre-cached for air-gapped / container deployments.
