import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import api from '../services/api';
import { Patient, Examination } from '../types';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { Badge } from '../components/common/Badge';
import {
  User,
  Activity,
  Calendar,
  FileText,
  UploadCloud,
  GitCompare,
  ArrowRight,
  Clock,
  Phone,
  Mail,
  Heart,
  AlertTriangle,
} from 'lucide-react';

export const PatientDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [patient, setPatient] = useState<Patient | null>(null);
  const [examinations, setExaminations] = useState<Examination[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    Promise.all([
      api.get<Patient>(`/patients/${id}`),
      api.get<Examination[]>('/examinations', { params: { patient_id: id } }),
    ])
      .then(([pRes, eRes]) => {
        setPatient(pRes.data);
        setExaminations(eRes.data);
      })
      .catch((err) => console.error('Failed to load patient profile:', err))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-slate-400 text-xs">
        <Activity className="w-5 h-5 animate-spin mr-2 text-sky-600" />
        Loading patient profile and examination history...
      </div>
    );
  }

  if (!patient) {
    return (
      <div className="p-8 text-center text-xs text-rose-600">
        Patient record not found.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      {/* Patient Header Card */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-sky-100 border border-sky-300 flex items-center justify-center text-sky-800 font-bold text-xl shadow-sm">
              {patient.full_name.charAt(0)}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-bold text-slate-800">{patient.full_name}</h1>
                <span className="font-mono text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 text-sky-700 border border-slate-200">
                  {patient.patient_uid}
                </span>
                {patient.is_synthetic && (
                  <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200 font-medium">
                    Synthetic Demo Record
                  </span>
                )}
              </div>
              <div className="text-xs text-slate-500 mt-1 flex flex-wrap items-center gap-4">
                <span>
                  <strong>Age/Sex:</strong> {patient.age ?? 'N/A'} yrs / {patient.gender}
                </span>
                <span>•</span>
                <span>
                  <strong>Blood Group:</strong> {patient.blood_group}
                </span>
                <span>•</span>
                <span>
                  <strong>DOB:</strong> {patient.date_of_birth || 'Not recorded'}
                </span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Link
              to={`/upload?patient_id=${patient.id}`}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg text-xs font-semibold shadow-sm transition"
            >
              <UploadCloud className="w-4 h-4" />
              Upload New Scan
            </Link>
            {examinations.length >= 2 && (
              <Link
                to={`/comparison?patient_id=${patient.id}`}
                className="inline-flex items-center gap-1.5 px-3 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold transition"
              >
                <GitCompare className="w-4 h-4 text-slate-600" />
                Compare Scans
              </Link>
            )}
          </div>
        </div>

        {/* Clinical History & Allergies subgrid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-6 pt-5 border-t border-slate-100 text-xs">
          <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200/80">
            <div className="font-semibold text-slate-700 flex items-center gap-1.5 mb-1">
              <Heart className="w-3.5 h-3.5 text-rose-500" />
              Recorded Medical History & Comorbidities
            </div>
            <p className="text-slate-600 leading-relaxed">
              {patient.medical_history || 'No prior medical history entered for this record.'}
            </p>
          </div>

          <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200/80">
            <div className="font-semibold text-slate-700 flex items-center gap-1.5 mb-1">
              <AlertTriangle className="w-3.5 h-3.5 text-amber-500" />
              Reported Allergies & Sensitivities
            </div>
            <p className="text-slate-600 leading-relaxed">{patient.allergies || 'None reported.'}</p>
          </div>
        </div>
      </div>

      {/* Longitudinal Examinations Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-slate-800">
              Longitudinal Chest Radiographic Examinations ({examinations.length})
            </h2>
            <p className="text-xs text-slate-400">Complete visit timeline and AI evaluation records</p>
          </div>
        </div>

        {examinations.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-100 text-slate-500 font-medium">
                <tr>
                  <th className="py-3 px-4">Exam UID</th>
                  <th className="py-3 px-4">Date</th>
                  <th className="py-3 px-4">View / Type</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Triage Priority</th>
                  <th className="py-3 px-4">Report Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {examinations.map((exam) => (
                  <tr key={exam.id} className="hover:bg-slate-50/80 transition">
                    <td className="py-3 px-4 font-mono font-medium text-sky-700">{exam.examination_uid}</td>
                    <td className="py-3 px-4 text-slate-600">
                      {new Date(exam.exam_date).toLocaleDateString()}
                    </td>
                    <td className="py-3 px-4 text-slate-600">
                      <span className="font-semibold">{exam.view_position}</span> Chest ({exam.visit_type})
                    </td>
                    <td className="py-3 px-4">
                      <Badge
                        variant={
                          exam.status === 'analyzed'
                            ? 'routine'
                            : exam.status === 'reported'
                            ? 'approved'
                            : 'default'
                        }
                      >
                        {exam.status.replace('_', ' ').toUpperCase()}
                      </Badge>
                    </td>
                    <td className="py-3 px-4">
                      {exam.triage_record ? (
                        <Badge
                          variant={
                            exam.triage_record.final_category === 'Urgent'
                              ? 'urgent'
                              : exam.triage_record.final_category === 'Priority'
                              ? 'priority'
                              : 'routine'
                          }
                        >
                          {exam.triage_record.final_category}
                        </Badge>
                      ) : (
                        <span className="text-slate-400 text-[11px]">—</span>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      {exam.latest_report_status ? (
                        <Badge variant={exam.latest_report_status === 'approved' ? 'approved' : 'draft'}>
                          {exam.latest_report_status.toUpperCase()}
                        </Badge>
                      ) : (
                        <span className="text-slate-400 text-[11px]">Pending Draft</span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right space-x-2">
                      {exam.analysis_run ? (
                        <Link
                          to={`/analysis/${exam.id}`}
                          className="text-sky-600 hover:text-sky-800 font-medium inline-flex items-center gap-1"
                        >
                          AI Results <ArrowRight className="w-3 h-3" />
                        </Link>
                      ) : (
                        <Link
                          to={`/upload?examination_id=${exam.id}&patient_id=${patient.id}`}
                          className="text-amber-600 hover:text-amber-700 font-medium"
                        >
                          Upload Scan
                        </Link>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-8 text-center text-xs text-slate-400">
            No examinations recorded for this patient yet.{' '}
            <Link to={`/upload?patient_id=${patient.id}`} className="text-sky-600 font-semibold hover:underline">
              Upload an X-ray now.
            </Link>
          </div>
        )}
      </div>
    </div>
  );
};
