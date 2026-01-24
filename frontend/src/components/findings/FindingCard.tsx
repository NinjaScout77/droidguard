'use client';

import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { SeverityBadge } from './SeverityBadge';
import { AlertTriangle, Shield, Code, FileText } from 'lucide-react';
import type { Finding } from '@/types/finding';

interface FindingCardProps {
  finding: Finding;
  onClick?: () => void;
}

export function FindingCard({ finding, onClick }: FindingCardProps) {
  const getCategoryIcon = () => {
    const iconClass = 'h-5 w-5';
    switch (finding.category) {
      case 'STORAGE':
        return <FileText className={iconClass} />;
      case 'NETWORK':
        return <Shield className={iconClass} />;
      case 'CODE':
        return <Code className={iconClass} />;
      default:
        return <AlertTriangle className={iconClass} />;
    }
  };

  return (
    <Card
      className="hover:shadow-md transition-shadow cursor-pointer"
      onClick={onClick}
    >
      <CardHeader>
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3 flex-1">
            {getCategoryIcon()}
            <div className="space-y-1 flex-1">
              <CardTitle className="text-base">{finding.title}</CardTitle>
              {finding.description && (
                <CardDescription className="line-clamp-2">
                  {finding.description}
                </CardDescription>
              )}
            </div>
          </div>
          <SeverityBadge severity={finding.severity} />
        </div>
      </CardHeader>
      <CardContent>
        <div className="flex items-center gap-3 text-sm">
          <Badge variant="outline">{finding.category}</Badge>
          {finding.cvss_score && (
            <span className="text-gray-600">CVSS: {finding.cvss_score}</span>
          )}
          {finding.cwe_id && (
            <span className="text-gray-600">CWE-{finding.cwe_id}</span>
          )}
          <Badge
            variant="secondary"
            className="ml-auto"
          >
            {finding.confidence}% confidence
          </Badge>
        </div>
      </CardContent>
    </Card>
  );
}
