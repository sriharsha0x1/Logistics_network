interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  accent?: 'blue' | 'amber' | 'red' | 'green';
}

const accentClasses = {
  blue: 'border-l-brand-500',
  amber: 'border-l-amber-500',
  red: 'border-l-red-500',
  green: 'border-l-emerald-500',
};

export default function StatCard({ title, value, subtitle, accent = 'blue' }: StatCardProps) {
  return (
    <div
      className={`bg-white rounded-lg shadow-sm border border-slate-200 border-l-4 ${accentClasses[accent]} p-5`}
    >
      <p className="text-sm font-medium text-slate-500">{title}</p>
      <p className="text-3xl font-bold text-slate-900 mt-1">{value}</p>
      {subtitle && <p className="text-xs text-slate-400 mt-1">{subtitle}</p>}
    </div>
  );
}
