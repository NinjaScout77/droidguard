'use client';

import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Shield, Clock, CheckCircle, Info } from 'lucide-react';

export default function DecisionsPage() {
  const router = useRouter();

  const { data: scans = [], isLoading } = useQuery({
    queryKey: ['scans'],
    queryFn: api.getScans,
  });

  // Find scans awaiting decisions (paused at decision_gate)
  const pendingDecisions = scans.filter(
    (scan) => scan.current_phase === 'decision_gate' && scan.status === 'paused'
  );

  // Find scans with decisions made (moved past decision_gate)
  const completedDecisions = scans.filter(
    (scan) =>
      scan.current_phase &&
      ['exploit', 'report', 'completed'].includes(scan.current_phase) &&
      scan.autonomy_level === 'semi-auto'
  );

  const handleViewScan = (scanId: string) => {
    router.push(`/scans/${scanId}`);
  };

  const getStatusColor = (status: string) => {
    const colors: Record<string, string> = {
      running: 'bg-blue-100 text-blue-800',
      completed: 'bg-green-100 text-green-800',
      failed: 'bg-red-100 text-red-800',
      paused: 'bg-yellow-100 text-yellow-800',
      pending: 'bg-gray-100 text-gray-800',
    };
    return colors[status] || 'bg-gray-100 text-gray-800';
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Decisions</h1>
          <p className="text-gray-500 mt-1">Review and approve exploitation attempts</p>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-yellow-50 rounded-lg">
                <Clock className="w-6 h-6 text-yellow-600" />
              </div>
              <div>
                <p className="text-sm text-gray-600">Pending Decisions</p>
                <p className="text-2xl font-bold text-gray-900">{pendingDecisions.length}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-green-50 rounded-lg">
                <CheckCircle className="w-6 h-6 text-green-600" />
              </div>
              <div>
                <p className="text-sm text-gray-600">Decisions Made</p>
                <p className="text-2xl font-bold text-gray-900">{completedDecisions.length}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Pending Decisions */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Clock className="w-5 h-5 text-yellow-600" />
            Pending Approval ({pendingDecisions.length})
          </CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex justify-center py-12">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
            </div>
          ) : pendingDecisions.length === 0 ? (
            <div className="text-center py-12">
              <Shield className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">No pending decisions</h3>
              <p className="text-gray-500">
                All scans are either running or have been reviewed
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {pendingDecisions.map((scan) => (
                <div
                  key={scan.id}
                  className="flex items-center justify-between p-4 border-2 border-yellow-200 bg-yellow-50 rounded-lg"
                  data-testid={`pending-${scan.id}`}
                >
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <h4 className="font-medium text-gray-900">
                        {scan.apk_name || scan.package_name || 'Unknown APK'}
                      </h4>
                      <Badge className={getStatusColor(scan.status)}>{scan.status}</Badge>
                      <Badge className="bg-yellow-100 text-yellow-800">
                        Awaiting Approval
                      </Badge>
                    </div>
                    <div className="flex items-center gap-4 text-sm text-gray-600">
                      <span>{scan.autonomy_level}</span>
                      {scan.findings_count !== undefined && (
                        <span>{scan.findings_count} findings discovered</span>
                      )}
                      <span>Paused at decision gate</span>
                    </div>
                  </div>
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => handleViewScan(scan.id)}
                    data-testid={`review-${scan.id}`}
                  >
                    Review
                  </Button>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Completed Decisions */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <CheckCircle className="w-5 h-5 text-green-600" />
            Decisions Made ({completedDecisions.length})
          </CardTitle>
        </CardHeader>
        <CardContent>
          {completedDecisions.length === 0 ? (
            <div className="text-center py-8">
              <p className="text-gray-500">No decisions made yet</p>
            </div>
          ) : (
            <div className="space-y-3">
              {completedDecisions.map((scan) => (
                <div
                  key={scan.id}
                  className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
                  onClick={() => handleViewScan(scan.id)}
                  data-testid={`completed-${scan.id}`}
                >
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <h4 className="font-medium text-gray-900">
                        {scan.apk_name || scan.package_name || 'Unknown APK'}
                      </h4>
                      <Badge className={getStatusColor(scan.status)}>{scan.status}</Badge>
                      <Badge className="bg-green-100 text-green-800">
                        Approved
                      </Badge>
                    </div>
                    <div className="flex items-center gap-4 text-sm text-gray-600">
                      <span>{scan.autonomy_level}</span>
                      {scan.current_phase && <span>Phase: {scan.current_phase}</span>}
                      {scan.findings_count !== undefined && (
                        <span>{scan.findings_count} findings</span>
                      )}
                    </div>
                  </div>
                  <Button variant="ghost" size="sm">
                    View Details
                  </Button>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Info Card */}
      <Card className="border-blue-200 bg-blue-50">
        <CardContent className="pt-6">
          <div className="flex items-start gap-3">
            <Info className="w-5 h-5 text-blue-600 mt-0.5" />
            <div>
              <h3 className="font-semibold text-blue-900">About Decision Gate</h3>
              <p className="text-sm text-blue-700 mt-1">
                In semi-automatic mode, scans pause at the decision gate before exploitation.
                You can review the discovered vulnerabilities and decide which ones to
                exploit. This gives you full control over potentially risky operations.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
