'use client';

import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Activity,
  Bug,
  AlertTriangle,
  CheckCircle,
  Clock,
  Plus,
  ArrowRight,
} from 'lucide-react';

export default function DashboardPage() {
  const router = useRouter();

  // Fetch scans
  const { data: scans = [], isLoading: scansLoading } = useQuery({
    queryKey: ['scans'],
    queryFn: api.getScans,
  });

  // Fetch APKs
  const { data: apks = [], isLoading: apksLoading } = useQuery({
    queryKey: ['apks'],
    queryFn: api.getApks,
  });

  // Calculate stats
  const activeScans = scans.filter((s) => s.status === 'running').length;
  const completedScans = scans.filter((s) => s.status === 'completed').length;
  const totalFindings = scans.reduce((acc, scan) => acc + (scan.findings_count || 0), 0);
  const criticalFindings = scans.reduce((acc, scan) => acc + (scan.critical_count || 0), 0);

  // Get recent scans (last 5)
  const recentScans = [...scans]
    .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
    .slice(0, 5);

  // Check for pending decisions (scans in decision_gate phase)
  const pendingDecisions = scans.filter(
    (s) => s.current_phase === 'decision_gate' && s.status === 'paused'
  );

  const stats = [
    {
      label: 'Active Scans',
      value: activeScans,
      icon: Activity,
      color: 'text-blue-600',
      bgColor: 'bg-blue-50',
    },
    {
      label: 'Total Findings',
      value: totalFindings,
      icon: Bug,
      color: 'text-purple-600',
      bgColor: 'bg-purple-50',
    },
    {
      label: 'Critical Issues',
      value: criticalFindings,
      icon: AlertTriangle,
      color: 'text-red-600',
      bgColor: 'bg-red-50',
    },
    {
      label: 'Completed Scans',
      value: completedScans,
      icon: CheckCircle,
      color: 'text-green-600',
      bgColor: 'bg-green-50',
    },
  ];

  const getStatusColor = (status: string) => {
    const colors: Record<string, string> = {
      running: 'bg-blue-100 text-blue-800',
      completed: 'bg-green-100 text-green-800',
      failed: 'bg-red-100 text-red-800',
      paused: 'bg-yellow-100 text-yellow-800',
      pending: 'bg-gray-100 text-gray-800',
      cancelled: 'bg-gray-100 text-gray-800',
    };
    return colors[status] || 'bg-gray-100 text-gray-800';
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-500 mt-1">Overview of your security testing activity</p>
        </div>
        <Button
          variant="primary"
          onClick={() => router.push('/scans/new')}
          data-testid="new-scan"
        >
          <Plus className="w-4 h-4 mr-2" />
          New Scan
        </Button>
      </div>

      {/* Pending Decisions Alert */}
      {pendingDecisions.length > 0 && (
        <Card className="border-yellow-200 bg-yellow-50">
          <CardContent className="pt-6">
            <div className="flex items-start gap-3">
              <Clock className="w-5 h-5 text-yellow-600 mt-0.5" />
              <div className="flex-1">
                <h3 className="font-semibold text-yellow-900">
                  Pending Decisions ({pendingDecisions.length})
                </h3>
                <p className="text-sm text-yellow-700 mt-1">
                  {pendingDecisions.length} scan{pendingDecisions.length > 1 ? 's' : ''} require
                  your approval to proceed with exploitation phase.
                </p>
                <Button
                  variant="secondary"
                  size="sm"
                  className="mt-3"
                  onClick={() => router.push('/decisions')}
                  data-testid="pending-decisions"
                >
                  Review Decisions
                  <ArrowRight className="w-4 h-4 ml-2" />
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat) => (
          <Card key={stat.label}>
            <CardContent className="pt-6">
              <div className="flex items-center gap-4">
                <div className={`p-3 rounded-lg ${stat.bgColor}`}>
                  <stat.icon className={`w-6 h-6 ${stat.color}`} />
                </div>
                <div>
                  <p className="text-sm text-gray-600">{stat.label}</p>
                  <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Recent Scans */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Recent Scans</CardTitle>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => router.push('/scans')}
            >
              View All
              <ArrowRight className="w-4 h-4 ml-2" />
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {scansLoading ? (
            <div className="flex justify-center py-8">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
            </div>
          ) : recentScans.length === 0 ? (
            <div className="text-center py-8">
              <Bug className="w-12 h-12 text-gray-400 mx-auto mb-3" />
              <p className="text-gray-500">No scans yet</p>
              <Button
                variant="primary"
                size="sm"
                className="mt-4"
                onClick={() => router.push('/scans/new')}
              >
                Create Your First Scan
              </Button>
            </div>
          ) : (
            <div className="space-y-3">
              {recentScans.map((scan) => (
                <div
                  key={scan.id}
                  className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
                  onClick={() => router.push(`/scans/${scan.id}`)}
                >
                  <div className="flex-1">
                    <div className="flex items-center gap-3">
                      <h4 className="font-medium text-gray-900">
                        {scan.apk_name || scan.package_name || 'Unknown APK'}
                      </h4>
                      <Badge className={getStatusColor(scan.status)}>
                        {scan.status}
                      </Badge>
                    </div>
                    <div className="flex items-center gap-4 mt-2 text-sm text-gray-600">
                      <span>{scan.autonomy_level}</span>
                      {scan.current_phase && <span>Phase: {scan.current_phase}</span>}
                      {scan.findings_count !== undefined && (
                        <span>{scan.findings_count} findings</span>
                      )}
                    </div>
                  </div>
                  <div className="text-right text-sm text-gray-500">
                    {new Date(scan.created_at).toLocaleDateString()}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>APK Library</CardTitle>
          </CardHeader>
          <CardContent>
            {apksLoading ? (
              <div className="flex justify-center py-4">
                <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-indigo-600"></div>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Total APKs</span>
                  <span className="text-2xl font-bold">{apks.length}</span>
                </div>
                <Button
                  variant="secondary"
                  size="sm"
                  className="w-full"
                  onClick={() => router.push('/apks')}
                >
                  Manage APKs
                </Button>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Quick Actions</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <Button
                variant="secondary"
                size="sm"
                className="w-full justify-start"
                onClick={() => router.push('/apks/upload')}
              >
                <Plus className="w-4 h-4 mr-2" />
                Upload APK
              </Button>
              <Button
                variant="secondary"
                size="sm"
                className="w-full justify-start"
                onClick={() => router.push('/devices')}
              >
                <Activity className="w-4 h-4 mr-2" />
                Manage Devices
              </Button>
              <Button
                variant="secondary"
                size="sm"
                className="w-full justify-start"
                onClick={() => router.push('/findings')}
              >
                <Bug className="w-4 h-4 mr-2" />
                View All Findings
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
