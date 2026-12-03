# MedVision AI — Database Schema & Entity Relationships

The relational schema ensures strict referential integrity across patients, examinations, AI outputs, clinical reports, and audit trails.

```mermaid
erDiagram
    Role ||--o{ User : "authorizes"
    User ||--o{ Patient : "registers"
    User ||--o{ Examination : "attends"
    User ||--o{ ClinicalReport : "reviews"
    User ||--o{ AuditLog : "triggers"

    Patient ||--o{ Examination : "has"
    Patient ||--o{ ClinicalReport : "associates"
    Patient ||--o{ TriageRecord : "monitors"

    Examination ||--|| MedicalImage : "stores"
    Examination ||--|| AnalysisRun : "yields"
    Examination ||--o{ AIPrediction : "predicts"
    Examination ||--o{ ClinicalReport : "documents"
    Examination ||--|| TriageRecord : "triages"

    AnalysisRun ||--o{ AIPrediction : "contains"
    AnalysisRun ||--o{ ClinicalReport : "grounds"

    ChatConversation ||--o{ ChatMessage : "holds"
    User ||--o{ ChatConversation : "conducts"
```

## Relational Invariants
1. **Cascade Integrity**: Deletion of a patient safely cascades to their examinations, images, analysis runs, predictions, reports, and triage records.
2. **Audit Accountability**: User actions (logins, uploads, inference runs, report approvals, overrides) generate immutable `AuditLog` rows.
3. **No Phantom Findings**: `ClinicalReport` and `TriageRecord` link directly to foreign key `analysis_runs.id` and `ai_predictions`, preventing text fabrication without an underlying inference run.
