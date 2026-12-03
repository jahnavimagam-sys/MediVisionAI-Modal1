export interface User {
  id: number;
  email: string;
  full_name: string;
  role_name: 'admin' | 'radiologist' | 'healthcare_professional';
  role_display_name: string;
  department: string;
  license_number: string;
  is_active: boolean;
  created_at: string;
  last_login?: string;
}

export interface Patient {
  id: number;
  patient_uid: string;
  full_name: string;
  date_of_birth?: string;
  age?: number;
  gender: string;
  contact_phone: string;
  contact_email: string;
  blood_group: string;
  medical_history: string;
  allergies: string;
  is_synthetic: boolean;
  created_at: string;
  updated_at: string;
  examination_count: number;
}

export interface MedicalImage {
  id: number;
  examination_id: number;
  patient_id: number;
  file_name: string;
  storage_backend: string;
  content_type: string;
  file_size_bytes: number;
  image_width: number;
  image_height: number;
  image_url: string;
  created_at: string;
}

export interface AIPrediction {
  id: number;
  pathology_name: string;
  confidence_score: number;
  is_detected: boolean;
  severity_indicator: string;
  anatomical_region: string;
  clinical_significance: string;
  threshold_used: number;
}

export interface AnalysisRun {
  id: number;
  examination_id: number;
  patient_id: number;
  model_name: string;
  model_architecture: string;
  training_dataset: string;
  model_version: string;
  inference_mode: string;
  disclaimer_text: string;
  gradcam_url?: string;
  gradcam_target_pathology?: string;
  gradcam_note: string;
  overall_summary: string;
  max_abnormality_score: number;
  processing_time_ms: number;
  image_quality_metrics_json: Record<string, any>;
  differential_diagnoses_json: Array<{
    condition: string;
    supporting_findings: string[];
    clinical_rationale: string;
    confidence_band: string;
  }>;
  clinical_context_analysis_json: Record<string, any>;
  predictions: AIPrediction[];
  created_at: string;
}

export interface TriageRecord {
  id: number;
  examination_id: number;
  patient_id: number;
  patient_name?: string;
  patient_uid?: string;
  examination_uid?: string;
  suggested_category: 'Routine' | 'Priority' | 'Urgent';
  final_category: 'Routine' | 'Priority' | 'Urgent';
  priority_score: number;
  reasons_json: string[];
  supporting_findings_json: Array<{
    pathology_name: string;
    confidence_score: number;
    rule_name: string;
    rule_category: string;
  }>;
  uncertainty_note: string;
  human_review_status: 'pending' | 'confirmed' | 'overridden';
  override_reason: string;
  reviewed_by_name?: string;
  reviewed_at?: string;
  disclaimer: string;
  created_at: string;
}

export interface Examination {
  id: number;
  examination_uid: string;
  patient_id: number;
  patient_name?: string;
  patient_uid?: string;
  exam_date: string;
  visit_type: string;
  view_position: string;
  chief_complaint: string;
  clinical_notes: string;
  vitals_json: Record<string, any>;
  status: 'pending_upload' | 'image_uploaded' | 'analyzed' | 'reported';
  created_at: string;
  medical_image?: MedicalImage;
  analysis_run?: AnalysisRun;
  triage_record?: TriageRecord;
  latest_report_id?: number;
  latest_report_status?: string;
}

export interface ClinicalReport {
  id: number;
  report_uid: string;
  examination_id: number;
  patient_id: number;
  patient_name?: string;
  patient_uid?: string;
  examination_uid?: string;
  llm_provider: string;
  status: 'draft' | 'approved' | 'rejected';
  is_ai_draft: boolean;
  patient_info_section: string;
  examination_details_section: string;
  clinical_history_section: string;
  findings_section: string;
  impression_section: string;
  ai_prediction_summary: any[];
  confidence_summary: Record<string, any>;
  recommendations_section: string;
  reporting_radiologist: string;
  report_date: string;
  full_report_markdown: string;
  clinician_notes: string;
  rejection_reason: string;
  provenance_notes: string;
  disclaimer: string;
  reviewed_by_name?: string;
  reviewed_at?: string;
  pdf_url?: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  llm_provider: string;
  context_snapshot_json: Record<string, any>;
  created_at: string;
}

export interface ChatConversation {
  id: number;
  conversation_uid: string;
  patient_id?: number;
  examination_id?: number;
  title: string;
  created_at: string;
  updated_at: string;
  messages: ChatMessage[];
}

export interface FindingDelta {
  pathology_name: string;
  previous_confidence: number;
  current_confidence: number;
  delta: number;
  previous_detected: boolean;
  current_detected: boolean;
  trend_label: string;
}

export interface ComparisonResponse {
  patient_id: number;
  patient_name: string;
  patient_uid: string;
  previous_examination: Examination;
  current_examination: Examination;
  finding_deltas: FindingDelta[];
  comparison_summary: string;
  clinical_caution_notice: string;
}

export interface TriageRule {
  id: number;
  name: string;
  pathology_name: string;
  min_confidence: number;
  triage_category: 'Routine' | 'Priority' | 'Urgent';
  priority_weight: number;
  description: string;
  is_active: boolean;
}

export interface AuditLog {
  id: number;
  user_id?: number;
  user_email: string;
  user_role: string;
  action: string;
  resource_type: string;
  resource_id: string;
  details_json: Record<string, any>;
  ip_address: string;
  status: string;
  created_at: string;
}
