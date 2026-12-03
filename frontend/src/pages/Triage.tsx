import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import { TriageRecord, TriageRule } from '../types';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { Badge } from '../components/common/Badge';
import {
  AlertOctagon,
  CheckCircle2,
  Filter,
  ArrowRight,
  ShieldCheck,
  Settings,
  X,
  Activity,
  AlertCircle,
} from 'lucide-react';

export const Triage: React.FC = () => {
  const { hasRole } = useAuth();
  const [records, setRecords] = useState<TriageRecord[]>([]);
  const [rules, setRules] = useState<TriageRule[]>([]);
  const [categoryFilter, setCategoryFilter] = useState('');
  const [loading, setLoading] = useState(true);

  // Review Modal State
  const [selectedRecord, setSelectedRecord] = useState<TriageRecord | null>(null);
  const [reviewAction, setReviewAction] = useState<'confirm' | 'override'>('confirm');
  const [overrideCategory, setOverrideCategory] = useState<'Routine' | 'Priority' | 'Urgent'>('Priority');
  const [overrideReason, setOverrideReason] = useState('');
  const [submittingReview, setSubmittingReview] = useState(false);
  const [reviewError, setReviewError] = useState('');

  // Rules Editor Modal
  const [showRulesModal, setShowRulesModal] = useState(false);

  const fetchTriageData = () => {
    setLoading(true);
    const params: any = {};
    if (categoryFilter) params.category = categoryFilter;

    Promise.all([
      api.get<TriageRecord[]>('/triage', { params }),
      api.get<TriageRule[]>('/triage/rules'),
    ])
      .then(([tRes, rRes]) => {
        setRecords(tRes.data);
        setRules(rRes.data);
      })
      .catch((err) => console.error('Failed to load triage data:', err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchTriageData();
  }, [categoryFilter]);

  const handleReviewSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedRecord) return;
    setReviewError('');
    setSubmittingReview(true);

    try {
      await api.post(`/triage/${selectedRecord.id}/review`, {
        action: reviewAction,
        final_category: reviewAction === 'override' ? overrideCategory : undefined,
        override_reason: overrideReason,
      });
      setSelectedRecord(null);
      setOverrideReason('');
      fetchTriageData();
    } catch (err: any) {
      setReviewError(err.response?.data?.detail || 'Failed to submit triage review.');
    } finally {
      setSubmittingReview(false);
    }
  };

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      {/* Header */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-base font-bold text-slate-800 flex items-center gap-2">
            <AlertOctagon className="w-5 h-5 text-rose-600" />
            Automated Clinical Triage Queue
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Rule-based triage classification grounded in multi-label thoracic CNN predictions
          </p>
        </div>

        <div className="flex items-center gap-2">
          {hasRole(['admin']) && (
            <button
              onClick={() => setShowRulesModal(true)}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold transition"
            >
              <Settings className="w-4 h-4 text-slate-500" />
              Configure Triage Rules
            </button>
          )}
        </div>
      </div>

      {/* Filter Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-slate-400" />
          <span className="text-xs font-semibold text-slate-600">Category Filter:</span>
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="px-3 py-1.5 text-xs border border-slate-300 rounded-lg outline-none bg-white text-slate-700"
          >
            <option value="">All Triage Categories</option>
            <option value="Urgent">Urgent Review</option>
            <option value="Priority">Priority Review</option>
            <option value="Routine">Routine Review</option>
          </select>
        </div>

        <div className="text-xs text-slate-500">
          Showing <strong>{records.length}</strong> triage records
        </div>
      </div>

      {/* Triage Queue Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-xs text-slate-400 flex items-center justify-center gap-2">
            <Activity className="w-4 h-4 animate-spin text-sky-600" />
            Loading triage queue...
          </div>
        ) : records.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-100 text-slate-500 font-medium">
                <tr>
                  <th className="py-3 px-4">Triage Priority</th>
                  <th className="py-3 px-4">Patient</th>
                  <th className="py-3 px-4">Examination</th>
                  <th className="py-3 px-4">Triggered Rationale</th>
                  <th className="py-3 px-4">Clinician Verification</th>
                  <th className="py-3 px-4">Date</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {records.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50/80 transition">
                    <td className="py-3 px-4">
                      <Badge
                        variant={
                          r.final_category === 'Urgent'
                            ? 'urgent'
                            : r.final_category === 'Priority'
                            ? 'priority'
                            : 'routine'
                        }
                      >
                        {r.final_category} Review
                      </Badge>
                      <div className="text-[10px] text-slate-400 mt-0.5">Priority score: {r.priority_score}</div>
                    </td>
                    <td className="py-3 px-4">
                      <div className="font-semibold text-slate-800">{r.patient_name}</div>
                      <div className="text-[11px] text-slate-400 font-mono">{r.patient_uid}</div>
                    </td>
                    <td className="py-3 px-4 font-mono font-medium text-sky-700">
                      <Link to={`/analysis/${r.examination_id}`} className="hover:underline">
                        {r.examination_uid}
                      </Link>
                    </td>
                    <td className="py-3 px-4 max-w-xs text-slate-600">
                      <div className="line-clamp-2">{r.reasons_json?.join('; ') || 'Standard baseline triage'}</div>
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`inline-block px-2 py-0.5 rounded text-[11px] font-medium ${
                          r.human_review_status === 'confirmed'
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                            : r.human_review_status === 'overridden'
                            ? 'bg-amber-50 text-amber-700 border border-amber-200'
                            : 'bg-slate-100 text-slate-600'
                        }`}
                      >
                        {r.human_review_status.toUpperCase()}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-500">
                      {new Date(r.created_at).toLocaleDateString()}
                    </td>
                    <td className="py-3 px-4 text-right space-x-2">
                      {hasRole(['admin', 'radiologist']) && (
                        <button
                          onClick={() => {
                            setSelectedRecord(r);
                            setReviewAction('confirm');
                            setOverrideCategory(r.suggested_category);
                          }}
                          className="px-2.5 py-1 text-sky-600 hover:text-sky-700 bg-sky-50 rounded font-semibold transition"
                        >
                          Review / Override
                        </button>
                      )}
                      <Link
                        to={`/analysis/${r.examination_id}`}
                        className="text-slate-600 hover:text-slate-900 font-medium inline-flex items-center gap-1"
                      >
                        View Scan <ArrowRight className="w-3 h-3" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-8 text-center text-xs text-slate-400">
            No examinations currently match the triage criteria.
          </div>
        )}
      </div>

      {/* Review / Override Modal */}
      {selectedRecord && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl border border-slate-100">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h2 className="text-sm font-bold text-slate-800">Review Clinical Triage Suggestion</h2>
              <button onClick={() => setSelectedRecord(null)} className="text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            {reviewError && (
              <div className="mt-3 p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
                <AlertCircle className="w-4 h-4 flex-shrink-0" />
                <span>{reviewError}</span>
              </div>
            )}

            <form onSubmit={handleReviewSubmit} className="space-y-4 mt-4">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                <div>
                  AI Suggested Category:{' '}
                  <Badge variant={selectedRecord.suggested_category.toLowerCase() as any}>
                    {selectedRecord.suggested_category}
                  </Badge>
                </div>
                <div className="text-slate-500 mt-1">
                  Reasons: {selectedRecord.reasons_json?.join('; ')}
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Clinician Decision</label>
                <div className="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => setReviewAction('confirm')}
                    className={`py-2 px-3 rounded-lg text-xs font-semibold border transition ${
                      reviewAction === 'confirm'
                        ? 'bg-sky-50 text-sky-700 border-sky-300'
                        : 'border-slate-200 text-slate-600'
                    }`}
                  >
                    Confirm Suggested
                  </button>
                  <button
                    type="button"
                    onClick={() => setReviewAction('override')}
                    className={`py-2 px-3 rounded-lg text-xs font-semibold border transition ${
                      reviewAction === 'override'
                        ? 'bg-amber-50 text-amber-700 border-amber-300'
                        : 'border-slate-200 text-slate-600'
                    }`}
                  >
                    Override Category
                  </button>
                </div>
              </div>

              {reviewAction === 'override' && (
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    New Triage Classification *
                  </label>
                  <select
                    value={overrideCategory}
                    onChange={(e: any) => setOverrideCategory(e.target.value)}
                    className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg outline-none bg-white"
                  >
                    <option value="Urgent">Urgent Review</option>
                    <option value="Priority">Priority Review</option>
                    <option value="Routine">Routine Review</option>
                  </select>
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Clinical Rationale / Override Reason
                </label>
                <textarea
                  rows={2}
                  placeholder="e.g., Bedside physical exam reveals severe respiratory distress..."
                  value={overrideReason}
                  onChange={(e) => setOverrideReason(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg outline-none focus:ring-2 focus:ring-sky-500"
                />
              </div>

              <div className="pt-3 border-t border-slate-100 flex items-center justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setSelectedRecord(null)}
                  className="px-3 py-1.5 text-xs text-slate-600 hover:bg-slate-100 rounded-lg"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submittingReview}
                  className="px-4 py-1.5 text-xs font-semibold bg-sky-600 hover:bg-sky-700 text-white rounded-lg shadow-sm transition disabled:opacity-50"
                >
                  {submittingReview ? 'Submitting...' : 'Save Decision'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Rules Config Modal */}
      {showRulesModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full p-6 shadow-2xl border border-slate-100 max-h-[85vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h2 className="text-sm font-bold text-slate-800">Configured Triage Rules</h2>
              <button onClick={() => setShowRulesModal(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="divide-y divide-slate-100 mt-4 text-xs">
              {rules.map((rule) => (
                <div key={rule.id} className="py-3 flex items-center justify-between">
                  <div>
                    <div className="font-semibold text-slate-800">{rule.name}</div>
                    <div className="text-slate-500 text-[11px] mt-0.5">{rule.description}</div>
                    <div className="text-slate-400 text-[10px] mt-1">
                      Pathology: <strong>{rule.pathology_name}</strong> | Min Score:{' '}
                      <strong>{Math.round(rule.min_confidence * 100)}%</strong> | Priority Weight:{' '}
                      <strong>{rule.priority_weight}</strong>
                    </div>
                  </div>
                  <div>
                    <Badge variant={rule.triage_category.toLowerCase() as any}>
                      {rule.triage_category}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
