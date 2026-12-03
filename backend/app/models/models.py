from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(64), unique=True, nullable=False, index=True)
    display_name = Column(String(100), nullable=False)
    description = Column(Text, default="")
    permissions_json = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    department = Column(String(120), default="Diagnostic Radiology")
    license_number = Column(String(80), default="")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    last_login = Column(DateTime(timezone=True), nullable=True)

    role = relationship("Role", back_populates="users")
    audit_logs = relationship("AuditLog", back_populates="user")


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    patient_uid = Column(String(40), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False, index=True)
    date_of_birth = Column(String(20), nullable=True)
    age = Column(Integer, nullable=True)
    gender = Column(String(24), default="Unspecified")
    contact_phone = Column(String(40), default="")
    contact_email = Column(String(150), default="")
    blood_group = Column(String(12), default="Unknown")
    medical_history = Column(Text, default="")
    allergies = Column(Text, default="None reported")
    is_synthetic = Column(Boolean, default=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    examinations = relationship(
        "Examination", back_populates="patient", cascade="all, delete-orphan"
    )
    reports = relationship(
        "ClinicalReport", back_populates="patient", cascade="all, delete-orphan"
    )
    triage_records = relationship(
        "TriageRecord", back_populates="patient", cascade="all, delete-orphan"
    )


class Examination(Base):
    __tablename__ = "examinations"

    id = Column(Integer, primary_key=True, index=True)
    examination_uid = Column(String(64), unique=True, nullable=False, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False, index=True)
    attending_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    exam_date = Column(DateTime(timezone=True), default=utc_now, index=True)
    visit_type = Column(String(50), default="Outpatient")
    view_position = Column(String(24), default="PA")
    chief_complaint = Column(Text, default="")
    clinical_notes = Column(Text, default="")
    vitals_json = Column(JSON, default=dict)
    status = Column(String(32), default="pending_upload")  # pending_upload | image_uploaded | analyzed | reported
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    patient = relationship("Patient", back_populates="examinations")
    attending_user = relationship("User")
    medical_image = relationship(
        "MedicalImage",
        back_populates="examination",
        uselist=False,
        cascade="all, delete-orphan",
    )
    analysis_run = relationship(
        "AnalysisRun",
        back_populates="examination",
        uselist=False,
        cascade="all, delete-orphan",
    )
    predictions = relationship(
        "AIPrediction",
        back_populates="examination",
        cascade="all, delete-orphan",
    )
    reports = relationship(
        "ClinicalReport",
        back_populates="examination",
        cascade="all, delete-orphan",
    )
    triage_record = relationship(
        "TriageRecord",
        back_populates="examination",
        uselist=False,
        cascade="all, delete-orphan",
    )


class MedicalImage(Base):
    __tablename__ = "medical_images"

    id = Column(Integer, primary_key=True, index=True)
    examination_id = Column(
        Integer, ForeignKey("examinations.id"), unique=True, nullable=False, index=True
    )
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False, index=True)
    uploaded_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    storage_backend = Column(String(32), default="local")
    gcs_uri = Column(String(512), nullable=True)
    content_type = Column(String(64), default="image/png")
    file_size_bytes = Column(Integer, default=0)
    image_width = Column(Integer, default=0)
    image_height = Column(Integer, default=0)
    sha256_hash = Column(String(64), default="")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    examination = relationship("Examination", back_populates="medical_image")
    uploaded_by = relationship("User")


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"

    id = Column(Integer, primary_key=True, index=True)
    examination_id = Column(
        Integer, ForeignKey("examinations.id"), unique=True, nullable=False, index=True
    )
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False, index=True)
    analyzed_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    model_name = Column(String(120), nullable=False)
    model_architecture = Column(String(120), default="DenseNet121")
    training_dataset = Column(String(160), default="TorchXRayVision Multi-Dataset")
    model_version = Column(String(64), default="1.0.0")
    inference_mode = Column(String(40), nullable=False)  # pretrained_cnn | unavailable
    disclaimer_text = Column(Text, nullable=False)
    gradcam_path = Column(String(512), nullable=True)
    gradcam_target_pathology = Column(String(80), nullable=True)
    gradcam_note = Column(Text, default="")
    overall_summary = Column(Text, default="")
    max_abnormality_score = Column(Float, default=0.0)
    processing_time_ms = Column(Integer, default=0)
    image_quality_metrics_json = Column(JSON, default=dict)
    differential_diagnoses_json = Column(JSON, default=list)
    clinical_context_analysis_json = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    examination = relationship("Examination", back_populates="analysis_run")
    analyzed_by = relationship("User")


class AIPrediction(Base):
    __tablename__ = "ai_predictions"

    id = Column(Integer, primary_key=True, index=True)
    examination_id = Column(
        Integer, ForeignKey("examinations.id"), nullable=False, index=True
    )
    analysis_run_id = Column(
        Integer, ForeignKey("analysis_runs.id"), nullable=False, index=True
    )
    pathology_name = Column(String(80), nullable=False, index=True)
    confidence_score = Column(Float, nullable=False)
    is_detected = Column(Boolean, default=False)
    severity_indicator = Column(String(32), default="Low")
    anatomical_region = Column(String(120), default="Thoracic Cavity")
    clinical_significance = Column(Text, default="")
    threshold_used = Column(Float, default=0.5)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    examination = relationship("Examination", back_populates="predictions")


class ClinicalReport(Base):
    __tablename__ = "clinical_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_uid = Column(String(64), unique=True, nullable=False, index=True)
    examination_id = Column(
        Integer, ForeignKey("examinations.id"), nullable=False, index=True
    )
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False, index=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    llm_provider = Column(String(64), default="structured_clinical_engine")
    status = Column(
        String(40), default="draft", index=True
    )  # draft | approved | rejected
    is_ai_draft = Column(Boolean, default=True)
    patient_info_section = Column(Text, default="")
    examination_details_section = Column(Text, default="")
    clinical_history_section = Column(Text, default="")
    findings_section = Column(Text, default="")
    impression_section = Column(Text, default="")
    ai_prediction_summary = Column(JSON, default=list)
    confidence_summary = Column(JSON, default=dict)
    recommendations_section = Column(Text, default="")
    reporting_radiologist = Column(String(150), default="Pending Radiologist Sign-Off")
    report_date = Column(DateTime(timezone=True), default=utc_now)
    full_report_markdown = Column(Text, default="")
    clinician_notes = Column(Text, default="")
    rejection_reason = Column(Text, default="")
    provenance_notes = Column(Text, default="")
    disclaimer = Column(Text, nullable=False)
    pdf_path = Column(String(512), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    examination = relationship("Examination", back_populates="reports")
    patient = relationship("Patient", back_populates="reports")
    author = relationship("User", foreign_keys=[author_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_id])


class TriageRecord(Base):
    __tablename__ = "triage_records"

    id = Column(Integer, primary_key=True, index=True)
    examination_id = Column(
        Integer, ForeignKey("examinations.id"), unique=True, nullable=False, index=True
    )
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False, index=True)
    suggested_category = Column(String(40), nullable=False, index=True)  # Routine | Priority | Urgent
    final_category = Column(String(40), nullable=False, index=True)
    priority_score = Column(Integer, default=0)
    reasons_json = Column(JSON, default=list)
    supporting_findings_json = Column(JSON, default=list)
    uncertainty_note = Column(Text, default="")
    human_review_status = Column(
        String(32), default="pending"
    )  # pending | confirmed | overridden
    override_reason = Column(Text, default="")
    reviewed_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    disclaimer = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    examination = relationship("Examination", back_populates="triage_record")
    patient = relationship("Patient", back_populates="triage_records")
    reviewed_by = relationship("User")


class TriageRuleConfig(Base):
    __tablename__ = "triage_rules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False)
    pathology_name = Column(String(80), nullable=False)
    min_confidence = Column(Float, default=0.65)
    triage_category = Column(String(40), nullable=False)  # Routine | Priority | Urgent
    priority_weight = Column(Integer, default=50)
    description = Column(Text, default="")
    is_active = Column(Boolean, default=True)
    updated_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class ChatConversation(Base):
    __tablename__ = "chat_conversations"

    id = Column(Integer, primary_key=True, index=True)
    conversation_uid = Column(String(64), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=True, index=True)
    examination_id = Column(
        Integer, ForeignKey("examinations.id"), nullable=True, index=True
    )
    title = Column(String(200), default="Clinical AI Consultation")
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User")
    messages = relationship(
        "ChatMessage", back_populates="conversation", cascade="all, delete-orphan"
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(
        Integer, ForeignKey("chat_conversations.id"), nullable=False, index=True
    )
    role = Column(String(24), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    context_snapshot_json = Column(JSON, default=dict)
    llm_provider = Column(String(64), default="structured_clinical_engine")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    conversation = relationship("ChatConversation", back_populates="messages")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    user_email = Column(String(255), default="")
    user_role = Column(String(64), default="")
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(64), default="")
    resource_id = Column(String(64), default="")
    details_json = Column(JSON, default=dict)
    ip_address = Column(String(64), default="")
    status = Column(String(24), default="success")
    created_at = Column(DateTime(timezone=True), default=utc_now, index=True)

    user = relationship("User", back_populates="audit_logs")
