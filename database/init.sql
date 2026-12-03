-- MedVision AI PostgreSQL Initial Database Schema
-- Provides base relational tables and indexes matching SQLAlchemy declarative models.

CREATE TABLE IF NOT EXISTS roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(64) UNIQUE NOT NULL,
    display_name VARCHAR(100) NOT NULL,
    description TEXT DEFAULT '',
    permissions_json JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role_id INTEGER REFERENCES roles(id) ON DELETE RESTRICT,
    department VARCHAR(120) DEFAULT 'Diagnostic Radiology',
    license_number VARCHAR(80) DEFAULT '',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    last_login TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS patients (
    id SERIAL PRIMARY KEY,
    patient_uid VARCHAR(40) UNIQUE NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    date_of_birth VARCHAR(20),
    age INTEGER,
    gender VARCHAR(24) DEFAULT 'Unspecified',
    contact_phone VARCHAR(40) DEFAULT '',
    contact_email VARCHAR(150) DEFAULT '',
    blood_group VARCHAR(12) DEFAULT 'Unknown',
    medical_history TEXT DEFAULT '',
    allergies TEXT DEFAULT 'None reported',
    is_synthetic BOOLEAN DEFAULT TRUE,
    created_by_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS examinations (
    id SERIAL PRIMARY KEY,
    examination_uid VARCHAR(64) UNIQUE NOT NULL,
    patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    attending_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    exam_date TIMESTAMPTZ DEFAULT NOW(),
    visit_type VARCHAR(50) DEFAULT 'Outpatient',
    view_position VARCHAR(24) DEFAULT 'PA',
    chief_complaint TEXT DEFAULT '',
    clinical_notes TEXT DEFAULT '',
    vitals_json JSONB DEFAULT '{}'::jsonb,
    status VARCHAR(32) DEFAULT 'pending_upload',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS medical_images (
    id SERIAL PRIMARY KEY,
    examination_id INTEGER UNIQUE NOT NULL REFERENCES examinations(id) ON DELETE CASCADE,
    patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    uploaded_by_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(512) NOT NULL,
    storage_backend VARCHAR(32) DEFAULT 'local',
    gcs_uri VARCHAR(512),
    content_type VARCHAR(64) DEFAULT 'image/png',
    file_size_bytes INTEGER DEFAULT 0,
    image_width INTEGER DEFAULT 0,
    image_height INTEGER DEFAULT 0,
    sha256_hash VARCHAR(64) DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS analysis_runs (
    id SERIAL PRIMARY KEY,
    examination_id INTEGER UNIQUE NOT NULL REFERENCES examinations(id) ON DELETE CASCADE,
    patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    analyzed_by_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    model_name VARCHAR(120) NOT NULL,
    model_architecture VARCHAR(120) DEFAULT 'DenseNet121',
    training_dataset VARCHAR(160) DEFAULT 'TorchXRayVision Multi-Dataset',
    model_version VARCHAR(64) DEFAULT '1.0.0',
    inference_mode VARCHAR(40) NOT NULL,
    disclaimer_text TEXT NOT NULL,
    gradcam_path VARCHAR(512),
    gradcam_target_pathology VARCHAR(80),
    gradcam_note TEXT DEFAULT '',
    overall_summary TEXT DEFAULT '',
    max_abnormality_score DOUBLE PRECISION DEFAULT 0.0,
    processing_time_ms INTEGER DEFAULT 0,
    image_quality_metrics_json JSONB DEFAULT '{}'::jsonb,
    differential_diagnoses_json JSONB DEFAULT '[]'::jsonb,
    clinical_context_analysis_json JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ai_predictions (
    id SERIAL PRIMARY KEY,
    examination_id INTEGER NOT NULL REFERENCES examinations(id) ON DELETE CASCADE,
    analysis_run_id INTEGER NOT NULL REFERENCES analysis_runs(id) ON DELETE CASCADE,
    pathology_name VARCHAR(80) NOT NULL,
    confidence_score DOUBLE PRECISION NOT NULL,
    is_detected BOOLEAN DEFAULT FALSE,
    severity_indicator VARCHAR(32) DEFAULT 'Low',
    anatomical_region VARCHAR(120) DEFAULT 'Thoracic Cavity',
    clinical_significance TEXT DEFAULT '',
    threshold_used DOUBLE PRECISION DEFAULT 0.5,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS clinical_reports (
    id SERIAL PRIMARY KEY,
    report_uid VARCHAR(64) UNIQUE NOT NULL,
    examination_id INTEGER NOT NULL REFERENCES examinations(id) ON DELETE CASCADE,
    patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    author_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    reviewed_by_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    llm_provider VARCHAR(64) DEFAULT 'structured_clinical_engine',
    status VARCHAR(40) DEFAULT 'draft',
    is_ai_draft BOOLEAN DEFAULT TRUE,
    patient_info_section TEXT DEFAULT '',
    examination_details_section TEXT DEFAULT '',
    clinical_history_section TEXT DEFAULT '',
    findings_section TEXT DEFAULT '',
    impression_section TEXT DEFAULT '',
    ai_prediction_summary JSONB DEFAULT '[]'::jsonb,
    confidence_summary JSONB DEFAULT '{}'::jsonb,
    recommendations_section TEXT DEFAULT '',
    reporting_radiologist VARCHAR(150) DEFAULT 'Pending Radiologist Sign-Off',
    report_date TIMESTAMPTZ DEFAULT NOW(),
    full_report_markdown TEXT DEFAULT '',
    clinician_notes TEXT DEFAULT '',
    rejection_reason TEXT DEFAULT '',
    provenance_notes TEXT DEFAULT '',
    disclaimer TEXT NOT NULL,
    pdf_path VARCHAR(512),
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS triage_records (
    id SERIAL PRIMARY KEY,
    examination_id INTEGER UNIQUE NOT NULL REFERENCES examinations(id) ON DELETE CASCADE,
    patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    suggested_category VARCHAR(40) NOT NULL,
    final_category VARCHAR(40) NOT NULL,
    priority_score INTEGER DEFAULT 0,
    reasons_json JSONB DEFAULT '[]'::jsonb,
    supporting_findings_json JSONB DEFAULT '[]'::jsonb,
    uncertainty_note TEXT DEFAULT '',
    human_review_status VARCHAR(32) DEFAULT 'pending',
    override_reason TEXT DEFAULT '',
    reviewed_by_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    reviewed_at TIMESTAMPTZ,
    disclaimer TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS triage_rules (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) UNIQUE NOT NULL,
    pathology_name VARCHAR(80) NOT NULL,
    min_confidence DOUBLE PRECISION DEFAULT 0.65,
    triage_category VARCHAR(40) NOT NULL,
    priority_weight INTEGER DEFAULT 50,
    description TEXT DEFAULT '',
    is_active BOOLEAN DEFAULT TRUE,
    updated_by_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS chat_conversations (
    id SERIAL PRIMARY KEY,
    conversation_uid VARCHAR(64) UNIQUE NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    patient_id INTEGER REFERENCES patients(id) ON DELETE SET NULL,
    examination_id INTEGER REFERENCES examinations(id) ON DELETE SET NULL,
    title VARCHAR(200) DEFAULT 'Clinical AI Consultation',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id SERIAL PRIMARY KEY,
    conversation_id INTEGER NOT NULL REFERENCES chat_conversations(id) ON DELETE CASCADE,
    role VARCHAR(24) NOT NULL,
    content TEXT NOT NULL,
    context_snapshot_json JSONB DEFAULT '{}'::jsonb,
    llm_provider VARCHAR(64) DEFAULT 'structured_clinical_engine',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    user_email VARCHAR(255) DEFAULT '',
    user_role VARCHAR(64) DEFAULT '',
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(64) DEFAULT '',
    resource_id VARCHAR(64) DEFAULT '',
    details_json JSONB DEFAULT '{}'::jsonb,
    ip_address VARCHAR(64) DEFAULT '',
    status VARCHAR(24) DEFAULT 'success',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_patients_uid ON patients(patient_uid);
CREATE INDEX IF NOT EXISTS idx_patients_name ON patients(full_name);
CREATE INDEX IF NOT EXISTS idx_examinations_patient_id ON examinations(patient_id);
CREATE INDEX IF NOT EXISTS idx_examinations_uid ON examinations(examination_uid);
CREATE INDEX IF NOT EXISTS idx_examinations_exam_date ON examinations(exam_date);
CREATE INDEX IF NOT EXISTS idx_ai_predictions_pathology ON ai_predictions(pathology_name);
CREATE INDEX IF NOT EXISTS idx_clinical_reports_status ON clinical_reports(status);
CREATE INDEX IF NOT EXISTS idx_triage_records_category ON triage_records(final_category);
CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON audit_logs(created_at);
