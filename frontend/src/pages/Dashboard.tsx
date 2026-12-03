import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../services/api';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { Badge } from '../components/common/Badge';
import {
  Users,
  Activity,
  FileCheck,
  AlertOctagon,
  TrendingUp,
  Clock,
  ArrowRight,
  ShieldCheck,
  CheckCircle2,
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
} from 'recharts';

export const Dashboard: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/analytics/dashboard')
      .then((res) => setData(res.data))
      .catch((err) => console.error('Failed to load dashboard data:', err))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-slate-400 text-sm">
        <Activity className="w-5 h-5 animate-spin mr-2 text-sky-600" />
        Loading clinical dashboard analytics...
      </div>
    );
  }

  const cards = data?.summary_cards || {};
  const triageDist = data?.triage_distribution || [];
  const pathologyDetections = data?.pathology_detections || [];
  const recent = data?.recent_activity || [];

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <DisclaimerBanner />

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
          <div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">Registered Patients</div>
            <div className="text-2xl font-bold text-slate-800 mt-1">{cards.total_patients ?? 0}</div>
            <div className="text-[11px] text-slate-400 mt-0.5">Synthetic & clinical cohort</div>
          </div>
          <div className="w-11 h-11 rounded-xl bg-sky-50 text-sky-600 flex items-center justify-center">
            <Users className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
          <div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">Scans Analyzed</div>
            <div className="text-2xl font-bold text-slate-800 mt-1">{cards.total_analyzed ?? 0}</div>
            <div className="text-[11px] text-emerald-600 font-medium mt-0.5">DenseNet-121 Evaluated</div>
          </div>
          <div className="w-11 h-11 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
            <Activity className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
          <div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">Pending Reviews</div>
            <div className="text-2xl font-bold text-amber-600 mt-1">{cards.pending_reports ?? 0}</div>
            <div className="text-[11px] text-slate-400 mt-0.5">Awaiting radiologist sign-off</div>
          </div>
          <div className="w-11 h-11 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
            <FileCheck className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
          <div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">Urgent Triage Flags</div>
            <div className="text-2xl font-bold text-rose-600 mt-1">{cards.triage_urgent ?? 0}</div>
            <div className="text-[11px] text-rose-500 font-medium mt-0.5">Priority review queue</div>
          </div>
          <div className="w-11 h-11 rounded-xl bg-rose-50 text-rose-600 flex items-center justify-center">
            <AlertOctagon className="w-5 h-5" />
          </div>
        </div>
      </div>

      {/* Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Thoracic Pathology Detections Chart */}
        <div className="lg:col-span-2 bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-semibold text-slate-800">Above-Threshold Thoracic Detections</h2>
              <p className="text-xs text-slate-400">Total detected occurrences with CNN confidence score ≥ 50%</p>
            </div>
            <Link to="/analytics" className="text-xs font-medium text-sky-600 hover:underline flex items-center gap-1">
              View Analytics <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="h-64">
            {pathologyDetections.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={pathologyDetections} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                  <XAxis dataKey="pathology" tick={{ fontSize: 10 }} interval={0} angle={-25} textAnchor="end" />
                  <YAxis tick={{ fontSize: 10 }} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#0F294A', color: '#fff', borderRadius: '8px', fontSize: '11px' }}
                  />
                  <Bar dataKey="detections" fill="#0284C7" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                No pathology detections above 50% recorded yet. Run a chest X-ray analysis to populate.
              </div>
            )}
          </div>
        </div>

        {/* Triage Distribution Chart */}
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col">
          <h2 className="text-sm font-semibold text-slate-800 mb-1">Triage Suggestions Distribution</h2>
          <p className="text-xs text-slate-400 mb-4">Automated decision-support classification breakdown</p>
          <div className="h-48 flex-1 flex items-center justify-center">
            {triageDist.some((t: any) => t.count > 0) ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={triageDist}
                    dataKey="count"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={45}
                    outerRadius={75}
                    paddingAngle={4}
                  >
                    {triageDist.map((entry: any, index: number) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ backgroundColor: '#0F294A', color: '#fff', borderRadius: '8px', fontSize: '11px' }}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="text-xs text-slate-400 text-center">No examinations triaged yet.</div>
            )}
          </div>
          <div className="flex justify-around pt-2 border-t border-slate-100 text-xs">
            {triageDist.map((t: any) => (
              <div key={t.name} className="text-center">
                <span className="inline-block w-2.5 h-2.5 rounded-full mr-1.5" style={{ backgroundColor: t.color }}></span>
                <span className="text-slate-600 font-medium">{t.name}:</span>{' '}
                <strong className="text-slate-800">{t.count}</strong>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Examinations / Activity Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-slate-800">Recent AI Analyses</h2>
            <p className="text-xs text-slate-400">Latest chest X-ray inference runs and model scores</p>
          </div>
          <Link
            to="/upload"
            className="text-xs font-semibold px-3 py-1.5 bg-sky-50 text-sky-700 hover:bg-sky-100 rounded-lg transition"
          >
            Upload New Scan
          </Link>
        </div>

        {recent.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-100 text-slate-500 font-medium">
                <tr>
                  <th className="py-3 px-4">Patient</th>
                  <th className="py-3 px-4">Model Architecture</th>
                  <th className="py-3 px-4">Max Abnormality Score</th>
                  <th className="py-3 px-4">Processing Time</th>
                  <th className="py-3 px-4">Date / Time</th>
                  <th className="py-3 px-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {recent.map((item: any) => (
                  <tr key={item.id} className="hover:bg-slate-50/80 transition">
                    <td className="py-3 px-4">
                      <div className="font-semibold text-slate-800">{item.patient_name}</div>
                      <div className="text-[11px] text-slate-400 font-mono">{item.patient_uid}</div>
                    </td>
                    <td className="py-3 px-4 text-slate-600">
                      <span className="font-mono text-[11px] bg-slate-100 px-2 py-0.5 rounded border border-slate-200">
                        {item.model_name}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`font-semibold ${
                          item.max_score >= 50.0 ? 'text-rose-600' : 'text-emerald-600'
                        }`}
                      >
                        {item.max_score}%
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-500">{item.processing_time_ms} ms</td>
                    <td className="py-3 px-4 text-slate-500">
                      {new Date(item.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <Link
                        to={`/analysis/${item.examination_id}`}
                        className="text-sky-600 hover:text-sky-800 font-medium inline-flex items-center gap-1"
                      >
                        View Results <ArrowRight className="w-3 h-3" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-8 text-center text-xs text-slate-400">
            No examinations have been analyzed yet. Click <strong>Upload New Scan</strong> to run your first chest X-ray inference.
          </div>
        )}
      </div>
    </div>
  );
};
