import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import api, { withAuthToken } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { ClinicalReport } from '../types';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { Badge } from '../components/common/Badge';
import {
  FileText,
  Download,
  CheckCircle2,
  XCircle,
  Save,
  Edit3,
  Clock,
  ShieldCheck,
  AlertCircle,
  Activity,
  ArrowLeft,
} from 'lucide-react';

export const ReportDetails: React.FC = () => {
  const { reportId } = useParams<{ reportId: string }>();
  const { hasRole, user } = useAuth();
  const [report, setReport] = useState<ClinicalReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [acting, setActing] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  // Editable fields
  const [findingsSection, setFindingsSection] = useState('');
  const [impressionSection, setImpressionSection] = useState('');
  const [recommendationsSection, setRecommendationsSection] = useState('');
  const [clinicianNotes, setClinicianNotes] = useState('');

  useEffect(() => {
    if (!reportId) return;
    setLoading(true);
    api.get<ClinicalReport>(`/reports/${reportId}`)
      .then((res) => {
        setReport(res.data);
        setFindingsSection(res.data.findings_section);
        setImpressionSection(res.data.impression_section);
        setRecommendationsSection(res.data.recommendations_section);
        setClinicianNotes(res.data.clinician_notes || '');
      })
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load report.'))
      .finally(() => setLoading(false));
  }, [reportId]);

  const handleSaveEdits = async () => {
    if (!reportId) return;
    setSaving(true);
    setError('');
    setMessage('');
    try {
      const res = await api.put<ClinicalReport>(`/reports/${reportId}`, {
        findings_section: findingsSection,
        impression_section: impressionSection,
        recommendations_section: recommendationsSection,
        clinician_notes: clinicianNotes,
      });
      setReport(res.data);
      setMessage('Draft sections successfully updated and PDF re-rendered.');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to update report.');
    } finally {
      setSaving(false);
    }
  };

  const handleApprove = async () => {
    if (!reportId) return;
    setActing(true);
    setError('');
    setMessage('');
    try {
      const res = await api.post<ClinicalReport>(`/reports/${reportId}/approve`, {
        action: 'approve',
        clinician_notes: clinicianNotes,
      });
      setReport(res.data);
      setMessage('Clinical report approved and officially signed off.');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to approve report.');
    } finally {
      setActing(false);
    }
  };

  const handleReject = async () => {
    if (!reportId) return;
    const reason = window.prompt('Please provide the clinical reason for rejecting this report draft:');
    if (!reason) return;

    setActing(true);
    setError('');
    setMessage('');
    try {
      const res = await api.post<ClinicalReport>(`/reports/${reportId}/approve`, {
        action: 'reject',
        rejection_reason: reason,
      });
      setReport(res.data);
      setMessage('Report draft marked as rejected.');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to reject report.');
    } finally {
      setActing(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-slate-400 text-xs">
        <Activity className="w-5 h-5 animate-spin mr-2 text-sky-600" />
        Loading clinical report details...
      </div>
    );
  }

  if (!report) {
    return <div className="p-8 text-center text-xs text-rose-600">Report not found.</div>;
  }

  const isApproved = report.status === 'approved';
  const canApprove = hasRole(['admin', 'radiologist']) && !isApproved;

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <DisclaimerBanner />

      {message && (
        <div className="p-3.5 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          <span>{message}</span>
        </div>
      )}

      {error && (
        <div className="p-3.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Top Controls Header */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link to="/reports" className="text-slate-400 hover:text-slate-600">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-bold text-slate-800">Chest Radiology Report</h1>
              <span className="font-mono text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">
                {report.report_uid}
              </span>
              <Badge variant={isApproved ? 'approved' : report.status === 'rejected' ? 'rejected' : 'draft'}>
                {report.status.toUpperCase()}
              </Badge>
            </div>
            <div className="text-xs text-slate-500 mt-1">
              Patient: <strong>{report.patient_name}</strong> ({report.patient_uid}) | Date:{' '}
              {new Date(report.report_date).toLocaleDateString()}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <a
            href={withAuthToken(report.pdf_url || `/api/reports/${report.id}/pdf`)}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 transition"
          >
            <Download className="w-4 h-4 text-slate-500" />
            Export PDF
          </a>

          {!isApproved && (
            <button
              onClick={handleSaveEdits}
              disabled={saving}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg text-xs font-semibold shadow-sm transition disabled:opacity-50"
            >
              <Save className="w-4 h-4" />
              {saving ? 'Saving...' : 'Save Edits'}
            </button>
          )}

          {canApprove && (
            <>
              <button
                onClick={handleApprove}
                disabled={acting}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold shadow-sm transition disabled:opacity-50"
              >
                <CheckCircle2 className="w-4 h-4" />
                Approve & Sign Off
              </button>
              <button
                onClick={handleReject}
                disabled={acting}
                className="inline-flex items-center gap-1.5 px-3 py-2 bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 rounded-lg text-xs font-semibold transition disabled:opacity-50"
              >
                <XCircle className="w-4 h-4" />
                Reject
              </button>
            </>
          )}
        </div>
      </div>

      {/* Main Report Document Sheet */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-8 space-y-6">
        <div className="border-b border-slate-200 pb-4">
          <div className="text-center font-bold text-lg text-navy-900 tracking-tight">
            MEDVISION AI CLINICAL RADIOLOGY REPORT
          </div>
          <div className="text-center text-xs text-slate-500 mt-1">
            Department of Diagnostic Imaging • Grounded Multi-Center AI Decision Support
          </div>
        </div>

        {/* Section 1 & 2: Patient & Examination */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs bg-slate-50 p-4 rounded-lg border border-slate-200">
          <div>
            <span className="font-semibold text-slate-700 block mb-1">1. PATIENT DEMOGRAPHICS</span>
            <div className="text-slate-600 leading-relaxed">{report.patient_info_section}</div>
          </div>
          <div>
            <span className="font-semibold text-slate-700 block mb-1">2. EXAMINATION DETAILS</span>
            <div className="text-slate-600 leading-relaxed">{report.examination_details_section}</div>
          </div>
        </div>

        {/* Section 3: Clinical History */}
        <div className="text-xs">
          <span className="font-semibold text-slate-700 block mb-1">3. CLINICAL HISTORY & INDICATION</span>
          <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 text-slate-700 leading-relaxed">
            {report.clinical_history_section}
          </div>
        </div>

        {/* Section 4: Findings (Editable if draft) */}
        <div className="text-xs">
          <span className="font-semibold text-slate-700 block mb-1 flex items-center justify-between">
            <span>4. RADIOGRAPHIC FINDINGS</span>
            {!isApproved && <span className="text-slate-400 text-[11px] font-normal">(Editable Draft)</span>}
          </span>
          {!isApproved ? (
            <textarea
              rows={6}
              value={findingsSection}
              onChange={(e) => setFindingsSection(e.target.value)}
              className="w-full p-3 font-mono text-xs border border-slate-300 rounded-lg outline-none focus:ring-2 focus:ring-sky-500 bg-white"
            />
          ) : (
            <div className="p-4 bg-slate-50 rounded-lg border border-slate-200 text-slate-800 whitespace-pre-line leading-relaxed">
              {report.findings_section}
            </div>
          )}
        </div>

        {/* Section 5: Impression */}
        <div className="text-xs">
          <span className="font-semibold text-slate-700 block mb-1 flex items-center justify-between">
            <span>5. IMPRESSION & SYNTHESIS</span>
            {!isApproved && <span className="text-slate-400 text-[11px] font-normal">(Editable Draft)</span>}
          </span>
          {!isApproved ? (
            <textarea
              rows={4}
              value={impressionSection}
              onChange={(e) => setImpressionSection(e.target.value)}
              className="w-full p-3 font-mono text-xs border border-slate-300 rounded-lg outline-none focus:ring-2 focus:ring-sky-500 bg-white"
            />
          ) : (
            <div className="p-4 bg-slate-50 rounded-lg border border-slate-200 text-slate-800 whitespace-pre-line leading-relaxed font-medium">
              {report.impression_section}
            </div>
          )}
        </div>

        {/* Section 6: Recommendations */}
        <div className="text-xs">
          <span className="font-semibold text-slate-700 block mb-1 flex items-center justify-between">
            <span>6. RECOMMENDATIONS FOR CLINICAL MANAGEMENT</span>
            {!isApproved && <span className="text-slate-400 text-[11px] font-normal">(Editable Draft)</span>}
          </span>
          {!isApproved ? (
            <textarea
              rows={3}
              value={recommendationsSection}
              onChange={(e) => setRecommendationsSection(e.target.value)}
              className="w-full p-3 font-mono text-xs border border-slate-300 rounded-lg outline-none focus:ring-2 focus:ring-sky-500 bg-white"
            />
          ) : (
            <div className="p-4 bg-slate-50 rounded-lg border border-slate-200 text-slate-800 whitespace-pre-line leading-relaxed">
              {report.recommendations_section}
            </div>
          )}
        </div>

        {/* Clinician Notes / Addendum */}
        <div className="text-xs pt-2 border-t border-slate-100">
          <span className="font-semibold text-slate-700 block mb-1">CLINICIAN ADDENDUM / INTERNAL NOTES</span>
          {!isApproved ? (
            <input
              type="text"
              placeholder="Add physician notes or follow-up instructions..."
              value={clinicianNotes}
              onChange={(e) => setClinicianNotes(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg outline-none focus:ring-2 focus:ring-sky-500"
            />
          ) : (
            <div className="text-slate-600">{report.clinician_notes || 'No addendum recorded.'}</div>
          )}
        </div>

        {/* Footer Provenance & Sign-off Box */}
        <div className="pt-6 border-t border-slate-200 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-xs">
          <div>
            <div className="text-slate-500">Signing Radiologist:</div>
            <div className="font-bold text-slate-800 text-sm mt-0.5">{report.reporting_radiologist}</div>
            <div className="text-[11px] text-slate-400 mt-0.5">{report.provenance_notes}</div>
          </div>
          <div className="text-right">
            <div className="text-slate-500">Report Status:</div>
            <div className="mt-0.5">
              <Badge variant={isApproved ? 'approved' : 'draft'}>{report.status.toUpperCase()}</Badge>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
