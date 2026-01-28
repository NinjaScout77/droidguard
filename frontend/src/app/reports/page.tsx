'use client';

import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import {
  FileText,
  Download,
  Search,
  Calendar,
  Package,
  Info,
  CheckCircle,
} from 'lucide-react';

export default function ReportsPage() {
  const router = useRouter();
  const [searchQuery, setSearchQuery] = useState('');

  const { data: scans = [], isLoading } = useQuery({
    queryKey: ['scans'],
    queryFn: api.getScans,
  });

  // Only show completed scans that can have reports
  const completedScans = scans.filter((scan) => scan.status === 'completed');

  const filteredScans = completedScans.filter((scan) => {
    const searchLower = searchQuery.toLowerCase();
    return (
      scan.apk_name?.toLowerCase().includes(searchLower) ||
      scan.package_name?.toLowerCase().includes(searchLower) ||
      scan.id.toLowerCase().includes(searchLower)
    );
  });

  const handleDownload = async (scanId: string, format: string) => {
    try {
      const blob = await api.downloadReport(scanId, format);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `report-${scanId}.${format === 'markdown' ? 'md' : format}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error('Failed to download report:', err);
      alert('Failed to download report. The report may not have been generated yet.');
    }
  };

  const totalReports = completedScans.length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Reports</h1>
          <p className="text-gray-500 mt-1">Download security testing reports</p>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-indigo-50 rounded-lg">
                <FileText className="w-6 h-6 text-indigo-600" />
              </div>
              <div>
                <p className="text-sm text-gray-600">Total Reports</p>
                <p className="text-2xl font-bold text-gray-900">{totalReports}</p>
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
                <p className="text-sm text-gray-600">Completed Scans</p>
                <p className="text-2xl font-bold text-gray-900">{completedScans.length}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Search */}
      <Card>
        <CardContent className="pt-6">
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
        </CardContent>
      </Card>

      {/* Reports List */}
      <Card>
        <CardHeader>
          <CardTitle>Available Reports ({filteredScans.length})</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex justify-center py-12">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
            </div>
          ) : filteredScans.length === 0 ? (
            <div className="text-center py-12">
              <FileText className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                {searchQuery ? 'No reports found' : 'No reports available'}
              </h3>
              <p className="text-gray-500 mb-6">
                {searchQuery
                  ? 'Try adjusting your search query'
                  : 'Complete a scan to generate a report'}
              </p>
              {!searchQuery && (
                <Button variant="primary" onClick={() => router.push('/scans/new')}>
                  Create Scan
                </Button>
              )}
            </div>
          ) : (
            <div className="space-y-3">
              {filteredScans.map((scan) => (
                <div
                  key={scan.id}
                  className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50 transition-colors"
                  data-testid={`report-${scan.id}`}
                >
                  <div className="flex items-center gap-4 flex-1 min-w-0">
                    <div className="p-3 bg-indigo-50 rounded-lg flex-shrink-0">
                      <FileText className="w-6 h-6 text-indigo-600" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-3 mb-1">
                        <h4 className="font-medium text-gray-900 truncate">
                          {scan.apk_name || scan.package_name || 'Unknown APK'}
                        </h4>
                        <Badge className="bg-green-100 text-green-800">Completed</Badge>
                      </div>
                      <div className="flex items-center gap-4 text-sm text-gray-600">
                        <span className="flex items-center gap-1">
                          <Package className="w-3 h-3" />
                          {scan.autonomy_level}
                        </span>
                        {scan.findings_count !== undefined && (
                          <span>{scan.findings_count} findings</span>
                        )}
                        <span className="flex items-center gap-1">
                          <Calendar className="w-3 h-3" />
                          {new Date(scan.completed_at || scan.created_at).toLocaleDateString()}
                        </span>
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => router.push(`/scans/${scan.id}`)}
                    >
                      View Scan
                    </Button>
                    <div className="relative group">
                      <Button
                        variant="primary"
                        size="sm"
                        onClick={() => handleDownload(scan.id, 'markdown')}
                        data-testid={`download-${scan.id}`}
                      >
                        <Download className="w-4 h-4 mr-1" />
                        Download
                      </Button>
                      {/* Format dropdown on hover */}
                      <div className="absolute right-0 top-full mt-1 w-48 bg-white border rounded-lg shadow-lg opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-10">
                        <div className="p-2 space-y-1">
                          <button
                            onClick={() => handleDownload(scan.id, 'markdown')}
                            className="w-full text-left px-3 py-2 text-sm rounded hover:bg-gray-100 transition-colors"
                          >
                            Markdown (.md)
                          </button>
                          <button
                            onClick={() => handleDownload(scan.id, 'html')}
                            className="w-full text-left px-3 py-2 text-sm rounded hover:bg-gray-100 transition-colors"
                          >
                            HTML (.html)
                          </button>
                          <button
                            onClick={() => handleDownload(scan.id, 'pdf')}
                            className="w-full text-left px-3 py-2 text-sm rounded hover:bg-gray-100 transition-colors"
                          >
                            PDF (.pdf)
                          </button>
                          <button
                            onClick={() => handleDownload(scan.id, 'json')}
                            className="w-full text-left px-3 py-2 text-sm rounded hover:bg-gray-100 transition-colors"
                          >
                            JSON (.json)
                          </button>
                        </div>
                      </div>
                    </div>
                  </div>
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
              <h3 className="font-semibold text-blue-900">Report Formats</h3>
              <ul className="text-sm text-blue-700 mt-2 space-y-1">
                <li>
                  <strong>Markdown:</strong> Plain text format, ideal for version control and
                  documentation
                </li>
                <li>
                  <strong>HTML:</strong> Web-viewable format with styling and interactivity
                </li>
                <li>
                  <strong>PDF:</strong> Professional format for sharing with stakeholders
                </li>
                <li>
                  <strong>JSON:</strong> Machine-readable format for integration with other tools
                </li>
              </ul>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
