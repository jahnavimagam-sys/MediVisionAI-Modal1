import React, { useEffect, useState } from 'react';
import api from '../services/api';
import { User, AuditLog } from '../types';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { Badge } from '../components/common/Badge';
import {
  ShieldCheck,
  Users,
  History,
  Activity,
  Cpu,
  CheckCircle2,
  XCircle,
  Search,
} from 'lucide-react';

export const Admin: React.FC = () => {
  const [users, setUsers] = useState<User[]>([]);
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [system, setSystem] = useState<any>(null);
  const [activeTab, setActiveTab] = useState<'users' | 'audit' | 'system'>('users');
  const [loading, setLoading] = useState(true);

  const fetchAdminData = () => {
    setLoading(true);
    Promise.all([
      api.get<User[]>('/admin/users'),
      api.get<AuditLog[]>('/admin/audit-logs'),
      api.get('/admin/system-status'),
    ])
      .then(([uRes, lRes, sRes]) => {
        setUsers(uRes.data);
        setLogs(lRes.data);
        setSystem(sRes.data);
      })
      .catch((err) => console.error('Failed to load admin data:', err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchAdminData();
  }, []);

  const handleToggleUserStatus = async (user: User) => {
    try {
      await api.put(`/admin/users/${user.id}`, { is_active: !user.is_active });
      fetchAdminData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to update user.');
    }
  };

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-base font-bold text-slate-800 flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-sky-600" />
            Administration & Governance Console
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Manage authorized clinical users, examine security audit trails, and inspect ML system health
          </p>
        </div>

        <div className="flex items-center gap-1 bg-slate-100 p-1 rounded-lg text-xs font-semibold">
          <button
            onClick={() => setActiveTab('users')}
            className={`px-3 py-1.5 rounded-md transition ${
              activeTab === 'users' ? 'bg-white text-sky-700 shadow-sm' : 'text-slate-600'
            }`}
          >
            Users ({users.length})
          </button>
          <button
            onClick={() => setActiveTab('audit')}
            className={`px-3 py-1.5 rounded-md transition ${
              activeTab === 'audit' ? 'bg-white text-sky-700 shadow-sm' : 'text-slate-600'
            }`}
          >
            Audit Logs ({logs.length})
          </button>
          <button
            onClick={() => setActiveTab('system')}
            className={`px-3 py-1.5 rounded-md transition ${
              activeTab === 'system' ? 'bg-white text-sky-700 shadow-sm' : 'text-slate-600'
            }`}
          >
            System Status
          </button>
        </div>
      </div>

      {loading ? (
        <div className="p-8 text-center text-xs text-slate-400 flex items-center justify-center gap-2">
          <Activity className="w-4 h-4 animate-spin text-sky-600" />
          Loading administration console...
        </div>
      ) : (
        <>
          {/* Users Tab */}
          {activeTab === 'users' && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 border-b border-slate-100 text-slate-500 font-medium">
                    <tr>
                      <th className="py-3 px-4">User</th>
                      <th className="py-3 px-4">Role</th>
                      <th className="py-3 px-4">Department</th>
                      <th className="py-3 px-4">License #</th>
                      <th className="py-3 px-4">Status</th>
                      <th className="py-3 px-4">Last Login</th>
                      <th className="py-3 px-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {users.map((u) => (
                      <tr key={u.id} className="hover:bg-slate-50/80 transition">
                        <td className="py-3 px-4">
                          <div className="font-semibold text-slate-800">{u.full_name}</div>
                          <div className="text-[11px] text-slate-400">{u.email}</div>
                        </td>
                        <td className="py-3 px-4">
                          <span className="font-medium text-slate-700 bg-slate-100 px-2 py-0.5 rounded">
                            {u.role_display_name}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-slate-600">{u.department}</td>
                        <td className="py-3 px-4 font-mono text-slate-600">{u.license_number || '—'}</td>
                        <td className="py-3 px-4">
                          <span
                            className={`inline-block px-2 py-0.5 rounded text-[11px] font-medium ${
                              u.is_active
                                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                : 'bg-rose-50 text-rose-700 border border-rose-200'
                            }`}
                          >
                            {u.is_active ? 'Active' : 'Deactivated'}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-slate-500">
                          {u.last_login ? new Date(u.last_login).toLocaleString() : 'Never'}
                        </td>
                        <td className="py-3 px-4 text-right">
                          <button
                            onClick={() => handleToggleUserStatus(u)}
                            className={`text-xs font-semibold px-2.5 py-1 rounded transition ${
                              u.is_active
                                ? 'text-rose-600 hover:bg-rose-50'
                                : 'text-emerald-600 hover:bg-emerald-50'
                            }`}
                          >
                            {u.is_active ? 'Deactivate' : 'Activate'}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Audit Logs Tab */}
          {activeTab === 'audit' && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 border-b border-slate-100 text-slate-500 font-medium">
                    <tr>
                      <th className="py-3 px-4">Timestamp</th>
                      <th className="py-3 px-4">User</th>
                      <th className="py-3 px-4">Action</th>
                      <th className="py-3 px-4">Target Resource</th>
                      <th className="py-3 px-4">IP Address</th>
                      <th className="py-3 px-4">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {logs.map((log) => (
                      <tr key={log.id} className="hover:bg-slate-50/80 transition">
                        <td className="py-3 px-4 font-mono text-slate-500">
                          {new Date(log.created_at).toLocaleString()}
                        </td>
                        <td className="py-3 px-4 font-medium text-slate-800">{log.user_email}</td>
                        <td className="py-3 px-4">
                          <span className="font-mono text-sky-700 bg-sky-50 px-2 py-0.5 rounded border border-sky-200">
                            {log.action}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-slate-600">
                          {log.resource_type} #{log.resource_id}
                        </td>
                        <td className="py-3 px-4 font-mono text-slate-400">{log.ip_address || '127.0.0.1'}</td>
                        <td className="py-3 px-4">
                          <span className="text-emerald-600 font-semibold">{log.status}</span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* System Status Tab */}
          {activeTab === 'system' && system && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="p-4 rounded-lg bg-slate-50 border border-slate-200 space-y-2">
                  <h3 className="font-bold text-slate-800 uppercase tracking-wider mb-2">Host Platform</h3>
                  <div>OS: <strong>{system.platform?.system} {system.platform?.release}</strong></div>
                  <div>Python: <strong className="font-mono">{system.platform?.python_version?.split(' ')[0]}</strong></div>
                  <div>PyTorch Accelerators: <strong>{system.platform?.torch_available ? 'Available' : 'CPU only'}</strong></div>
                </div>

                <div className="p-4 rounded-lg bg-slate-50 border border-slate-200 space-y-2">
                  <h3 className="font-bold text-slate-800 uppercase tracking-wider mb-2">AI Pretrained Model</h3>
                  <div>Model Name: <strong className="font-mono">{system.ai_model?.model_name}</strong></div>
                  <div>Architecture: <strong>{system.ai_model?.architecture}</strong></div>
                  <div>Multi-Center Training: <strong>{system.ai_model?.training_dataset}</strong></div>
                </div>
              </div>

              <div className="p-4 rounded-lg bg-slate-50 border border-slate-200 text-xs space-y-2">
                <h3 className="font-bold text-slate-800 uppercase tracking-wider mb-2">Cloud Configuration & Backends</h3>
                <div className="grid grid-cols-2 gap-2">
                  <div>Vertex AI Enabled: <strong>{system.config?.use_vertex_ai ? 'Yes' : 'No (Local/Gemini)'}</strong></div>
                  <div>Gemini API Configured: <strong>{system.config?.gemini_api_configured ? 'Active' : 'Structured Fallback'}</strong></div>
                  <div>Storage Backend: <strong>{system.config?.gcs_bucket}</strong></div>
                  <div>GCP Project ID: <strong>{system.config?.gcp_project_id}</strong></div>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};
