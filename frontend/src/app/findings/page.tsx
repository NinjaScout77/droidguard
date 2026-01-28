'use client';

import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Bug, Search, AlertTriangle, Info } from 'lucide-react';

export default function FindingsPage() {
  const router = useRouter();
  const [searchQuery, setSearchQuery] = useState('');
  const [severityFilter, setSeverityFilter] = useState<string>('all');

  const { data: scans = [], isLoading } = useQuery({
    queryKey: ['scans'],
    queryFn: api.getScans,
  });

  // Flatten all findings from all scans
  const allFindings = scans.flatMap((scan) => {
    // For now, just create summary entries from scan data
    // In a real implementation, we'd fetch actual findings
    const findings = [];
    if (scan.findings_count && scan.findings_count > 0) {
      findings.push({
        scanId: scan.id,
        scanName: scan.apk_name || scan.package_name || 'Unknown',
        count: scan.findings_count,
        critical: scan.critical_count || 0,
        high: scan.high_count || 0,
      });
    }
    return findings;
  });


  const totalFindings = scans.reduce((acc, scan) => acc + (scan.findings_count || 0), 0);
  const criticalFindings = scans.reduce((acc, scan) => acc + (scan.critical_count || 0), 0);
  const highFindings = scans.reduce((acc, scan) => acc + (scan.high_count || 0), 0);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Findings</h1>
          <p className="text-gray-500 mt-1">Security vulnerabilities discovered across all scans</p>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-purple-50 rounded-lg">
                <Bug className="w-6 h-6 text-purple-600" />
              </div>
              <div>
                <p className="text-sm text-gray-600">Total Findings</p>
                <p className="text-2xl font-bold text-gray-900">{totalFindings}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-red-50 rounded-lg">
                <AlertTriangle className="w-6 h-6 text-red-600" />
              </div>
              <div>
                <p className="text-sm text-gray-600">Critical</p>
                <p className="text-2xl font-bold text-gray-900">{criticalFindings}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-orange-50 rounded-lg">
                <AlertTriangle className="w-6 h-6 text-orange-600" />
              </div>
              <div>
                <p className="text-sm text-gray-600">High</p>
                <p className="text-2xl font-bold text-gray-900">{highFindings}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="pt-6">
          <div className="space-y-4">
            {/* Search */}
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
              <Input
                placeholder="Search findings..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10"
                data-testid="search"
              />
            </div>

            {/* Severity Filter */}
            <div className="flex gap-2 flex-wrap">
              {['all', 'critical', 'high', 'medium', 'low', 'info'].map((severity) => (
                <button
                  key={severity}
                  onClick={() => setSeverityFilter(severity)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    severityFilter === severity
                      ? 'bg-indigo-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                  data-testid={`filter-${severity}`}
                >
                  {severity.charAt(0).toUpperCase() + severity.slice(1)}
                </button>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Findings List */}
      <Card>
        <CardHeader>
          <CardTitle>All Findings</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex justify-center py-12">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
            </div>
          ) : allFindings.length === 0 ? (
            <div className="text-center py-12">
              <Bug className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">No findings yet</h3>
              <p className="text-gray-500 mb-6">
                Run security scans to discover vulnerabilities
              </p>
              <Button variant="primary" onClick={() => router.push('/scans/new')}>
                Create Scan
              </Button>
            </div>
          ) : (
            <div className="space-y-3">
              {allFindings.map((finding, idx) => (
                <div
                  key={idx}
                  className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
                  onClick={() => router.push(`/scans/${finding.scanId}`)}
                  data-testid={`finding-${idx}`}
                >
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <h4 className="font-medium text-gray-900">{finding.scanName}</h4>
                      <Badge className="bg-purple-100 text-purple-800">
                        {finding.count} findings
                      </Badge>
                    </div>
                    <div className="flex items-center gap-3">
                      {finding.critical > 0 && (
                        <Badge className="bg-red-100 text-red-800">
                          {finding.critical} critical
                        </Badge>
                      )}
                      {finding.high > 0 && (
                        <Badge className="bg-orange-100 text-orange-800">
                          {finding.high} high
                        </Badge>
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
              <h3 className="font-semibold text-blue-900">About Findings</h3>
              <p className="text-sm text-blue-700 mt-1">
                Findings are security vulnerabilities discovered during scans. Click on any
                finding to view detailed information, proof of concept, and remediation guidance.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
