import React from 'react';
import { AlertTriangle } from 'lucide-react';

interface Props {
  text?: string;
  className?: string;
}

export const DisclaimerBanner: React.FC<Props> = ({
  text = 'PRELIMINARY CLINICAL DECISION SUPPORT: AI predictions, Grad-CAM attention maps, and drafted reports are investigational aids for authorized clinicians. They do NOT replace professional radiological examination.',
  className = '',
}) => {
  return (
    <div
      className={`flex items-start gap-2.5 p-3 rounded-lg bg-amber-50/90 border border-amber-200/80 text-amber-900 text-xs leading-relaxed ${className}`}
    >
      <AlertTriangle className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" />
      <div>
        <span className="font-semibold uppercase tracking-wider text-[11px] text-amber-800 mr-1.5">
          Clinical Governance Notice:
        </span>
        {text}
      </div>
    </div>
  );
};
