# MedVision AI — System Architecture Specification

## Overview & Multi-Modal Design
MedVision AI integrates deep convolutional medical image classification, explainable gradient attribution (Grad-CAM), generative clinical language modeling, and reactive frontend visualization.

```
+---------------------------------------------------------------------------------------+
|                                     USER INTERFACE                                    |
|                       React 18 + TypeScript + Tailwind CSS (Vite)                     |
|  - Modern Healthcare Palette   - 14 Dedicated Clinical Pages   - Recharts Analytics   |
+---------------------------------------------------------------------------------------+
                                           |  REST HTTP / JSON & Multipart
                                           v
+---------------------------------------------------------------------------------------+
|                               FASTAPI BACKEND SERVICE                                 |
|  - JWT Bearer Authentication & RBAC (Admin, Radiologist, Healthcare Professional)     |
|  - Pydantic v2 Request/Response Validation   - SQLAlchemy ORM Data Layer              |
|  - Clinical Audit Event Logging              - ReportLab PDF Generation Engine        |
+---------------------------------------------------------------------------------------+
        |                                |                                   |
        v                                v                                   v
+-----------------------+  +-------------------------------+  +-------------------------+
|     CNN INFERENCE     |  |       LLM CLINICAL ENGINE     |  |     DATA PERSISTENCE    |
| - TorchXRayVision     |  | - Google GenAI SDK            |  | - SQLite (Local Dev)    |
|   DenseNet-121        |  | - Gemini 2.5 Flash / Vertex   |  | - PostgreSQL (Cloud SQL)|
| - Res224 Preprocessing|  | - Structured Grounded Prompts |  | - Local File Storage    |
| - Feature Grad-CAM    |  | - Zero Extrapolation Guard    |  | - Optional GCP GCS      |
+-----------------------+  +-------------------------------+  +-------------------------+
```

## Architectural Decoupling & Modular Invariance
1. **Model Layer (`ml_models/`)**: Decoupled from web frameworks. Accepts image paths, normalizes pixels to `[-1024, 1024]` matching the CheXpert/NIH training distribution, runs tensor forward pass, extracts Grad-CAM gradients, and returns uncalibrated confidence scores.
2. **Clinical Decision Support Layer (`app/services/`)**: Evaluates uncalibrated CNN scores against clinician-defined triage thresholds (`triage_service.py`) and passes verified findings into the LLM synthesis pipeline (`llm_service.py`).
3. **Data Security & Privacy**: No patient identifiable data is leaked into model weights or shared without authorization. De-identification flags (`is_synthetic`) are tracked for all development records.
