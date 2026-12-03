from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


# ---------- Auth & User Schemas ----------
class RoleOut(BaseModel):
    id: int
    name: str
    display_name: str
    description: str
    permissions_json: List[str] = []

    class Config:
        from_attributes = True


class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    role_name: str = Field(default="healthcare_professional")
    department: str = Field(default="Diagnostic Radiology", max_length=120)
    license_number: str = Field(default="", max_length=80)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    department: Optional[str] = Field(default=None, max_length=120)
    license_number: Optional[str] = Field(default=None, max_length=80)


class AdminUserUpdate(BaseModel):
    full_name: Optional[str] = None
    role_name: Optional[str] = None
    department: Optional[str] = None
    license_number: Optional[str] = None
    is_active: Optional[bool] = None


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role_name: str
    role_display_name: str
    department: str
    license_number: str
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Patient Schemas ----------
class PatientCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    date_of_birth: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=0, le=130)
    gender: str = Field(default="Unspecified", max_length=24)
    contact_phone: str = Field(default="", max_length=40)
    contact_email: str = Field(default="", max_length=150)
    blood_group: str = Field(default="Unknown", max_length=12)
    medical_history: str = Field(default="")
    allergies: str = Field(default="None reported")
    is_synthetic: bool = True


class PatientUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    date_of_birth: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=0, le=130)
    gender: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    blood_group: Optional[str] = None
    medical_history: Optional[str] = None
    allergies: Optional[str] = None


class PatientOut(BaseModel):
    id: int
    patient_uid: str
    full_name: str
    date_of_birth: Optional[str] = None
    age: Optional[int] = None
    gender: str
    contact_phone: str
    contact_email: str
    blood_group: str
    medical_history: str
    allergies: str
    is_synthetic: bool
    created_at: datetime
    updated_at: datetime
    examination_count: int = 0

    class Config:
        from_attributes = True


# ---------- Examination & Image Schemas ----------
class ExaminationCreate(BaseModel):
    patient_id: int
    exam_date: Optional[datetime] = None
    visit_type: str = Field(default="Outpatient", max_length=50)
    view_position: str = Field(default="PA", max_length=24)
    chief_complaint: str = Field(default="")
    clinical_notes: str = Field(default="")
    vitals_json: Dict[str, Any] = Field(default_factory=dict)


class MedicalImageOut(BaseModel):
    id: int
    examination_id: int
    patient_id: int
    file_name: str
    storage_backend: str
    gcs_uri: Optional[str] = None
    content_type: str
    file_size_bytes: int
    image_width: int
    image_height: int
    image_url: str
    created_at: datetime


class AIPredictionOut(BaseModel):
    id: int
    pathology_name: str
    confidence_score: float
    is_detected: bool
    severity_indicator: str
    anatomical_region: str
    clinical_significance: str
    threshold_used: float

    class Config:
        from_attributes = True


class AnalysisRunOut(BaseModel):
    id: int
    examination_id: int
    patient_id: int
    model_name: str
    model_architecture: str
    training_dataset: str
    model_version: str
    inference_mode: str
    disclaimer_text: str
    gradcam_url: Optional[str] = None
    gradcam_target_pathology: Optional[str] = None
    gradcam_note: str
    overall_summary: str
    max_abnormality_score: float
    processing_time_ms: int
    image_quality_metrics_json: Dict[str, Any]
    differential_diagnoses_json: List[Dict[str, Any]]
    clinical_context_analysis_json: Dict[str, Any]
    predictions: List[AIPredictionOut] = []
    created_at: datetime


class TriageRecordOut(BaseModel):
    id: int
    examination_id: int
    patient_id: int
    patient_name: Optional[str] = None
    patient_uid: Optional[str] = None
    examination_uid: Optional[str] = None
    suggested_category: str
    final_category: str
    priority_score: int
    reasons_json: List[str]
    supporting_findings_json: List[Dict[str, Any]]
    uncertainty_note: str
    human_review_status: str
    override_reason: str
    reviewed_by_name: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    disclaimer: str
    created_at: datetime


class ExaminationOut(BaseModel):
    id: int
    examination_uid: str
    patient_id: int
    patient_name: Optional[str] = None
    patient_uid: Optional[str] = None
    exam_date: datetime
    visit_type: str
    view_position: str
    chief_complaint: str
    clinical_notes: str
    vitals_json: Dict[str, Any]
    status: str
    created_at: datetime
    medical_image: Optional[MedicalImageOut] = None
    analysis_run: Optional[AnalysisRunOut] = None
    triage_record: Optional[TriageRecordOut] = None
    latest_report_id: Optional[int] = None
    latest_report_status: Optional[str] = None


# ---------- Clinical Report Schemas ----------
class ReportGenerateRequest(BaseModel):
    examination_id: int
    clinician_notes: str = Field(default="")


class ReportUpdateRequest(BaseModel):
    findings_section: Optional[str] = None
    impression_section: Optional[str] = None
    clinical_history_section: Optional[str] = None
    recommendations_section: Optional[str] = None
    clinician_notes: Optional[str] = None


class ReportApprovalRequest(BaseModel):
    action: str = Field(..., pattern="^(approve|reject)$")
    clinician_notes: str = Field(default="")
    rejection_reason: str = Field(default="")


class ClinicalReportOut(BaseModel):
    id: int
    report_uid: str
    examination_id: int
    patient_id: int
    patient_name: Optional[str] = None
    patient_uid: Optional[str] = None
    examination_uid: Optional[str] = None
    llm_provider: str
    status: str
    is_ai_draft: bool
    patient_info_section: str
    examination_details_section: str
    clinical_history_section: str
    findings_section: str
    impression_section: str
    ai_prediction_summary: List[Dict[str, Any]]
    confidence_summary: Dict[str, Any]
    recommendations_section: str
    reporting_radiologist: str
    report_date: datetime
    full_report_markdown: str
    clinician_notes: str
    rejection_reason: str
    provenance_notes: str
    disclaimer: str
    reviewed_by_name: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    pdf_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime


# ---------- Triage Schemas ----------
class TriageSuggestRequest(BaseModel):
    examination_id: int


class TriageReviewRequest(BaseModel):
    action: str = Field(..., pattern="^(confirm|override)$")
    final_category: Optional[str] = Field(default=None, pattern="^(Routine|Priority|Urgent)$")
    override_reason: str = Field(default="")


class TriageRuleOut(BaseModel):
    id: int
    name: str
    pathology_name: str
    min_confidence: float
    triage_category: str
    priority_weight: int
    description: str
    is_active: bool

    class Config:
        from_attributes = True


class TriageRuleUpdate(BaseModel):
    min_confidence: Optional[float] = Field(default=None, ge=0.05, le=0.99)
    triage_category: Optional[str] = Field(default=None, pattern="^(Routine|Priority|Urgent)$")
    priority_weight: Optional[int] = Field(default=None, ge=1, le=100)
    is_active: Optional[bool] = None
    description: Optional[str] = None


# ---------- Chat Schemas ----------
class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_uid: Optional[str] = None
    patient_id: Optional[int] = None
    examination_id: Optional[int] = None


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    llm_provider: str
    context_snapshot_json: Dict[str, Any]
    created_at: datetime


class ChatConversationOut(BaseModel):
    id: int
    conversation_uid: str
    patient_id: Optional[int] = None
    examination_id: Optional[int] = None
    title: str
    created_at: datetime
    updated_at: datetime
    messages: List[ChatMessageOut] = []


# ---------- Comparison Schemas ----------
class ComparisonRequest(BaseModel):
    patient_id: int
    previous_examination_id: int
    current_examination_id: int


class FindingDeltaOut(BaseModel):
    pathology_name: str
    previous_confidence: float
    current_confidence: float
    delta: float
    previous_detected: bool
    current_detected: bool
    trend_label: str


class ComparisonResponse(BaseModel):
    patient_id: int
    patient_name: str
    patient_uid: str
    previous_examination: ExaminationOut
    current_examination: ExaminationOut
    finding_deltas: List[FindingDeltaOut]
    comparison_summary: str
    clinical_caution_notice: str


# ---------- Audit Log Schema ----------
class AuditLogOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    user_email: str
    user_role: str
    action: str
    resource_type: str
    resource_id: str
    details_json: Dict[str, Any]
    ip_address: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
