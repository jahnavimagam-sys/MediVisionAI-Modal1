# MedVision AI — REST API Documentation

The MedVision AI FastAPI backend exposes an interactive OpenAPI specification at `/docs` and ReDoc at `/redoc`.

## Base URLs
- Local Development: `http://localhost:8000/api`
- Cloud Run / Docker: `http://localhost/api`

---

## 1. Authentication (`/api/auth`)
| Method | Endpoint | Description | Roles |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Register new clinician account | Public |
| `POST` | `/api/auth/login` | Authenticate with email/password; returns JWT | Public |
| `POST` | `/api/auth/logout` | Revoke active access token | Authenticated |
| `GET` | `/api/auth/me` | Fetch active user credentials and role | Authenticated |
| `PUT` | `/api/auth/profile` | Update profile information | Authenticated |

---

## 2. Patients (`/api/patients`)
| Method | Endpoint | Description | Roles |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/patients` | List/search patients by name, UID, or gender | Authenticated |
| `POST` | `/api/patients` | Register a new patient record | Authenticated |
| `GET` | `/api/patients/{id}` | Retrieve patient details and exam counts | Authenticated |
| `PUT` | `/api/patients/{id}` | Update patient demographics and history | Authenticated |
| `DELETE` | `/api/patients/{id}` | Delete patient record and related data | Admin |

---

## 3. AI Image Analysis (`/api/analysis`)
| Method | Endpoint | Description | Roles |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/analysis/upload` | Multipart upload for chest X-ray image | Authenticated |
| `POST` | `/api/analysis/{id}/predict` | Execute DenseNet-121 inference & Grad-CAM | Authenticated |
| `GET` | `/api/analysis/{id}/results` | Fetch model predictions and quality metrics | Authenticated |
| `GET` | `/api/analysis/{id}/image` | Stream original chest radiograph | Authenticated |
| `GET` | `/api/analysis/{id}/gradcam` | Stream Grad-CAM attention overlay PNG | Authenticated |
| `GET` | `/api/analysis/diagnostics` | Return model weights and device health | Authenticated |

---

## 4. Clinical Reports (`/api/reports`)
| Method | Endpoint | Description | Roles |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/reports` | List reports filtered by patient or status | Authenticated |
| `POST` | `/api/reports/generate` | Trigger LLM structured report generation | Authenticated |
| `GET` | `/api/reports/{id}` | Retrieve detailed structured report | Authenticated |
| `PUT` | `/api/reports/{id}` | Update draft sections & re-render PDF | Authenticated |
| `POST` | `/api/reports/{id}/approve` | Sign off or reject clinical report | Radiologist, Admin |
| `GET` | `/api/reports/{id}/pdf` | Stream finalized/draft PDF report document | Authenticated |

---

## 5. Automated Triage (`/api/triage`)
| Method | Endpoint | Description | Roles |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/triage` | List categorized queue (Urgent/Priority/Routine)| Authenticated |
| `POST` | `/api/triage/suggest` | Re-evaluate rules for examination | Authenticated |
| `POST` | `/api/triage/{id}/review` | Confirm or override triage suggestion | Radiologist, Admin |
| `GET` | `/api/triage/rules` | List active decision-support rules | Authenticated |
| `PUT` | `/api/triage/rules/{id}` | Update threshold confidence or priority weight | Admin |

---

## 6. Longitudinal Scan Comparison (`/api/comparison`)
| Method | Endpoint | Description | Roles |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/comparison/{patient_id}` | List analyzed scans for patient | Authenticated |
| `POST` | `/api/comparison` | Compute confidence score deltas between scans | Authenticated |

---

## 7. Clinical Chat Assistant (`/api/chat`)
| Method | Endpoint | Description | Roles |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/chat/history` | List user consultation conversations | Authenticated |
| `POST` | `/api/chat/message` | Send grounded question with exam context | Authenticated |

---

## 8. Analytics & Admin (`/api/analytics`, `/api/admin`)
| Method | Endpoint | Description | Roles |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/analytics/dashboard` | Aggregated dashboard stats & detections | Authenticated |
| `GET` | `/api/admin/users` | List platform users | Admin |
| `PUT` | `/api/admin/users/{id}` | Activate/deactivate or modify role | Admin |
| `GET` | `/api/admin/audit-logs` | Query security and clinical audit trails | Admin |
| `GET` | `/api/admin/system-status` | Inspect host platform & ML runtimes | Admin |
