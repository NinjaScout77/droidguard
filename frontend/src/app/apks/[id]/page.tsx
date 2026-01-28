'use client';

import React from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useRouter, useParams } from 'next/navigation';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import {
  FileCode,
  Package,
  Calendar,
  HardDrive,
  Play,
  Trash2,
  ArrowLeft,
} from 'lucide-react';

export default function APKDetailsPage() {
  const router = useRouter();
  const params = useParams();
  const queryClient = useQueryClient();
  const apkId = params.id as string;

  const { data: apk, isLoading } = useQuery({
    queryKey: ['apk', apkId],
    queryFn: () => api.getApk(apkId),
  });

  const { data: scans = [] } = useQuery({
    queryKey: ['scans'],
    queryFn: api.getScans,
  });

  const deleteMutation = useMutation({
    mutationFn: () => api.deleteApk(apkId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['apks'] });
      router.push('/apks');
    },
  });

  const handleDelete = async () => {
    if (confirm(`Are you sure you want to delete ${apk?.filename}?`)) {
      await deleteMutation.mutateAsync();
    }
  };

  const handleCreateScan = () => {
    router.push(`/scans/new?apk=${apkId}`);
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
  };

  const apkScans = scans.filter((scan) => scan.apk_id === apkId);

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  if (!apk) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500">APK not found</p>
        <Button variant="secondary" className="mt-4" onClick={() => router.push('/apks')}>
          Back to APKs
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => router.push('/apks')}
          className="mb-4"
        >
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to APKs
        </Button>
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-4">
            <div className="p-4 bg-indigo-50 rounded-xl">
              <FileCode className="w-8 h-8 text-indigo-600" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-gray-900">{apk.filename}</h1>
              <p className="text-gray-500 mt-1">{apk.package_name}</p>
            </div>
          </div>
          <div className="flex gap-2">
            <Button
              variant="primary"
              onClick={handleCreateScan}
              data-testid="create-scan"
            >
              <Play className="w-4 h-4 mr-2" />
              Create Scan
            </Button>
            <Button
              variant="danger"
              onClick={handleDelete}
              disabled={deleteMutation.isPending}
              data-testid="delete-apk"
            >
              <Trash2 className="w-4 h-4" />
            </Button>
          </div>
        </div>
      </div>

      {/* Details Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Basic Information</CardTitle>
          </CardHeader>
          <CardContent>
            <dl className="space-y-4">
              <div>
                <dt className="text-sm font-medium text-gray-500 flex items-center gap-2">
                  <Package className="w-4 h-4" />
                  Package Name
                </dt>
                <dd className="mt-1 text-sm text-gray-900 font-mono">{apk.package_name}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Version Name</dt>
                <dd className="mt-1 text-sm text-gray-900">{apk.version_name}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Version Code</dt>
                <dd className="mt-1 text-sm text-gray-900">{apk.version_code}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500 flex items-center gap-2">
                  <HardDrive className="w-4 h-4" />
                  File Size
                </dt>
                <dd className="mt-1 text-sm text-gray-900">{formatFileSize(apk.file_size)}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500 flex items-center gap-2">
                  <Calendar className="w-4 h-4" />
                  Uploaded
                </dt>
                <dd className="mt-1 text-sm text-gray-900">
                  {new Date(apk.uploaded_at).toLocaleString()}
                </dd>
              </div>
            </dl>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Scan History</CardTitle>
          </CardHeader>
          <CardContent>
            {apkScans.length === 0 ? (
              <div className="text-center py-6">
                <p className="text-gray-500 mb-4">No scans yet</p>
                <Button variant="primary" size="sm" onClick={handleCreateScan}>
                  Create First Scan
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="text-sm text-gray-600 mb-3">
                  {apkScans.length} scan{apkScans.length > 1 ? 's' : ''} performed
                </div>
                {apkScans.slice(0, 5).map((scan) => (
                  <div
                    key={scan.id}
                    className="flex items-center justify-between p-3 border rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
                    onClick={() => router.push(`/scans/${scan.id}`)}
                  >
                    <div>
                      <p className="text-sm font-medium text-gray-900">
                        {scan.autonomy_level} scan
                      </p>
                      <p className="text-xs text-gray-500">
                        {new Date(scan.created_at).toLocaleDateString()}
                      </p>
                    </div>
                    <span
                      className={`text-xs px-2 py-1 rounded-full ${
                        scan.status === 'completed'
                          ? 'bg-green-100 text-green-800'
                          : scan.status === 'running'
                          ? 'bg-blue-100 text-blue-800'
                          : scan.status === 'failed'
                          ? 'bg-red-100 text-red-800'
                          : 'bg-gray-100 text-gray-800'
                      }`}
                    >
                      {scan.status}
                    </span>
                  </div>
                ))}
                {apkScans.length > 5 && (
                  <Button
                    variant="ghost"
                    size="sm"
                    className="w-full"
                    onClick={() => router.push(`/scans?apk=${apkId}`)}
                  >
                    View All Scans
                  </Button>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* File Path */}
      <Card>
        <CardHeader>
          <CardTitle>Storage</CardTitle>
        </CardHeader>
        <CardContent>
          <div>
            <dt className="text-sm font-medium text-gray-500 mb-2">File Path</dt>
            <dd className="text-sm text-gray-900 font-mono bg-gray-50 p-3 rounded-lg">
              {apk.file_path}
            </dd>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
