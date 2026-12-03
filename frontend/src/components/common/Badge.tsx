import React from 'react';

interface BadgeProps {
  variant?: 'routine' | 'priority' | 'urgent' | 'approved' | 'draft' | 'rejected' | 'default' | 'info';
  children: React.ReactNode;
  className?: string;
}

export const Badge: React.FC<BadgeProps> = ({ variant = 'default', children, className = '' }) => {
  const variantStyles = {
    routine: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    priority: 'bg-amber-50 text-amber-700 border-amber-200',
    urgent: 'bg-rose-50 text-rose-700 border-rose-300 font-semibold animate-pulse',
    approved: 'bg-green-50 text-green-700 border-green-200',
    draft: 'bg-blue-50 text-blue-700 border-blue-200',
    rejected: 'bg-slate-100 text-slate-700 border-slate-300',
    info: 'bg-sky-50 text-sky-700 border-sky-200',
    default: 'bg-slate-100 text-slate-700 border-slate-200',
  };

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs border font-medium ${variantStyles[variant] || variantStyles.default} ${className}`}
    >
      {children}
    </span>
  );
};
