# MedVision AI: An Intelligent Chest X-Ray Analysis and Clinical Reporting System

[![Backend: FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg?logo=fastapi)](https://fastapi.tiangolo.com)
[![Frontend: React + Vite + TS](https://img.shields.io/badge/Frontend-React%2018%20%7C%20TypeScript%20%7C%20Tailwind-61DAFB.svg?logo=react)](https://react.dev)
[![AI Engine: TorchXRayVision](https://img.shields.io/badge/AI%20Engine-DenseNet121%20(TorchXRayVision)-EE4C2C.svg?logo=pytorch)](https://github.com/mlmed/torchxrayvision)
[![Database: PostgreSQL / SQLite](https://img.shields.io/badge/Database-PostgreSQL%20%2F%20SQLite-336791.svg?logo=postgresql)](https://www.postgresql.org)
[![Cloud: GCP & Docker](https://img.shields.io/badge/Cloud-Google%20Cloud%20Platform%20%26%20Docker-4285F4.svg?logo=googlecloud)](https://cloud.google.com)

---

## 1. Project Overview
**MedVision AI** is an AI-powered radiology intelligence platform designed to assist radiologists and healthcare professionals in:
1. Analyzing chest X-ray images using genuine deep learning classification.
2. Identifying potential thoracic abnormalities with confidence scores and severity indicators.
3. Generating explainability attention maps via Gradient-weighted Class Activation Mapping (**Grad-CAM**).
4. Generating structured clinical radiology reports via grounded Large Language Models (LLMs) with professional review workflows.
5. Prioritizing patient examinations through automated clinical triage rules.
6. Tracking disease trajectory through longitudinal scan comparison.
7. Managing synthetic/de-identified patient records and maintaining clinical audit trails.

> **CRITICAL MEDICAL DISCLAIMER**: MedVision AI functions strictly as a clinical decision-support tool, **NOT** as an autonomous replacement for licensed radiologists or physicians. All AI predictions, Grad-CAM attention maps, and drafted reports are marked as preliminary drafts requiring verification and sign-off by a qualified healthcare professional.

---

## 2. Problem Statement
Traditional radiology workflows suffer from:
- **High Image Volume Bottlenecks**: Heavy backlogs in interpreting emergency and outpatient radiographs.
- **Reporting Inconsistencies**: Disjointed narrative reporting lacking standardized thoracic classification codes.
- **Fragmented Longitudinal Records**: Difficulty comparing past baseline scans with follow-ups side-by-side.
- **Triage Delay**: Urgent findings (such as acute pneumothorax or massive effusion) getting lost in routine queues.

MedVision AI provides a unified, modern solution to these clinical challenges.

---

## 3. Five Mandatory Project Objectives

| Objective | Description | Implementation Status |
| :--- | :--- | :--- |
| **Objective 1: Multimodal AI Architecture** | Integrated Computer Vision (CNNs), Generative LLMs, FastAPI services, and React 18 TypeScript frontend. | **Completed & Verified** |
| **Objective 2: Medical Image Processing & Analysis** | 224x224 intensity normalization `[-1024, 1024]`, DenseNet-121 inference across 8 monitored thoracic pathologies. | **Completed & Verified** |
| **Objective 3: AI-Generated Clinical Findings** | Structured interpretation connecting confidence scores, differential diagnoses, image quality metrics, and patient context. | **Completed & Verified** |
| **Objective 4: Clinical Decision Support & Governance** | Decision support triage (Urgent, Priority, Routine), radiologist sign-off workflow, and Grad-CAM explainability maps. | **Completed & Verified** |
| **Objective 5: Integrated Platform** | 14 unified pages covering Patient CRUD, X-Ray Upload, Analysis, Reporting, Chatbot, Triage, and Comparison. | **Completed & Verified** |

---

## 4. Key Application Modules & 14 Dedicated Pages

1. **Login Page (`/login`)**: Secure JWT authentication with quick 1-click demonstration credentials for Admin, Radiologist, and Clinician.
2. **Registration Page (`/register`)**: Account creation with department and medical license registration.
3. **Main Dashboard (`/`)**: Real-time KPI cards, above-threshold detection bar charts, triage breakdown pie charts, and recent activity timeline.
4. **Patient Management (`/patients`)**: Registry table with search, gender filtering, and modal to register new patients.
5. **Patient Profile (`/patients/:id`)**: Longitudinal visit timeline, medical history, reported allergies, and prior X-rays.
6. **X-Ray Upload (`/upload`)**: Drag-and-drop or file selector supporting PNG/JPG/JPEG up to 15MB with live preview and projection view options.
7. **AI Analysis Results (`/analysis/:id`)**: Dual radiograph and Grad-CAM attention maps, prediction confidence bars, severity indicators, and differential diagnosis considerations.
8. **Clinical Reports Registry (`/reports`)**: Centralized repository of all generated reports with status filtering (Draft, Approved, Rejected).
9. **Clinical Report Editor (`/reports/:id`)**: Structured editable sections (Findings, Impression, Recommendations, Notes) with radiologist sign-off buttons and instant PDF export.
10. **Interactive Clinical Chat (`/chat`)**: Context-aware clinical assistant grounded in the selected patient and examination data.
11. **Automated Triage Management (`/triage`)**: Priority review queue (Urgent, Priority, Routine) with clinician override capability and rule inspector.
12. **Longitudinal Scan Comparison (`/comparison`)**: Side-by-side baseline vs follow-up radiographs with calculated confidence score deltas and trajectory labels.
13. **Analytics Dashboard (`/analytics`)**: Cohort-wide detection frequencies, average confidence scores, and processing throughput metrics.
14. **User Profile (`/profile`)**: Credential management and personal information updates.
15. **Administration (`/admin`)**: User activation/deactivation, role governance, system health diagnostics, and audit logs.

---

## 5. Technology Stack

- **Frontend**: React 18, TypeScript, Tailwind CSS, Vite, Lucide Icons, Recharts, Axios.
- **Backend**: Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Passlib/Bcrypt, Python-Jose (JWT), ReportLab (PDF).
- **AI & ML**: PyTorch, TorchXRayVision (`densenet121-res224-all`), OpenCV, NumPy, Pillow, Scikit-Image.
- **Database**: PostgreSQL (Production / Docker), SQLite (Local zero-config development).
- **Cloud & Deployment**: Google Cloud Run, Cloud Storage (GCS), Cloud SQL, Docker, Docker Compose.

---

## 6. Monitored Pathologies & Model Metadata

| Pathology Label | Anatomical Target | Decision Threshold | Clinical Significance |
| :--- | :--- | :--- | :--- |
| **Atelectasis** | Pulmonary Parenchyma / Bases | 0.50 | Partial alveolar collapse; volume loss |
| **Cardiomegaly** | Cardiac Silhouette / Mediastinum | 0.50 | Cardiothoracic ratio > 0.50 on PA view |
| **Consolidation** | Alveolar Airspaces | 0.50 | Alveolar exudate / cellular replacement |
| **Edema** | Perihilar & Interstitium | 0.50 | Pulmonary vascular congestion / fluid |
| **Pleural Effusion** | Costophrenic Angles / Pleura | 0.50 | Pathologic pleural fluid accumulation |
| **Pneumonia** | Lobar / Segmental Fields | 0.50 | Infectious inflammatory airspace pattern |
| **Pneumothorax** | Pleural Margin / Apex | 0.50 | Free air in pleural space (High Urgency) |
| **Lung Opacity** | Bilateral Lung Fields | 0.50 | Non-specific increased radiographic density |

---

## 7. Quick Start & Execution Guide

### Option 1: Local Full-Stack Launch (Development Mode)

#### Step 1: Start Backend
```powershell
# In repository root
$env:PYTHONPATH="backend"
& ".\backend\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
The backend initializes database tables, seeds demonstration clinicians, triage rules, and synthetic patients, and serves API docs at `http://127.0.0.1:8000/docs`.

#### Step 2: Start Frontend
```powershell
cd frontend
npm run dev
```
Open your browser at `http://localhost:5173`.

#### Demonstration Accounts
| Role | Email | Password |
| :--- | :--- | :--- |
| **Radiologist (Reviewer)** | `radiologist@medvision.ai` | `Radio@12345` |
| **Clinician (Uploader)** | `clinician@medvision.ai` | `Clinic@12345` |
| **Administrator** | `admin@medvision.ai` | `Admin@12345` |

---

### Option 2: Docker Compose Multi-Container Launch
```bash
docker-compose up --build -d
```
Access the application at `http://localhost`.

---

## 8. Automated Testing
Run the complete automated backend test suite:
```powershell
$env:PYTHONPATH="backend"
& ".\backend\.venv\Scripts\python.exe" -m pytest backend\tests -v
```
Tests verify:
- Authentication & JWT validation
- Patient CRUD and search
- Real chest X-ray image upload and preprocessing
- DenseNet-121 inference & Grad-CAM map generation
- Clinical report drafting, editing, sign-off, and PDF rendering
- Triage rule evaluation and clinician override
