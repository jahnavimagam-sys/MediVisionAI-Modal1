import React from 'react';
import { useAuth } from '../../context/AuthContext';
import { Bell, Activity, UserCircle } from 'lucide-react';
import { Link } from 'react-router-dom';

export const Header: React.FC = () => {
  const { user } = useAuth();

  return (
    <header className="h-16 bg-white border-b border-slate-200 px-6 flex items-center justify-between sticky top-0 z-20">
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2 text-xs font-medium text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-full border border-emerald-200">
          <span className="w-2 h-2 rounded-full bg-emerald-500 animate-ping"></span>
          <span>DenseNet-121 Engine: Online</span>
        </div>
        <span className="text-slate-300">|</span>
        <span className="text-xs text-slate-500 hidden md:inline">
          Department: <strong className="text-slate-700">{user?.department || 'Radiology'}</strong>
        </span>
      </div>

      <div className="flex items-center gap-4">
        <Link
          to="/upload"
          className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg bg-sky-600 text-white hover:bg-sky-700 transition shadow-sm"
        >
          <Activity className="w-3.5 h-3.5" />
          <span>New Analysis</span>
        </Link>

        <div className="h-6 w-px bg-slate-200"></div>

        <Link to="/profile" className="flex items-center gap-2.5 hover:opacity-85 transition">
          <div className="w-8 h-8 rounded-full bg-sky-100 border border-sky-300 flex items-center justify-center text-sky-800 font-semibold text-xs">
            {user?.full_name ? user.full_name.charAt(0).toUpperCase() : <UserCircle className="w-5 h-5" />}
          </div>
          <div className="text-left hidden md:block">
            <div className="text-xs font-semibold text-slate-800 leading-tight">{user?.full_name}</div>
            <div className="text-[11px] text-slate-500">{user?.role_display_name}</div>
          </div>
        </Link>
      </div>
    </header>
  );
};
