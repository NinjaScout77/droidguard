'use client';

import Link from 'next/link';
import { Clock, AlertTriangle, CheckCircle, XCircle } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { formatRelativeTime, getStatusColor, getSeverityColor } from '@/lib/utils';
import type { Scan } from '@/types/scan';

interface ScanCardProps {
  scan: Scan;
}

export function ScanCard({ scan }: ScanCardProps) {
  const getStatusIcon = () => {
    switch (scan.status) {
      case 'completed':
        return <CheckCircle className="h-5 w-5 text-green-600" />;
      case 'failed':
        return <XCircle className="h-5 w-5 text-red-600" />;
      case 'running':
        return <Clock className="h-5 w-5 text-blue-600 animate-spin" />;
      default:
        return <Clock className="h-5 w-5 text-gray-400" />;
    }
  };

  return (
    <Link href={`/scans/${scan.id}`}>
      <Card className="hover:shadow-md transition-shadow cursor-pointer">
        <CardHeader>
          <div className="flex items-start justify-between">
            <div className="space-y-1">
              <CardTitle className="text-lg">{scan.apk_name || scan.package_name || 'Unknown APK'}</CardTitle>
              <CardDescription>{scan.started_at ? formatRelativeTime(scan.started_at) : 'Not started'}</CardDescription>
            </div>
            {getStatusIcon()}
          </div>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {/* Status and Progress */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <Badge className={getStatusColor(scan.status)}>
                  {scan.status.toUpperCase()}
                </Badge>
                {scan.current_phase && (
                  <span className="text-sm text-gray-500">{scan.current_phase}</span>
                )}
              </div>
              {scan.status === 'running' && (
                <Progress value={scan.progress} className="h-2" />
              )}
            </div>

            {/* Findings Summary */}
            {(scan.findings_count || 0) > 0 && (
              <div className="flex items-center gap-4 text-sm">
                <span className="text-gray-600">
                  {scan.findings_count} finding{scan.findings_count !== 1 ? 's' : ''}
                </span>
                {(scan.critical_count || 0) > 0 && (
                  <Badge className={getSeverityColor('critical')}>
                    {scan.critical_count} Critical
                  </Badge>
                )}
                {(scan.high_count || 0) > 0 && (
                  <Badge className={getSeverityColor('high')}>
                    {scan.high_count} High
                  </Badge>
                )}
              </div>
            )}

            {/* Error Message */}
            {scan.error_message && (
              <div className="flex items-center gap-2 text-sm text-red-600">
                <AlertTriangle className="h-4 w-4" />
                <span className="truncate">{scan.error_message}</span>
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}
