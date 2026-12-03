import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  LayoutDashboard,
  Users,
  UploadCloud,
  FileText,
  MessageSquare,
  AlertOctagon,
  GitCompare,
  BarChart3,
  ShieldCheck,
  User as UserIcon,
  LogOut,
  Activity,
} from 'lucide-react';

export const Sidebar: React.FC = () => {
  const { user, logout, hasRole } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const navItems = [
    { label: 'Dashboard', icon: LayoutDashboard, path: '/' },
    { label: 'Patient Management', icon: Users, path: '/patients' },
    { label: 'X-Ray Upload', icon: UploadCloud, path: '/upload' },
    { label: 'Clinical Reports', icon: FileText, path: '/reports' },
    { label: 'Clinical AI Chat', icon: MessageSquare, path: '/chat' },
    { label: 'Automated Triage', icon: AlertOctagon, path: '/triage' },
    { label: 'Scan Comparison', icon: GitCompare, path: '/comparison' },
    { label: 'Analytics', icon: BarChart3, path: '/analytics' },
    { label: 'My Profile', icon: UserIcon, path: '/profile' },
  ];

  if (hasRole(['admin'])) {
    navItems.push({ label: 'Administration', icon: ShieldCheck, path: '/admin' });
  }

  return (
    <aside className="w-64 bg-navy-900 text-slate-200 flex flex-col flex-shrink-0 min-h-screen">
      {/* Brand Header */}
      <div className="h-16 px-5 flex items-center gap-3 border-b border-navy-800/80 bg-navy-950/60">
        <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-sky-500 to-teal-400 flex items-center justify-center text-white shadow-md shadow-sky-500/20">
          <Activity className="w-5 h-5" />
        </div>
        <div>
          <div className="font-bold text-base tracking-tight text-white flex items-center gap-1.5">
            MedVision <span className="text-sky-400 text-xs font-semibold px-1.5 py-0.5 bg-sky-950/70 rounded border border-sky-800">AI</span>
          </div>
          <div className="text-[10px] text-slate-400">Radiology Intelligence</div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        <div className="text-[11px] uppercase font-semibold text-slate-400 px-3 pb-2 tracking-wider">
          Clinical Workspace
        </div>
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-xs font-medium transition ${
                  isActive
                    ? 'bg-sky-600 text-white font-semibold shadow-sm'
                    : 'text-slate-300 hover:bg-navy-800 hover:text-white'
                }`
              }
            >
              <Icon className="w-4 h-4 flex-shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      {/* User / Sign out Footer */}
      <div className="p-3 border-t border-navy-800/80 bg-navy-950/40">
        <div className="px-3 py-2 rounded-lg bg-navy-800/50 mb-2">
          <div className="text-xs font-medium text-slate-200 truncate">{user?.full_name}</div>
          <div className="text-[11px] text-sky-400 truncate">{user?.role_display_name}</div>
        </div>
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium text-rose-300 hover:bg-rose-950/40 hover:text-rose-200 transition"
        >
          <LogOut className="w-4 h-4" />
          <span>Sign Out</span>
        </button>
      </div>
    </aside>
  );
};
