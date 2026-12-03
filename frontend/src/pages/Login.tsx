import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import { Activity, Shield, Lock, Mail, AlertCircle } from 'lucide-react';

export const Login: React.FC = () => {
  const [email, setEmail] = useState('radiologist@medvision.ai');
  const [password, setPassword] = useState('Radio@12345');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const res = await api.post('/auth/login', { email, password });
      login(res.data.access_token, res.data.user);
      navigate('/');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Invalid email or password.');
    } finally {
      setLoading(false);
    }
  };

  const setDemoAccount = (role: 'admin' | 'radiologist' | 'clinician') => {
    if (role === 'admin') {
      setEmail('admin@medvision.ai');
      setPassword('Admin@12345');
    } else if (role === 'radiologist') {
      setEmail('radiologist@medvision.ai');
      setPassword('Radio@12345');
    } else {
      setEmail('clinician@medvision.ai');
      setPassword('Clinic@12345');
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-navy-950 to-slate-900 flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-white rounded-2xl shadow-2xl border border-slate-100 overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-navy-900 to-sky-900 px-8 py-7 text-white text-center relative">
          <div className="w-12 h-12 mx-auto rounded-xl bg-gradient-to-tr from-sky-400 to-teal-300 flex items-center justify-center text-navy-950 shadow-lg mb-3">
            <Activity className="w-7 h-7" />
          </div>
          <h1 className="text-xl font-bold tracking-tight">MedVision AI</h1>
          <p className="text-xs text-sky-200 mt-1">Chest X-Ray Intelligence & Clinical Reporting</p>
        </div>

        {/* Form */}
        <div className="p-8">
          {error && (
            <div className="mb-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Email Address</label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@hospital.org"
                  className="w-full pl-9 pr-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-sky-500 focus:border-sky-500 outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-9 pr-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-sky-500 focus:border-sky-500 outline-none"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 bg-sky-600 hover:bg-sky-700 text-white rounded-lg text-xs font-semibold transition shadow-md shadow-sky-600/20 disabled:opacity-50"
            >
              {loading ? 'Authenticating...' : 'Sign In to Clinical Console'}
            </button>
          </form>

          {/* Quick Demo Credentials */}
          <div className="mt-6 pt-5 border-t border-slate-100">
            <div className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2 text-center">
              Quick Demonstration Logins
            </div>
            <div className="grid grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => setDemoAccount('radiologist')}
                className="py-1.5 px-2 bg-slate-50 hover:bg-sky-50 border border-slate-200 hover:border-sky-300 rounded text-[11px] font-medium text-slate-700 text-center transition"
              >
                Radiologist
              </button>
              <button
                type="button"
                onClick={() => setDemoAccount('clinician')}
                className="py-1.5 px-2 bg-slate-50 hover:bg-sky-50 border border-slate-200 hover:border-sky-300 rounded text-[11px] font-medium text-slate-700 text-center transition"
              >
                Clinician
              </button>
              <button
                type="button"
                onClick={() => setDemoAccount('admin')}
                className="py-1.5 px-2 bg-slate-50 hover:bg-sky-50 border border-slate-200 hover:border-sky-300 rounded text-[11px] font-medium text-slate-700 text-center transition"
              >
                Admin
              </button>
            </div>
          </div>

          <div className="mt-5 text-center text-xs text-slate-500">
            Need an account?{' '}
            <Link to="/register" className="text-sky-600 font-semibold hover:underline">
              Register here
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
