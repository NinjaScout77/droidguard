'use client';

import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useRouter, useSearchParams } from 'next/navigation';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import {
  Scan as ScanIcon,
  Plus,
  Search,
  Activity,
  CheckCircle,
  XCircle,
  Clock,
} from 'lucide-react';

export default function ScansPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');

  const { data: scans = [], isLoading } = useQuery({
    queryKey: ['scans'],
    queryFn: api.getScans,
  });

  const apkFilter = searchParams.get('apk');

  const getStatusIcon = (status: string) => {
    const icons: Record<string, React.ComponentType<{ className?: string }>> = {
      running: Activity,
      completed: CheckCircle,
      failed: XCircle,
      paused: Clock,
      pending: Clock,
      cancelled: XCircle,
    };
    return icons[status] || Clock;
  };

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

  const filteredScans = scans.filter((scan) => {
    const matchesSearch =
      scan.apk_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      scan.package_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      scan.id.toLowerCase().includes(searchQuery.toLowerCase());

    const matchesStatus = statusFilter === 'all' || scan.status === statusFilter;
    const matchesApk = !apkFilter || scan.apk_id === apkFilter;

    return matchesSearch && matchesStatus && matchesApk;
  });

  const statusCounts = {
    all: scans.length,
    running: scans.filter((s) => s.status === 'running').length,
    completed: scans.filter((s) => s.status === 'completed').length,
    failed: scans.filter((s) => s.status === 'failed').length,
    paused: scans.filter((s) => s.status === 'paused').length,
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Scans</h1>
          <p className="text-gray-500 mt-1">Manage and monitor your security scans</p>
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

      {/* Filters */}
      <Card>
        <CardContent className="pt-6">
          <div className="space-y-4">
            {/* Search */}
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
              <Input
                placeholder="Search by APK name, package, or scan ID..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10"
                data-testid="search"
              />
            </div>

            {/* Status Filter */}
            <div className="flex gap-2 flex-wrap">
              {(['all', 'running', 'completed', 'paused', 'failed'] as const).map((status) => (
                <button
                  key={status}
                  onClick={() => setStatusFilter(status)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    statusFilter === status
                      ? 'bg-indigo-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                  data-testid={`filter-${status}`}
                >
                  {status.charAt(0).toUpperCase() + status.slice(1)} ({statusCounts[status]})
                </button>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Scans List */}
      <Card>
        <CardHeader>
          <CardTitle>Scans ({filteredScans.length})</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex justify-center py-12">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
            </div>
          ) : filteredScans.length === 0 ? (
            <div className="text-center py-12">
              <ScanIcon className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                {searchQuery || statusFilter !== 'all' ? 'No scans found' : 'No scans yet'}
              </h3>
              <p className="text-gray-500 mb-6">
                {searchQuery || statusFilter !== 'all'
                  ? 'Try adjusting your filters'
                  : 'Create your first scan to begin security testing'}
              </p>
              {!searchQuery && statusFilter === 'all' && (
                <Button variant="primary" onClick={() => router.push('/scans/new')}>
                  <Plus className="w-4 h-4 mr-2" />
                  Create Scan
                </Button>
              )}
            </div>
          ) : (
            <div className="space-y-3">
              {filteredScans.map((scan) => {
                const StatusIcon = getStatusIcon(scan.status);
                return (
                  <div
                    key={scan.id}
                    className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
                    onClick={() => router.push(`/scans/${scan.id}`)}
                    data-testid={`scan-${scan.id}`}
                  >
                    <div className="flex items-center gap-4 flex-1 min-w-0">
                      <div className="p-3 bg-indigo-50 rounded-lg flex-shrink-0">
                        <StatusIcon className="w-6 h-6 text-indigo-600" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-3 mb-1">
                          <h4 className="font-medium text-gray-900 truncate">
                            {scan.apk_name || scan.package_name || 'Unknown APK'}
                          </h4>
                          <Badge className={getStatusColor(scan.status)}>{scan.status}</Badge>
                        </div>
                        <div className="flex items-center gap-4 text-sm text-gray-600">
                          <span>{scan.autonomy_level}</span>
                          {scan.current_phase && <span>Phase: {scan.current_phase}</span>}
                          {scan.findings_count !== undefined && (
                            <span>{scan.findings_count} findings</span>
                          )}
                          {scan.status === 'running' && (
                            <span>{scan.progress}% complete</span>
                          )}
                        </div>
                      </div>
                    </div>
                    <div className="text-right text-sm text-gray-500 flex-shrink-0">
                      {scan.started_at ? new Date(scan.started_at).toLocaleDateString() : 'Not started'}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
