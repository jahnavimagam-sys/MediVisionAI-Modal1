import React, { useEffect, useState } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import api, { withAuthToken } from '../services/api';
import { Examination, ComparisonResponse, Patient } from '../types';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import {
  GitCompare,
  ArrowRight,
  TrendingUp,
  TrendingDown,
  Minus,
  Activity,
  AlertTriangle,
  Calendar,
  CheckCircle2,
} from 'lucide-react';

export const Comparison: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialPatientId = searchParams.get('patient_id');

  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState<string>(initialPatientId || '');
  const [examinations, setExaminations] = useState<Examination[]>([]);
  const [prevExamId, setPrevExamId] = useState<string>('');
  const [currExamId, setCurrExamId] = useState<string>('');

  const [comparison, setComparison] = useState<ComparisonResponse | null>(null);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api.get<Patient[]>('/patients')
      .then((res) => {
        setPatients(res.data);
        if (!selectedPatientId && res.data.length > 0) {
          setSelectedPatientId(res.data[0].id.toString());
        }
      })
      .catch((err) => console.error('Failed to load patients for comparison:', err));
  }, []);

  useEffect(() => {
    if (!selectedPatientId) return;
    setComparison(null);
    api.get<Examination[]>(`/comparison/${selectedPatientId}`)
      .then((res) => {
        setExaminations(res.data);
        if (res.data.length >= 2) {
          // Default previous to older, current to newer
          setPrevExamId(res.data[1].id.toString());
          setCurrExamId(res.data[0].id.toString());
        } else if (res.data.length === 1) {
          setPrevExamId(res.data[0].id.toString());
          setCurrExamId(res.data[0].id.toString());
        } else {
          setPrevExamId('');
          setCurrExamId('');
        }
      })
      .catch((err) => console.error('Failed to load patient examinations:', err));
  }, [selectedPatientId]);

  const handleRunComparison = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPatientId || !prevExamId || !currExamId) {
      setError('Please select both a baseline and a follow-up examination to compare.');
      return;
    }
    if (prevExamId === currExamId) {
      setError('Baseline and follow-up examinations must be distinct visits.');
      return;
    }

    setError('');
    setComparing(true);
    try {
      const res = await api.post<ComparisonResponse>('/comparison', {
        patient_id: parseInt(selectedPatientId, 10),
        previous_examination_id: parseInt(prevExamId, 10),
        current_examination_id: parseInt(currExamId, 10),
      });
      setComparison(res.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Comparison calculation failed.');
    } finally {
      setComparing(false);
    }
  };

  return (
    <div className="space-y-6">
      <DisclaimerBanner text="LONGITUDINAL OBSERVATIONS ONLY: Model score shifts represent algorithmic probability variations and do NOT establish biological progression or cure without radiologist side-by-side reading." />

      {/* Selector Card */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
        <div className="flex items-center gap-3 pb-4 border-b border-slate-100">
          <div className="w-10 h-10 rounded-xl bg-sky-50 text-sky-600 flex items-center justify-center">
            <GitCompare className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-base font-bold text-slate-800">Longitudinal Chest Radiograph Comparison</h1>
            <p className="text-xs text-slate-400">
              Side-by-side visual evaluation & AI prediction delta tracking across patient visits
            </p>
          </div>
        </div>

        {error && (
          <div className="mt-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleRunComparison} className="grid grid-cols-1 md:grid-cols-4 gap-4 mt-5">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Select Patient</label>
            <select
              value={selectedPatientId}
              onChange={(e) => setSelectedPatientId(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg outline-none bg-white"
            >
              {patients.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.full_name} ({p.patient_uid})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Baseline (Prior) Scan</label>
            <select
              value={prevExamId}
              onChange={(e) => setPrevExamId(e.target.value)}
              disabled={examinations.length < 2}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg outline-none bg-white disabled:opacity-50"
            >
              {examinations.map((ex) => (
                <option key={ex.id} value={ex.id}>
                  {ex.examination_uid} ({new Date(ex.exam_date).toLocaleDateString()})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Current (Follow-Up) Scan</label>
            <select
              value={currExamId}
              onChange={(e) => setCurrExamId(e.target.value)}
              disabled={examinations.length < 2}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg outline-none bg-white disabled:opacity-50"
            >
              {examinations.map((ex) => (
                <option key={ex.id} value={ex.id}>
                  {ex.examination_uid} ({new Date(ex.exam_date).toLocaleDateString()})
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-end">
            <button
              type="submit"
              disabled={comparing || examinations.length < 2}
              className="w-full py-2 px-4 bg-sky-600 hover:bg-sky-700 text-white rounded-lg text-xs font-semibold shadow-sm transition disabled:opacity-50 flex items-center justify-center gap-1.5"
            >
              <GitCompare className="w-4 h-4" />
              {comparing ? 'Analyzing Deltas...' : 'Compare Scans'}
            </button>
          </div>
        </form>

        {examinations.length < 2 && (
          <div className="mt-3 text-xs text-amber-600 bg-amber-50 p-2.5 rounded-lg border border-amber-200">
            This patient has only {examinations.length} analyzed scan recorded. At least 2 analyzed scans are required to compute longitudinal deltas.
          </div>
        )}
      </div>

      {/* Comparison Results */}
      {comparison && (
        <div className="space-y-6">
          {/* Side-by-Side Images */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Prior Scan */}
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                  Baseline (Prior) Examination
                </span>
                <span className="text-xs text-slate-500 font-mono">
                  {new Date(comparison.previous_examination.exam_date).toLocaleDateString()}
                </span>
              </div>
              <div className="text-[11px] text-slate-400 font-mono mb-3">
                {comparison.previous_examination.examination_uid} ({comparison.previous_examination.view_position})
              </div>
              <div className="bg-black rounded-lg overflow-hidden h-72 flex items-center justify-center border border-slate-800">
                <img
                  src={withAuthToken(comparison.previous_examination.medical_image?.image_url)}
                  alt="Prior Scan"
                  className="max-h-full max-w-full object-contain"
                />
              </div>
            </div>

            {/* Current Scan */}
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                  Follow-Up (Current) Examination
                </span>
                <span className="text-xs text-slate-500 font-mono">
                  {new Date(comparison.current_examination.exam_date).toLocaleDateString()}
                </span>
              </div>
              <div className="text-[11px] text-slate-400 font-mono mb-3">
                {comparison.current_examination.examination_uid} ({comparison.current_examination.view_position})
              </div>
              <div className="bg-black rounded-lg overflow-hidden h-72 flex items-center justify-center border border-slate-800">
                <img
                  src={withAuthToken(comparison.current_examination.medical_image?.image_url)}
                  alt="Current Scan"
                  className="max-h-full max-w-full object-contain"
                />
              </div>
            </div>
          </div>

          {/* AI Prediction Deltas Table */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="p-5 border-b border-slate-100">
              <h2 className="text-sm font-semibold text-slate-800">
                Thoracic Pathology Confidence Shifts (DenseNet-121)
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                Calculated delta = Current Model Score (%) - Prior Model Score (%)
              </p>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 border-b border-slate-100 text-slate-500 font-medium">
                  <tr>
                    <th className="py-3 px-4">Thoracic Pathology</th>
                    <th className="py-3 px-4">Prior Score</th>
                    <th className="py-3 px-4">Current Score</th>
                    <th className="py-3 px-4">Score Delta</th>
                    <th className="py-3 px-4">Observed Trajectory</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {comparison.finding_deltas.map((d) => {
                    const deltaPercent = (d.delta * 100).toFixed(1);
                    const isPositive = d.delta > 0;
                    const isNegative = d.delta < 0;

                    return (
                      <tr key={d.pathology_name} className="hover:bg-slate-50/80 transition">
                        <td className="py-3 px-4 font-semibold text-slate-800">{d.pathology_name}</td>
                        <td className="py-3 px-4 font-mono text-slate-600">
                          {(d.previous_confidence * 100).toFixed(1)}%
                        </td>
                        <td className="py-3 px-4 font-mono text-slate-600">
                          {(d.current_confidence * 100).toFixed(1)}%
                        </td>
                        <td className="py-3 px-4 font-mono font-semibold">
                          <span
                            className={
                              isPositive && d.delta >= 0.1
                                ? 'text-rose-600'
                                : isNegative && d.delta <= -0.1
                                ? 'text-emerald-600'
                                : 'text-slate-600'
                            }
                          >
                            {isPositive ? `+${deltaPercent}%` : `${deltaPercent}%`}
                          </span>
                        </td>
                        <td className="py-3 px-4">
                          <span
                            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium ${
                              d.trend_label.includes('Increased') || d.trend_label.includes('Newly')
                                ? 'bg-rose-50 text-rose-700 border border-rose-200'
                                : d.trend_label.includes('Decreased') || d.trend_label.includes('Resolved')
                                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                : 'bg-slate-100 text-slate-700'
                            }`}
                          >
                            {isPositive ? (
                              <TrendingUp className="w-3 h-3" />
                            ) : isNegative ? (
                              <TrendingDown className="w-3 h-3" />
                            ) : (
                              <Minus className="w-3 h-3" />
                            )}
                            {d.trend_label}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <div className="p-4 bg-slate-50 border-t border-slate-100 text-xs text-slate-700 leading-relaxed">
              <strong>Comparison Synthesis:</strong> {comparison.comparison_summary}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
