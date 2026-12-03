import React, { useEffect, useState } from 'react';
import api from '../services/api';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import {
  BarChart3,
  Activity,
  PieChart as PieIcon,
  CheckCircle,
  FileText,
  Clock,
  TrendingUp,
  Cpu,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
} from 'recharts';

export const Analytics: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/analytics/dashboard')
      .then((res) => setData(res.data))
      .catch((err) => console.error('Failed to load analytics:', err))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-slate-400 text-xs">
        <Activity className="w-5 h-5 animate-spin mr-2 text-sky-600" />
        Loading system analytics & ML performance indicators...
      </div>
    );
  }

  const cards = data?.summary_cards || {};
  const triageDist = data?.triage_distribution || [];
  const detections = data?.pathology_detections || [];
  const avgScores = data?.average_confidence_scores || [];
  const system = data?.system_status || {};

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      {/* Header */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-base font-bold text-slate-800 flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-sky-600" />
            Radiology Intelligence Analytics & System Metrics
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Aggregated pathology distributions, model confidence bands, and clinical throughput
          </p>
        </div>

        <div className="flex items-center gap-2 text-xs font-mono bg-slate-50 px-3 py-1.5 rounded-lg border border-slate-200 text-slate-600">
          <Cpu className="w-4 h-4 text-sky-600" />
          <span>{system.ai_engine}</span>
        </div>
      </div>

      {/* Top 4 Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <span className="text-xs text-slate-500 uppercase tracking-wider font-semibold">Total Radiographs</span>
          <div className="text-2xl font-bold text-slate-800 mt-1">{cards.total_examinations ?? 0}</div>
          <span className="text-[11px] text-slate-400">Processed in database</span>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <span className="text-xs text-slate-500 uppercase tracking-wider font-semibold">AI Analyses Executed</span>
          <div className="text-2xl font-bold text-sky-600 mt-1">{cards.total_analyzed ?? 0}</div>
          <span className="text-[11px] text-slate-400">DenseNet-121 inference runs</span>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <span className="text-xs text-slate-500 uppercase tracking-wider font-semibold">Approved Clinical Reports</span>
          <div className="text-2xl font-bold text-emerald-600 mt-1">{cards.approved_reports ?? 0}</div>
          <span className="text-[11px] text-slate-400">Signed off by radiologists</span>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <span className="text-xs text-slate-500 uppercase tracking-wider font-semibold">Pending Draft Reviews</span>
          <div className="text-2xl font-bold text-amber-600 mt-1">{cards.pending_reports ?? 0}</div>
          <span className="text-[11px] text-slate-400">In draft state</span>
        </div>
      </div>

      {/* Two Main Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Detection Frequencies */}
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-800 mb-1">
            Pathology Detection Frequency (Score ≥ 50%)
          </h2>
          <p className="text-xs text-slate-400 mb-4">Total detected occurrences across all examined radiographs</p>
          <div className="h-64">
            {detections.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={detections} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                  <XAxis dataKey="pathology" tick={{ fontSize: 10 }} interval={0} angle={-20} textAnchor="end" />
                  <YAxis tick={{ fontSize: 10 }} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#0F294A', color: '#fff', borderRadius: '8px', fontSize: '11px' }}
                  />
                  <Bar dataKey="detections" fill="#0EA5E9" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                No pathology detections above 50% recorded yet.
              </div>
            )}
          </div>
        </div>

        {/* Average Model Output Scores */}
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-800 mb-1">
            Average Model Confidence Score by Pathology (%)
          </h2>
          <p className="text-xs text-slate-400 mb-4">Cross-cohort mean output probabilities from DenseNet-121</p>
          <div className="h-64">
            {avgScores.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={avgScores} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                  <XAxis dataKey="pathology" tick={{ fontSize: 10 }} interval={0} angle={-20} textAnchor="end" />
                  <YAxis tick={{ fontSize: 10 }} unit="%" domain={[0, 100]} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#0F294A', color: '#fff', borderRadius: '8px', fontSize: '11px' }}
                  />
                  <Bar dataKey="avg_confidence" fill="#10B981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                No model scoring records available yet.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
