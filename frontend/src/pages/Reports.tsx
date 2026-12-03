import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api, { withAuthToken } from '../services/api';
import { ClinicalReport } from '../types';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { Badge } from '../components/common/Badge';
import {
  FileText,
  Search,
  Filter,
  Download,
  ArrowRight,
  Activity,
  CheckCircle2,
  Clock,
  AlertCircle,
} from 'lucide-react';

export const Reports: React.FC = () => {
  const [reports, setReports] = useState<ClinicalReport[]>([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  const fetchReports = () => {
    setLoading(true);
    const params: any = {};
    if (statusFilter) params.status = statusFilter;

    api.get<ClinicalReport[]>('/reports', { params })
      .then((res) => setReports(res.data))
      .catch((err) => console.error('Failed to load reports:', err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchReports();
  }, [statusFilter]);

  const filteredReports = reports.filter((r) => {
    if (!search.trim()) return true;
    const term = search.toLowerCase();
    return (
      r.report_uid.toLowerCase().includes(term) ||
      (r.patient_name && r.patient_name.toLowerCase().includes(term)) ||
      (r.patient_uid && r.patient_uid.toLowerCase().includes(term))
    );
  });

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-base font-bold text-slate-800 flex items-center gap-2">
            <FileText className="w-5 h-5 text-sky-600" />
            Clinical Radiology Reports Registry
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Review, edit, sign off, and export structured AI draft and radiologist-verified reports
          </p>
        </div>

        <Link
          to="/upload"
          className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg text-xs font-semibold shadow-sm transition"
        >
          Generate New Report
        </Link>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col sm:flex-row items-center gap-3">
        <div className="flex-1 relative w-full">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            placeholder="Search by Report UID, patient name, or patient ID..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-4 py-2 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-sky-500 outline-none"
          />
        </div>

        <div className="flex items-center gap-2 w-full sm:w-auto">
          <Filter className="w-4 h-4 text-slate-400" />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 text-xs border border-slate-300 rounded-lg outline-none bg-white text-slate-700"
          >
            <option value="">All Statuses</option>
            <option value="draft">Preliminary AI Draft</option>
            <option value="approved">Approved / Signed-Off</option>
            <option value="rejected">Rejected</option>
          </select>
        </div>
      </div>

      {/* Reports Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-xs text-slate-400 flex items-center justify-center gap-2">
            <Activity className="w-4 h-4 animate-spin text-sky-600" />
            Loading clinical reports...
          </div>
        ) : filteredReports.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-100 text-slate-500 font-medium">
                <tr>
                  <th className="py-3 px-4">Report UID</th>
                  <th className="py-3 px-4">Patient</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Draft Engine</th>
                  <th className="py-3 px-4">Signing Radiologist</th>
                  <th className="py-3 px-4">Date</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredReports.map((report) => (
                  <tr key={report.id} className="hover:bg-slate-50/80 transition">
                    <td className="py-3 px-4 font-mono font-medium text-sky-700">{report.report_uid}</td>
                    <td className="py-3 px-4">
                      <div className="font-semibold text-slate-800">{report.patient_name}</div>
                      <div className="text-[11px] text-slate-400 font-mono">{report.patient_uid}</div>
                    </td>
                    <td className="py-3 px-4">
                      <Badge variant={report.status === 'approved' ? 'approved' : report.status === 'rejected' ? 'rejected' : 'draft'}>
                        {report.status.toUpperCase()}
                      </Badge>
                    </td>
                    <td className="py-3 px-4 text-slate-600">
                      <span className="font-mono text-[11px] bg-slate-100 px-2 py-0.5 rounded border border-slate-200">
                        {report.llm_provider}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-600">{report.reporting_radiologist}</td>
                    <td className="py-3 px-4 text-slate-500">
                      {new Date(report.report_date).toLocaleDateString()}
                    </td>
                    <td className="py-3 px-4 text-right space-x-2">
                      <a
                        href={withAuthToken(report.pdf_url || `/api/reports/${report.id}/pdf`)}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 px-2.5 py-1 text-slate-600 hover:text-sky-700 bg-slate-50 hover:bg-slate-100 border border-slate-200 rounded font-medium transition"
                      >
                        <Download className="w-3.5 h-3.5" /> PDF
                      </a>
                      <Link
                        to={`/reports/${report.id}`}
                        className="text-sky-600 hover:text-sky-800 font-medium inline-flex items-center gap-1"
                      >
                        Open <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-8 text-center text-xs text-slate-400">
            No clinical reports found. Perform a chest X-ray analysis to generate structured report drafts.
          </div>
        )}
      </div>
    </div>
  );
};
