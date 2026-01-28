import { cn } from '@/lib/utils';

interface BadgeProps {
  variant?: 'critical' | 'high' | 'medium' | 'low' | 'info' | 'success' | 'warning' | 'outline' | 'secondary' | 'default';
  children: React.ReactNode;
  className?: string;
}

const variants = {
  critical: 'bg-red-100 text-red-800',
  high: 'bg-orange-100 text-orange-800',
  medium: 'bg-amber-100 text-amber-800',
  low: 'bg-green-100 text-green-800',
  info: 'bg-blue-100 text-blue-800',
  success: 'bg-green-100 text-green-800',
  warning: 'bg-amber-100 text-amber-800',
  outline: 'bg-white border border-gray-300 text-gray-700',
  secondary: 'bg-gray-100 text-gray-800',
  default: 'bg-gray-100 text-gray-800',
};

export function Badge({ variant, children, className }: BadgeProps) {
  return (
    <span className={cn(
      'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold',
      variant ? variants[variant] : '',
      className
    )}>
      {children}
    </span>
  );
}
