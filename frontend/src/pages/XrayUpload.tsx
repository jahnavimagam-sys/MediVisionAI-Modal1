import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import api from '../services/api';
import { Patient } from '../types';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import {
  UploadCloud,
  FileImage,
  AlertCircle,
  Activity,
  CheckCircle2,
  FileText,
  User,
} from 'lucide-react';

export const XrayUpload: React.FC = () => {
  const [searchParams] = useSearchParams();
  const presetPatientId = searchParams.get('patient_id');
  const presetExamId = searchParams.get('examination_id');

  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState<string>(presetPatientId || '');
  const [viewPosition, setViewPosition] = useState('PA');
  const [chiefComplaint, setChiefComplaint] = useState('');
  const [clinicalNotes, setClinicalNotes] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);

  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    api.get<Patient[]>('/patients')
      .then((res) => {
        setPatients(res.data);
        if (!selectedPatientId && res.data.length > 0) {
          setSelectedPatientId(res.data[0].id.toString());
        }
      })
      .catch((err) => console.error('Failed to load patients for upload form:', err));
  }, []);

  const handleFileChange = (file: File | null) => {
    setError('');
    if (!file) {
      setSelectedFile(null);
      setPreviewUrl(null);
      return;
    }

    const validExtensions = ['image/png', 'image/jpeg', 'image/jpg'];
    if (!validExtensions.includes(file.type.toLowerCase()) && !file.name.match(/\.(png|jpe?g)$/i)) {
      setError('Invalid file format. Please upload a chest X-ray in PNG, JPG, or JPEG format.');
      return;
    }

    if (file.size > 15 * 1024 * 1024) {
      setError('File size exceeds the 15 MB threshold.');
      return;
    }

    setSelectedFile(file);
    const objectUrl = URL.createObjectURL(file);
    setPreviewUrl(objectUrl);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFileChange(e.dataTransfer.files[0]);
    }
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) {
      setError('Please select or drag-and-drop a chest X-ray image.');
      return;
    }
    if (!selectedPatientId) {
      setError('Please select an associated patient record.');
      return;
    }

    setError('');
    setUploading(true);
    setUploadProgress(20);

    const formData = new FormData();
    formData.append('patient_id', selectedPatientId);
    if (presetExamId) {
      formData.append('examination_id', presetExamId);
    }
    formData.append('view_position', viewPosition);
    formData.append('chief_complaint', chiefComplaint);
    formData.append('clinical_notes', clinicalNotes);
    formData.append('file', selectedFile);

    try {
      setUploadProgress(60);
      const res = await api.post('/analysis/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setUploadProgress(100);
      const examId = res.data.id;
      // Navigate straight to analysis results page
      navigate(`/analysis/${examId}`);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to upload and validate chest X-ray.');
      setUploading(false);
      setUploadProgress(0);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <DisclaimerBanner />

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6">
        <div className="flex items-center gap-3 pb-4 border-b border-slate-100">
          <div className="w-10 h-10 rounded-xl bg-sky-50 text-sky-600 flex items-center justify-center">
            <UploadCloud className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-base font-bold text-slate-800">Chest X-Ray Ingestion & AI Pipeline</h1>
            <p className="text-xs text-slate-400">
              Upload DICOM-derived PNG/JPEG chest radiographs for DenseNet-121 analysis & Grad-CAM explainability
            </p>
          </div>
        </div>

        {error && (
          <div className="mt-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleUploadSubmit} className="space-y-6 mt-6">
          {/* Patient and Examination Configuration */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Associate Patient Record *
              </label>
              <select
                required
                value={selectedPatientId}
                onChange={(e) => setSelectedPatientId(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg outline-none focus:ring-2 focus:ring-sky-500 bg-white"
              >
                <option value="">Select a patient...</option>
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.full_name} ({p.patient_uid}) — {p.age}y / {p.gender}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Radiographic Projection View
              </label>
              <select
                value={viewPosition}
                onChange={(e) => setViewPosition(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg outline-none focus:ring-2 focus:ring-sky-500 bg-white"
              >
                <option value="PA">PA (Posteroanterior) — Standard Upright</option>
                <option value="AP">AP (Anteroposterior) — Bedside / Portable</option>
                <option value="Lateral">Lateral Projection</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Chief Complaint / Presenting Symptoms
              </label>
              <input
                type="text"
                placeholder="Productive cough, fever (38.5°C), pleuritic chest pain..."
                value={chiefComplaint}
                onChange={(e) => setChiefComplaint(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg outline-none focus:ring-2 focus:ring-sky-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Clinical Indication & Notes
              </label>
              <input
                type="text"
                placeholder="Evaluation for community-acquired pneumonia vs effusion..."
                value={clinicalNotes}
                onChange={(e) => setClinicalNotes(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg outline-none focus:ring-2 focus:ring-sky-500"
              />
            </div>
          </div>

          {/* Drag & Drop File Upload Area */}
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Chest Radiograph Image File (PNG, JPG, JPEG — Max 15MB) *
            </label>
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={handleDrop}
              className={`border-2 border-dashed rounded-xl p-6 text-center transition flex flex-col items-center justify-center ${
                selectedFile
                  ? 'border-emerald-400 bg-emerald-50/20'
                  : 'border-slate-300 hover:border-sky-500 bg-slate-50/50'
              }`}
            >
              {previewUrl ? (
                <div className="space-y-3">
                  <div className="w-48 h-48 mx-auto rounded-lg overflow-hidden border border-slate-300 shadow-sm bg-black flex items-center justify-center">
                    <img
                      src={previewUrl}
                      alt="Uploaded Radiograph Preview"
                      className="max-h-full max-w-full object-contain"
                    />
                  </div>
                  <div className="text-xs text-slate-600 font-medium">
                    {selectedFile?.name} ({(selectedFile!.size / (1024 * 1024)).toFixed(2)} MB)
                  </div>
                  <button
                    type="button"
                    onClick={() => handleFileChange(null)}
                    className="text-xs text-rose-600 hover:underline"
                  >
                    Change Image
                  </button>
                </div>
              ) : (
                <>
                  <div className="w-12 h-12 rounded-xl bg-sky-50 text-sky-600 flex items-center justify-center mb-3">
                    <FileImage className="w-6 h-6" />
                  </div>
                  <div className="text-xs font-semibold text-slate-700">
                    Drag and drop your chest X-ray image here, or{' '}
                    <label className="text-sky-600 hover:underline cursor-pointer">
                      browse files
                      <input
                        type="file"
                        accept="image/png,image/jpeg,image/jpg"
                        className="hidden"
                        onChange={(e) => {
                          if (e.target.files && e.target.files.length > 0) {
                            handleFileChange(e.target.files[0]);
                          }
                        }}
                      />
                    </label>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-1">
                    Supports high-resolution standard chest radiographs (PA or AP view)
                  </p>
                </>
              )}
            </div>
          </div>

          {/* Progress Bar when uploading */}
          {uploading && (
            <div className="space-y-1.5">
              <div className="flex justify-between text-xs text-slate-600">
                <span>Uploading & preprocessing image...</span>
                <span>{uploadProgress}%</span>
              </div>
              <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                <div
                  className="bg-sky-600 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                ></div>
              </div>
            </div>
          )}

          <div className="pt-4 border-t border-slate-100 flex items-center justify-between">
            <span className="text-[11px] text-slate-400">
              * Verification will occur via TorchXRayVision DenseNet-121 with Grad-CAM mapping.
            </span>
            <button
              type="submit"
              disabled={uploading || !selectedFile || !selectedPatientId}
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-sky-600 hover:bg-sky-700 text-white rounded-lg text-xs font-semibold shadow-md shadow-sky-600/20 disabled:opacity-50 transition"
            >
              {uploading ? (
                <>
                  <Activity className="w-4 h-4 animate-spin" />
                  Processing Radiograph...
                </>
              ) : (
                <>
                  <Activity className="w-4 h-4" />
                  Upload & Proceed to AI Inference
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
