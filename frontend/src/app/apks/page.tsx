'use client';

import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Package, Upload, Search, Trash2, Eye, FileCode } from 'lucide-react';

export default function APKsPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [searchQuery, setSearchQuery] = useState('');

  const { data: apks = [], isLoading } = useQuery({
    queryKey: ['apks'],
    queryFn: api.getApks,
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.deleteApk(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['apks'] });
    },
  });

  const handleDelete = async (id: string, filename: string) => {
    if (confirm(`Are you sure you want to delete ${filename}?`)) {
      await deleteMutation.mutateAsync(id);
    }
  };

  const filteredApks = apks.filter(
    (apk) =>
      (apk.filename ?? '').toLowerCase().includes(searchQuery.toLowerCase()) ||
      (apk.package_name ?? '').toLowerCase().includes(searchQuery.toLowerCase())
  );

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">APK Library</h1>
          <p className="text-gray-500 mt-1">Manage your Android application packages</p>
        </div>
        <Button
          variant="primary"
          onClick={() => router.push('/apks/upload')}
          data-testid="upload-apk"
        >
          <Upload className="w-4 h-4 mr-2" />
          Upload APK
        </Button>
      </div>

      {/* Search */}
      <Card>
        <CardContent className="pt-6">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
            <Input
              placeholder="Search by filename or package name..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10"
              data-testid="search"
            />
          </div>
        </CardContent>
      </Card>

      {/* APK List */}
      <Card>
        <CardHeader>
          <CardTitle>APKs ({filteredApks.length})</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex justify-center py-12">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
            </div>
          ) : filteredApks.length === 0 ? (
            <div className="text-center py-12">
              <Package className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                {searchQuery ? 'No APKs found' : 'No APKs uploaded yet'}
              </h3>
              <p className="text-gray-500 mb-6">
                {searchQuery
                  ? 'Try adjusting your search query'
                  : 'Upload your first APK to start security testing'}
              </p>
              {!searchQuery && (
                <Button variant="primary" onClick={() => router.push('/apks/upload')}>
                  <Upload className="w-4 h-4 mr-2" />
                  Upload APK
                </Button>
              )}
            </div>
          ) : (
            <div className="space-y-3">
              {filteredApks.map((apk) => (
                <div
                  key={apk.id}
                  className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50 transition-colors"
                  data-testid={`apk-${apk.id}`}
                >
                  <div className="flex items-center gap-4 flex-1 min-w-0">
                    <div className="p-3 bg-indigo-50 rounded-lg flex-shrink-0">
                      <FileCode className="w-6 h-6 text-indigo-600" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="font-medium text-gray-900 truncate">{apk.filename}</h4>
                      <div className="flex items-center gap-4 mt-1 text-sm text-gray-600">
                        <span className="truncate">{apk.package_name}</span>
                        <span>v{apk.version_name}</span>
                        <span>{formatFileSize(apk.file_size)}</span>
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => router.push(`/apks/${apk.id}`)}
                      data-testid={`view-${apk.id}`}
                    >
                      <Eye className="w-4 h-4 mr-1" />
                      View
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleDelete(apk.id, apk.filename)}
                      disabled={deleteMutation.isPending}
                      data-testid={`delete-${apk.id}`}
                    >
                      <Trash2 className="w-4 h-4 text-red-600" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
