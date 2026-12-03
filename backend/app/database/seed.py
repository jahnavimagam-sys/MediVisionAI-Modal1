from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.core.security import get_password_hash
from app.models.models import (
    Examination,
    Patient,
    Role,
    TriageRuleConfig,
    User,
)


DEFAULT_ROLES = [
    {
        "name": "admin",
        "display_name": "Administrator",
        "description": "Full platform administration, user/role management, triage rule configuration, and audit log oversight.",
        "permissions_json": [
            "patients:read",
            "patients:write",
            "patients:delete",
            "analysis:run",
            "reports:generate",
            "reports:approve",
            "triage:review",
            "triage:configure",
            "chat:use",
            "admin:manage",
        ],
    },
    {
        "name": "radiologist",
        "display_name": "Radiologist",
        "description": "Board-certified radiologist or physician authorized to analyze X-rays, edit/approve clinical reports, and confirm or override triage suggestions.",
        "permissions_json": [
            "patients:read",
            "patients:write",
            "analysis:run",
            "reports:generate",
            "reports:approve",
            "triage:review",
            "chat:use",
        ],
    },
    {
        "name": "healthcare_professional",
        "display_name": "Healthcare Professional",
        "description": "Clinical staff authorized to manage patients, upload chest X-rays, trigger preliminary AI analysis, draft reports, and consult clinical chat.",
        "permissions_json": [
            "patients:read",
            "patients:write",
            "analysis:run",
            "reports:generate",
            "chat:use",
        ],
    },
]

DEFAULT_TRIAGE_RULES = [
    {
        "name": "Urgent Pneumothorax Alert",
        "pathology_name": "Pneumothorax",
        "min_confidence": 0.55,
        "triage_category": "Urgent",
        "priority_weight": 95,
        "description": "Flags potential pneumothorax above 55% model confidence for immediate radiologist review.",
    },
    {
        "name": "Urgent Severe Pleural Effusion",
        "pathology_name": "Pleural Effusion",
        "min_confidence": 0.75,
        "triage_category": "Urgent",
        "priority_weight": 88,
        "description": "Flags high-confidence pleural effusion for urgent clinical evaluation.",
    },
    {
        "name": "Priority Pulmonary Edema",
        "pathology_name": "Edema",
        "min_confidence": 0.60,
        "triage_category": "Priority",
        "priority_weight": 78,
        "description": "Elevates suspected pulmonary edema to Priority Review.",
    },
    {
        "name": "Priority Pneumonia / Consolidation",
        "pathology_name": "Pneumonia",
        "min_confidence": 0.58,
        "triage_category": "Priority",
        "priority_weight": 74,
        "description": "Elevates pneumonia-related findings to Priority Review.",
    },
    {
        "name": "Priority Consolidation",
        "pathology_name": "Consolidation",
        "min_confidence": 0.60,
        "triage_category": "Priority",
        "priority_weight": 72,
        "description": "Elevates alveolar consolidation findings to Priority Review.",
    },
    {
        "name": "Priority Cardiomegaly",
        "pathology_name": "Cardiomegaly",
        "min_confidence": 0.68,
        "triage_category": "Priority",
        "priority_weight": 65,
        "description": "Elevates enlarged cardiac silhouette findings for clinician review.",
    },
    {
        "name": "Priority Atelectasis",
        "pathology_name": "Atelectasis",
        "min_confidence": 0.68,
        "triage_category": "Priority",
        "priority_weight": 62,
        "description": "Elevates suspected atelectasis above 68% confidence.",
    },
    {
        "name": "Priority Lung Opacity",
        "pathology_name": "Lung Opacity",
        "min_confidence": 0.65,
        "triage_category": "Priority",
        "priority_weight": 60,
        "description": "Elevates focal or diffuse lung opacity findings.",
    },
]

SYNTHETIC_PATIENTS = [
    {
        "patient_uid": "MV-SYN-1001",
        "full_name": "Synthetic Patient Alpha",
        "date_of_birth": "1964-04-12",
        "age": 62,
        "gender": "Male",
        "contact_phone": "+1-555-0101",
        "contact_email": "alpha.synthetic@example.invalid",
        "blood_group": "O+",
        "medical_history": "Synthetic demo record: Hypertension, former smoker (20 pack-years), mild dyspnea on exertion.",
        "allergies": "Penicillin (synthetic demo)",
        "is_synthetic": True,
    },
    {
        "patient_uid": "MV-SYN-1002",
        "full_name": "Synthetic Patient Beta",
        "date_of_birth": "1978-09-23",
        "age": 48,
        "gender": "Female",
        "contact_phone": "+1-555-0102",
        "contact_email": "beta.synthetic@example.invalid",
        "blood_group": "A+",
        "medical_history": "Synthetic demo record: History of community-acquired cough and fever; baseline normal cardiac function.",
        "allergies": "None reported",
        "is_synthetic": True,
    },
    {
        "patient_uid": "MV-SYN-1003",
        "full_name": "Synthetic Patient Gamma",
        "date_of_birth": "1955-11-05",
        "age": 71,
        "gender": "Male",
        "contact_phone": "+1-555-0103",
        "contact_email": "gamma.synthetic@example.invalid",
        "blood_group": "B+",
        "medical_history": "Synthetic demo record: Chronic heart failure (NYHA Class II), bilateral ankle edema.",
        "allergies": "Sulfa drugs (synthetic demo)",
        "is_synthetic": True,
    },
    {
        "patient_uid": "MV-SYN-1004",
        "full_name": "Synthetic Patient Delta",
        "date_of_birth": "1991-02-17",
        "age": 35,
        "gender": "Female",
        "contact_phone": "+1-555-0104",
        "contact_email": "delta.synthetic@example.invalid",
        "blood_group": "AB-",
        "medical_history": "Synthetic demo record: Pre-employment screening radiograph, asymptomatic.",
        "allergies": "None reported",
        "is_synthetic": True,
    },
]


def seed_database(db: Session) -> None:
    role_map = {}
    for role_data in DEFAULT_ROLES:
        role = db.query(Role).filter(Role.name == role_data["name"]).first()
        if not role:
            role = Role(**role_data)
            db.add(role)
            db.flush()
        role_map[role.name] = role

    demo_users = [
        {
            "email": "admin@medvision.ai",
            "full_name": "Dr. Elena Vance (Admin)",
            "password": "Admin@12345",
            "role_id": role_map["admin"].id,
            "department": "Clinical AI Operations",
            "license_number": "MV-ADM-001",
        },
        {
            "email": "radiologist@medvision.ai",
            "full_name": "Dr. Marcus Sterling, MD",
            "password": "Radio@12345",
            "role_id": role_map["radiologist"].id,
            "department": "Thoracic Radiology",
            "license_number": "RAD-94821",
        },
        {
            "email": "clinician@medvision.ai",
            "full_name": "Sarah Jenkins, NP",
            "password": "Clinic@12345",
            "role_id": role_map["healthcare_professional"].id,
            "department": "Pulmonology & Urgent Care",
            "license_number": "NP-41092",
        },
    ]

    radiologist_user = None
    for user_data in demo_users:
        existing = db.query(User).filter(User.email == user_data["email"]).first()
        if not existing:
            user = User(
                email=user_data["email"],
                full_name=user_data["full_name"],
                hashed_password=get_password_hash(user_data["password"]),
                role_id=user_data["role_id"],
                department=user_data["department"],
                license_number=user_data["license_number"],
                is_active=True,
            )
            db.add(user)
            db.flush()
            existing = user
        if user_data["email"] == "radiologist@medvision.ai":
            radiologist_user = existing

    for rule_data in DEFAULT_TRIAGE_RULES:
        existing_rule = (
            db.query(TriageRuleConfig)
            .filter(TriageRuleConfig.name == rule_data["name"])
            .first()
        )
        if not existing_rule:
            db.add(TriageRuleConfig(**rule_data))

    for idx, p_data in enumerate(SYNTHETIC_PATIENTS):
        existing_patient = (
            db.query(Patient).filter(Patient.patient_uid == p_data["patient_uid"]).first()
        )
        if not existing_patient:
            patient = Patient(
                **p_data,
                created_by_id=radiologist_user.id if radiologist_user else None,
            )
            db.add(patient)
            db.flush()
            # Create an initial pending examination record (no fake AI predictions!)
            if idx < 2:
                exam = Examination(
                    examination_uid=f"MV-EXM-SEED-{1001 + idx}",
                    patient_id=patient.id,
                    attending_user_id=radiologist_user.id if radiologist_user else None,
                    exam_date=datetime.now(timezone.utc) - timedelta(days=idx + 1),
                    visit_type="Outpatient",
                    view_position="PA",
                    chief_complaint="Synthetic intake scheduled for chest radiograph upload",
                    clinical_notes="Awaiting chest X-ray upload and real CNN analysis.",
                    vitals_json={"spo2": "97%", "hr": "76 bpm", "bp": "124/78 mmHg"},
                    status="pending_upload",
                )
                db.add(exam)

    db.commit()
