import React, { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import api, { withAuthToken } from '../services/api';
import { Examination, AIPrediction } from '../types';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { Badge } from '../components/common/Badge';
import {
  Activity,
  AlertTriangle,
  FileText,
  MessageSquare,
  Eye,
  CheckCircle2,
  Clock,
  Layers,
  Sparkles,
  ArrowRight,
  ShieldAlert,
} from 'lucide-react';

export const AnalysisResults: React.FC = () => {
  const { examinationId } = useParams<{ examinationId: string }>();
  const [exam, setExam] = useState<Examination | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [generatingReport, setGeneratingReport] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const fetchExam = () => {
    if (!examinationId) return;
    setLoading(true);
    api.get<Examination>(`/examinations/${examinationId}`)
      .then((res) => setExam(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load examination.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchExam();
  }, [examinationId]);

  const handleRunInference = async () => {
    if (!examinationId) return;
    setError('');
    setAnalyzing(true);
    try {
      const res = await api.post<Examination>(`/analysis/${examinationId}/predict`);
      setExam(res.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Inference execution failed on pretrained model.');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleGenerateReportDraft = async () => {
    if (!examinationId) return;
    setGeneratingReport(true);
    try {
      const res = await api.post('/reports/generate', {
        examination_id: parseInt(examinationId, 10),
        clinician_notes: 'Initial AI-generated radiology report draft generated from CNN outputs.',
      });
      navigate(`/reports/${res.data.id}`);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to draft clinical report.');
      setGeneratingReport(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-slate-400 text-xs">
        <Activity className="w-5 h-5 animate-spin mr-2 text-sky-600" />
        Loading examination & AI inference results...
      </div>
    );
  }

  if (!exam) {
    return (
      <div className="p-8 text-center text-xs text-rose-600">
        Examination #{examinationId} not found.
      </div>
    );
  }

  const analysis = exam.analysis_run;
  const triage = exam.triage_record;

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      {error && (
        <div className="p-3.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Header Banner */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-base font-bold text-slate-800">Chest X-Ray AI Analysis & Findings</h1>
            <span className="font-mono text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">
              {exam.examination_uid}
            </span>
          </div>
          <div className="text-xs text-slate-500 mt-1 flex flex-wrap items-center gap-4">
            <span>
              <strong>Patient:</strong>{' '}
              <Link to={`/patients/${exam.patient_id}`} className="text-sky-600 font-semibold hover:underline">
                {exam.patient_name} ({exam.patient_uid})
              </Link>
            </span>
            <span>•</span>
            <span>
              <strong>View:</strong> {exam.view_position} Chest Radiograph
            </span>
            <span>•</span>
            <span>
              <strong>Exam Date:</strong> {new Date(exam.exam_date).toLocaleDateString()}
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {!analysis && (
            <button
              onClick={handleRunInference}
              disabled={analyzing}
              className="inline-flex items-center gap-2 px-4 py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg text-xs font-semibold shadow-sm transition disabled:opacity-50"
            >
              <Activity className={`w-4 h-4 ${analyzing ? 'animate-spin' : ''}`} />
              {analyzing ? 'Computing Tensor Output...' : 'Run DenseNet-121 Inference'}
            </button>
          )}

          {analysis && (
            <>
              <button
                onClick={handleGenerateReportDraft}
                disabled={generatingReport}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold shadow-sm transition disabled:opacity-50"
              >
                <FileText className="w-4 h-4" />
                {generatingReport ? 'Drafting Report...' : 'Draft Clinical Report'}
              </button>
              <Link
                to={`/chat?examination_id=${exam.id}`}
                className="inline-flex items-center gap-1.5 px-3 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold transition"
              >
                <MessageSquare className="w-4 h-4 text-sky-600" />
                Consult Clinical AI
              </Link>
            </>
          )}
        </div>
      </div>

      {/* Dual Radiograph & Grad-CAM Image Visualization */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Original Radiograph */}
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xs font-semibold text-slate-800 uppercase tracking-wider flex items-center gap-1.5">
              <Eye className="w-4 h-4 text-slate-500" />
              Primary Chest Radiograph
            </h2>
            <span className="text-[11px] text-slate-400 font-mono">
              {exam.medical_image?.image_width}x{exam.medical_image?.image_height} px
            </span>
          </div>
          <div className="flex-1 bg-black rounded-lg overflow-hidden flex items-center justify-center min-h-[340px] max-h-[460px] border border-slate-800">
            {exam.medical_image?.image_url ? (
              <img
                src={withAuthToken(exam.medical_image.image_url)}
                alt="Original Radiograph"
                className="max-h-full max-w-full object-contain"
              />
            ) : (
              <span className="text-xs text-slate-500">Image file unavailable</span>
            )}
          </div>
          <div className="text-[11px] text-slate-500 mt-2">
            Storage Backend: <strong className="font-mono text-slate-700">{exam.medical_image?.storage_backend}</strong>
          </div>
        </div>

        {/* Grad-CAM Explainability Attention Map */}
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xs font-semibold text-slate-800 uppercase tracking-wider flex items-center gap-1.5">
              <Layers className="w-4 h-4 text-sky-600" />
              Grad-CAM Visual Attention Overlay
            </h2>
            {analysis?.gradcam_target_pathology && (
              <span className="text-[11px] font-semibold text-sky-700 bg-sky-50 px-2 py-0.5 rounded border border-sky-200">
                Target: {analysis.gradcam_target_pathology}
              </span>
            )}
          </div>
          <div className="flex-1 bg-black rounded-lg overflow-hidden flex items-center justify-center min-h-[340px] max-h-[460px] border border-slate-800 relative">
            {analysis?.gradcam_url ? (
              <img
                src={withAuthToken(analysis.gradcam_url)}
                alt="Grad-CAM Explainability Overlay"
                className="max-h-full max-w-full object-contain"
              />
            ) : (
              <div className="text-center p-6 text-xs text-slate-400">
                {analyzing
                  ? 'Calculating convolutional feature activations...'
                  : 'Run inference to generate Grad-CAM gradient attention map.'}
              </div>
            )}
          </div>
          <p className="text-[11px] text-slate-500 mt-2 leading-relaxed">
            {analysis?.gradcam_note ||
              'Grad-CAM visualizes gradient sensitivity in the final convolutional block of DenseNet-121.'}
          </p>
        </div>
      </div>

      {/* Model Predictions & Findings Table */}
      {analysis && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="p-5 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-800">
                Multi-Label Thoracic Pathologies (TorchXRayVision DenseNet-121)
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                Model: <strong className="text-slate-600">{analysis.model_name}</strong> | Latency:{' '}
                <strong className="text-slate-600">{analysis.processing_time_ms} ms</strong> | Training:{' '}
                <strong className="text-slate-600">{analysis.training_dataset}</strong>
              </p>
            </div>
            {triage && (
              <div className="flex items-center gap-2">
                <span className="text-xs text-slate-500">Suggested Triage:</span>
                <Badge
                  variant={
                    triage.final_category === 'Urgent'
                      ? 'urgent'
                      : triage.final_category === 'Priority'
                      ? 'priority'
                      : 'routine'
                  }
                >
                  {triage.final_category} Review
                </Badge>
              </div>
            )}
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-100 text-slate-500 font-medium">
                <tr>
                  <th className="py-3 px-4">Thoracic Pathology</th>
                  <th className="py-3 px-4">Confidence Bar</th>
                  <th className="py-3 px-4">Score</th>
                  <th className="py-3 px-4">Threshold Status</th>
                  <th className="py-3 px-4">Severity Indicator</th>
                  <th className="py-3 px-4">Anatomical Region</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {analysis.predictions.map((p) => {
                  const percent = Math.round(p.confidence_score * 100);
                  const isHigh = p.confidence_score >= 0.70;
                  const isMedium = p.confidence_score >= 0.50;

                  return (
                    <tr key={p.id} className="hover:bg-slate-50/80 transition">
                      <td className="py-3 px-4 font-semibold text-slate-800">{p.pathology_name}</td>
                      <td className="py-3 px-4 w-44">
                        <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                          <div
                            className={`h-2 rounded-full ${
                              isHigh ? 'bg-rose-500' : isMedium ? 'bg-amber-500' : 'bg-sky-500'
                            }`}
                            style={{ width: `${percent}%` }}
                          ></div>
                        </div>
                      </td>
                      <td className="py-3 px-4 font-mono font-semibold text-slate-700">{percent}%</td>
                      <td className="py-3 px-4">
                        {p.is_detected ? (
                          <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200 text-[11px]">
                            <CheckCircle2 className="w-3 h-3" /> Detected (≥50%)
                          </span>
                        ) : (
                          <span className="text-slate-400 text-[11px]">Below 50% Threshold</span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-slate-600">{p.severity_indicator}</td>
                      <td className="py-3 px-4 text-slate-500">{p.anatomical_region}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="p-4 bg-slate-50 border-t border-slate-100 text-xs text-slate-600">
            <strong>Overall AI Impression:</strong> {analysis.overall_summary}
          </div>
        </div>
      )}

      {/* Differential Diagnoses & Clinical Context Synthesis */}
      {analysis && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
            <h3 className="text-xs font-semibold text-slate-800 uppercase tracking-wider mb-3 flex items-center gap-1.5">
              <Sparkles className="w-4 h-4 text-sky-600" />
              Differential Diagnosis Considerations (Decision Support)
            </h3>
            <div className="space-y-3">
              {analysis.differential_diagnoses_json?.map((diff: any, idx: number) => (
                <div key={idx} className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                  <div className="font-semibold text-slate-800 flex items-center justify-between">
                    <span>{diff.condition}</span>
                    <span className="text-[11px] text-sky-700 bg-sky-100 px-2 py-0.5 rounded">
                      {diff.confidence_band}
                    </span>
                  </div>
                  <p className="text-slate-600 mt-1 leading-relaxed">{diff.clinical_rationale}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between">
            <div>
              <h3 className="text-xs font-semibold text-slate-800 uppercase tracking-wider mb-3 flex items-center gap-1.5">
                <ShieldAlert className="w-4 h-4 text-amber-600" />
                Image Quality & Preprocessing Metrics
              </h3>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                  <span className="text-slate-400 block text-[11px]">Quality Status</span>
                  <strong className="text-slate-700">
                    {analysis.image_quality_metrics_json?.quality_status || 'Acceptable'}
                  </strong>
                </div>
                <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                  <span className="text-slate-400 block text-[11px]">Sharpness Index</span>
                  <strong className="text-slate-700">
                    {analysis.image_quality_metrics_json?.sharpness_index ?? 'N/A'}
                  </strong>
                </div>
                <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                  <span className="text-slate-400 block text-[11px]">Contrast Range</span>
                  <strong className="text-slate-700">
                    {analysis.image_quality_metrics_json?.dynamic_range ?? 'N/A'}
                  </strong>
                </div>
                <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                  <span className="text-slate-400 block text-[11px]">Dimensions</span>
                  <strong className="text-slate-700">
                    {analysis.image_quality_metrics_json?.original_width}x
                    {analysis.image_quality_metrics_json?.original_height} px
                  </strong>
                </div>
              </div>
              <p className="text-[11px] text-slate-500 mt-3">
                {analysis.image_quality_metrics_json?.quality_notes}
              </p>
            </div>

            <div className="mt-5 pt-4 border-t border-slate-100 flex items-center justify-between">
              <span className="text-[11px] text-slate-400">Ready for clinical sign-off?</span>
              <button
                onClick={handleGenerateReportDraft}
                className="inline-flex items-center gap-1.5 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold shadow-sm transition"
              >
                <FileText className="w-4 h-4" />
                Proceed to Clinical Report Draft
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
