import { Badge } from '@/components/ui/badge';
import { getSeverityColor } from '@/lib/utils';
import type { FindingSeverity } from '@/types/finding';

interface SeverityBadgeProps {
  severity: FindingSeverity;
}

export function SeverityBadge({ severity }: SeverityBadgeProps) {
  return (
    <Badge className={getSeverityColor(severity)}>
      {severity.toUpperCase()}
    </Badge>
  );
}
