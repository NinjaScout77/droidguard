'use client';

import Link from 'next/link';
import { Activity, FileText, Shield, AlertTriangle } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { useScans } from '@/hooks/useScans';
import { formatRelativeTime } from '@/lib/utils';

export default function DashboardPage() {
  const { data: scans, isLoading } = useScans();

  const activeScans = scans?.filter((s) => s.status === 'running') || [];
  const recentScans = scans?.slice(0, 5) || [];
  const totalFindings = scans?.reduce((sum, s) => sum + (s.findings_count || 0), 0) || 0;
  const criticalFindings = scans?.reduce((sum, s) => sum + (s.critical_count || 0), 0) || 0;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-gray-600 mt-2">
          Autonomous Android security testing platform
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Active Scans</p>
                <p className="text-3xl font-bold">{activeScans.length}</p>
              </div>
              <Activity className="h-8 w-8 text-blue-600" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Total Scans</p>
                <p className="text-3xl font-bold">{scans?.length || 0}</p>
              </div>
              <FileText className="h-8 w-8 text-gray-600" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Total Findings</p>
                <p className="text-3xl font-bold">{totalFindings}</p>
              </div>
              <Shield className="h-8 w-8 text-green-600" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Critical Issues</p>
                <p className="text-3xl font-bold text-red-600">{criticalFindings}</p>
              </div>
              <AlertTriangle className="h-8 w-8 text-red-600" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <Card>
        <CardHeader>
          <CardTitle>Quick Actions</CardTitle>
          <CardDescription>Start a new scan or view existing scans</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex gap-4">
            <Link href="/scans/new">
              <Button size="lg">
                + New Scan
              </Button>
            </Link>
            <Link href="/scans">
              <Button variant="outline" size="lg">
                View All Scans
              </Button>
            </Link>
            <Link href="/devices">
              <Button variant="outline" size="lg">
                Manage Devices
              </Button>
            </Link>
          </div>
        </CardContent>
      </Card>

      {/* Recent Scans */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Scans</CardTitle>
          <CardDescription>Latest security scans</CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <p className="text-gray-500">Loading scans...</p>
          ) : recentScans.length === 0 ? (
            <p className="text-gray-500">No scans yet. Create your first scan to get started.</p>
          ) : (
            <div className="space-y-3">
              {recentScans.map((scan) => (
                <Link key={scan.id} href={`/scans/${scan.id}`}>
                  <div className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50 cursor-pointer">
                    <div>
                      <p className="font-medium">{scan.apk_name || scan.package_name}</p>
                      <p className="text-sm text-gray-500">
                        {formatRelativeTime(scan.created_at)}
                      </p>
                    </div>
                    <div className="flex items-center gap-3">
                      {(scan.findings_count || 0) > 0 && (
                        <Badge variant="secondary">
                          {scan.findings_count} findings
                        </Badge>
                      )}
                      <Badge variant={scan.status === 'completed' ? 'default' : 'secondary'}>
                        {scan.status}
                      </Badge>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
