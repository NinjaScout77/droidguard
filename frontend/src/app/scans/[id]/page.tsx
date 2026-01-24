'use client';

import { use } from 'react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ScanProgress } from '@/components/scans/ScanProgress';
import { FindingCard } from '@/components/findings/FindingCard';
import { DecisionGate } from '@/components/decisions/DecisionGate';
import { useScan, usePauseScan, useResumeScan, useCancelScan } from '@/hooks/useScans';
import { useFindings } from '@/hooks/useFindings';
import { useScanWebSocket } from '@/hooks/useWebSocket';
import { formatDate, getStatusColor } from '@/lib/utils';
import { Pause, Play, XCircle, Download } from 'lucide-react';
import type { ScanState } from '@/types/scan';

export default function ScanDetailsPage({ params }: { params: Promise<{ id: string }> }) {
  const { id: scanId } = use(params);

  const { data: scan } = useScan(scanId);
  const { data: findings = [] } = useFindings(scanId);
  const wsState = useScanWebSocket(scanId);

  const pauseScan = usePauseScan();
  const resumeScan = useResumeScan();
  const cancelScan = useCancelScan();

  if (!scan) {
    return (
      <div className="flex items-center justify-center h-96">
        <p className="text-gray-500">Loading scan...</p>
      </div>
    );
  }

  const handlePause = () => pauseScan.mutate(scanId);
  const handleResume = () => resumeScan.mutate(scanId);
  const handleCancel = () => {
    if (confirm('Are you sure you want to cancel this scan?')) {
      cancelScan.mutate(scanId);
    }
  };

  const isRunning = scan.status === 'running';
  const isPaused = scan.status === 'paused';
  const isCompleted = scan.status === 'completed';

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">{scan.apk_name || scan.package_name}</h1>
          <p className="text-gray-600 mt-1">
            Scan ID: {scanId} • Created {formatDate(scan.created_at)}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Badge className={getStatusColor(scan.status)}>
            {scan.status.toUpperCase()}
          </Badge>
          {wsState.connected && (
            <Badge variant="outline" className="text-green-600 border-green-200">
              Live
            </Badge>
          )}
        </div>
      </div>

      {/* Scan Controls */}
      {(isRunning || isPaused) && (
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div className="text-sm text-gray-600">
                Scan controls
              </div>
              <div className="flex gap-2">
                {isRunning && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handlePause}
                    disabled={pauseScan.isPending}
                  >
                    <Pause className="h-4 w-4 mr-2" />
                    Pause
                  </Button>
                )}
                {isPaused && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleResume}
                    disabled={resumeScan.isPending}
                  >
                    <Play className="h-4 w-4 mr-2" />
                    Resume
                  </Button>
                )}
                <Button
                  variant="destructive"
                  size="sm"
                  onClick={handleCancel}
                  disabled={cancelScan.isPending}
                >
                  <XCircle className="h-4 w-4 mr-2" />
                  Cancel
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Progress */}
      {(isRunning || isPaused) && scan.current_phase && (
        <Card>
          <CardHeader>
            <CardTitle>Scan Progress</CardTitle>
            <CardDescription>
              Current phase: {wsState.state || scan.current_phase}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ScanProgress
              currentState={(wsState.state || scan.current_phase) as ScanState}
              progress={wsState.progress || scan.progress}
            />
          </CardContent>
        </Card>
      )}

      {/* Decision Gate */}
      {wsState.decisionGateActive && (
        <DecisionGate
          scanId={scanId}
          findings={findings.filter((f) => !f.user_decision)}
          onComplete={() => {
            // Decision submitted, scan will continue
          }}
        />
      )}

      {/* Findings */}
      {findings.length > 0 && (
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Findings ({findings.length})</CardTitle>
                <CardDescription>
                  Security issues discovered during scan
                </CardDescription>
              </div>
              {isCompleted && (
                <Button variant="outline" size="sm">
                  <Download className="h-4 w-4 mr-2" />
                  Download Report
                </Button>
              )}
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {findings.map((finding) => (
                <FindingCard
                  key={finding.id}
                  finding={finding}
                  onClick={() => {
                    // Navigate to finding details
                    window.location.href = `/scans/${scanId}/findings/${finding.id}`;
                  }}
                />
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Empty State */}
      {findings.length === 0 && !isRunning && !isPaused && (
        <Card>
          <CardContent className="pt-6">
            <div className="text-center py-12">
              <p className="text-gray-500">
                {isCompleted
                  ? 'No findings discovered in this scan.'
                  : 'Scan not started yet or in progress...'}
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* WebSocket Error */}
      {wsState.error && (
        <Card className="border-red-200 bg-red-50">
          <CardContent className="pt-6">
            <p className="text-sm text-red-600">
              Real-time updates disconnected: {wsState.error}
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
