'use client';

import React, { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { useRouter, useSearchParams } from 'next/navigation';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '@/components/ui/card';
import { AlertCircle, ArrowLeft, Play } from 'lucide-react';
import type { AutonomyLevel } from '@/types/scan';

const AUTONOMY_LEVELS: { value: AutonomyLevel; label: string; description: string }[] = [
  {
    value: 'manual',
    label: 'Manual',
    description: 'You control every step. No automated exploitation.',
  },
  {
    value: 'semi_auto',
    label: 'Semi-Automatic',
    description: 'Automated discovery with approval required for exploitation.',
  },
  {
    value: 'full_auto',
    label: 'Full Auto',
    description: 'Fully automated testing with safe, basic exploitation only.',
  },
];

const CATEGORIES = [
  { id: 'storage', label: 'Storage' },
  { id: 'network', label: 'Network' },
  { id: 'crypto', label: 'Cryptography' },
  { id: 'auth', label: 'Authentication' },
  { id: 'permissions', label: 'Permissions' },
  { id: 'webview', label: 'WebView' },
  { id: 'components', label: 'Components' },
  { id: 'native', label: 'Native Code' },
];

export default function NewScanPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const preselectedApkId = searchParams.get('apk');

  const [selectedApk, setSelectedApk] = useState<string>(preselectedApkId || '');
  const [selectedDevice, setSelectedDevice] = useState<string>('');
  const [autonomyLevel, setAutonomyLevel] = useState<AutonomyLevel>('semi_auto');
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [error, setError] = useState('');

  const { data: apks = [], isLoading: apksLoading } = useQuery({
    queryKey: ['apks'],
    queryFn: api.getApks,
  });

  const { data: devices = [], isLoading: devicesLoading } = useQuery({
    queryKey: ['devices'],
    queryFn: api.getDevices,
  });

  const createMutation = useMutation({
    mutationFn: (request: {
      apk_id: string;
      device_id: string;
      autonomy_level: AutonomyLevel;
      categories?: string[];
    }) => api.createScan(request),
    onSuccess: async (scan) => {
      try {
        // Start the scan immediately
        await api.startScan(scan.id);
      } catch {
        // Scan created but start may fail; navigate to scan page regardless
      }
      router.push(`/scans/${scan.id}`);
    },
    onError: (err: unknown) => {
      const error = err as { response?: { data?: { detail?: string } } };
      setError(error.response?.data?.detail || 'Failed to create scan');
    },
  });

  const handleCategoryToggle = (categoryId: string) => {
    setSelectedCategories((prev) =>
      prev.includes(categoryId)
        ? prev.filter((id) => id !== categoryId)
        : [...prev, categoryId]
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!selectedApk) {
      setError('Please select an APK');
      return;
    }

    if (!selectedDevice) {
      setError('Please select a device');
      return;
    }

    await createMutation.mutateAsync({
      apk_id: selectedApk,
      device_id: selectedDevice,
      autonomy_level: autonomyLevel,
      categories: selectedCategories.length > 0 ? selectedCategories : undefined,
    });
  };

  const connectedDevices = devices.filter((d) => d.status === 'connected');

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => router.push('/scans')}
          className="mb-4"
        >
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Scans
        </Button>
        <h1 className="text-3xl font-bold text-gray-900">Create New Scan</h1>
        <p className="text-gray-500 mt-1">Configure and start a new security testing scan</p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Error Message */}
        {error && (
          <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-800 text-sm">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* APK Selection */}
        <Card>
          <CardHeader>
            <CardTitle>Select APK</CardTitle>
            <CardDescription>Choose the application to test</CardDescription>
          </CardHeader>
          <CardContent>
            {apksLoading ? (
              <div className="flex justify-center py-6">
                <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-indigo-600"></div>
              </div>
            ) : apks.length === 0 ? (
              <div className="text-center py-6">
                <p className="text-gray-500 mb-4">No APKs uploaded yet</p>
                <Button
                  type="button"
                  variant="primary"
                  size="sm"
                  onClick={() => router.push('/apks/upload')}
                >
                  Upload APK
                </Button>
              </div>
            ) : (
              <div className="space-y-2">
                {apks.map((apk) => (
                  <label
                    key={apk.id}
                    className={`flex items-center gap-3 p-4 border rounded-lg cursor-pointer transition-colors ${
                      selectedApk === apk.id
                        ? 'border-indigo-500 bg-indigo-50'
                        : 'border-gray-200 hover:bg-gray-50'
                    }`}
                  >
                    <input
                      type="radio"
                      name="apk"
                      value={apk.id}
                      checked={selectedApk === apk.id}
                      onChange={(e) => setSelectedApk(e.target.value)}
                      className="w-4 h-4 text-indigo-600"
                      data-testid={`apk-${apk.id}`}
                    />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-gray-900 truncate">{apk.filename}</p>
                      <p className="text-sm text-gray-500 truncate">{apk.package_name}</p>
                    </div>
                  </label>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Device Selection */}
        <Card>
          <CardHeader>
            <CardTitle>Select Device</CardTitle>
            <CardDescription>Choose the target device for testing</CardDescription>
          </CardHeader>
          <CardContent>
            {devicesLoading ? (
              <div className="flex justify-center py-6">
                <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-indigo-600"></div>
              </div>
            ) : connectedDevices.length === 0 ? (
              <div className="text-center py-6">
                <p className="text-gray-500 mb-4">No devices connected</p>
                <Button
                  type="button"
                  variant="primary"
                  size="sm"
                  onClick={() => router.push('/devices')}
                >
                  Manage Devices
                </Button>
              </div>
            ) : (
              <div className="space-y-2">
                {connectedDevices.map((device) => (
                  <label
                    key={device.id}
                    className={`flex items-center gap-3 p-4 border rounded-lg cursor-pointer transition-colors ${
                      selectedDevice === device.id
                        ? 'border-indigo-500 bg-indigo-50'
                        : 'border-gray-200 hover:bg-gray-50'
                    }`}
                  >
                    <input
                      type="radio"
                      name="device"
                      value={device.id}
                      checked={selectedDevice === device.id}
                      onChange={(e) => setSelectedDevice(e.target.value)}
                      className="w-4 h-4 text-indigo-600"
                      data-testid={`device-${device.id}`}
                    />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-gray-900">{device.model}</p>
                      <p className="text-sm text-gray-500">
                        Android {device.android_version} • {device.serial}
                      </p>
                    </div>
                    {device.is_rooted && (
                      <span className="px-2 py-1 text-xs bg-green-100 text-green-800 rounded">
                        Rooted
                      </span>
                    )}
                  </label>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Autonomy Level */}
        <Card>
          <CardHeader>
            <CardTitle>Autonomy Level</CardTitle>
            <CardDescription>Choose how much automation you want</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {AUTONOMY_LEVELS.map((level) => (
                <label
                  key={level.value}
                  className={`flex items-start gap-3 p-4 border rounded-lg cursor-pointer transition-colors ${
                    autonomyLevel === level.value
                      ? 'border-indigo-500 bg-indigo-50'
                      : 'border-gray-200 hover:bg-gray-50'
                  }`}
                >
                  <input
                    type="radio"
                    name="autonomy"
                    value={level.value}
                    checked={autonomyLevel === level.value}
                    onChange={(e) => setAutonomyLevel(e.target.value as AutonomyLevel)}
                    className="w-4 h-4 text-indigo-600 mt-1"
                    data-testid={`autonomy-${level.value}`}
                  />
                  <div>
                    <p className="font-medium text-gray-900">{level.label}</p>
                    <p className="text-sm text-gray-600 mt-1">{level.description}</p>
                  </div>
                </label>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Categories (Optional) */}
        <Card>
          <CardHeader>
            <CardTitle>Test Categories (Optional)</CardTitle>
            <CardDescription>
              Leave empty to test all categories, or select specific ones
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              {CATEGORIES.map((category) => (
                <label
                  key={category.id}
                  className={`flex items-center gap-2 p-3 border rounded-lg cursor-pointer transition-colors ${
                    selectedCategories.includes(category.id)
                      ? 'border-indigo-500 bg-indigo-50'
                      : 'border-gray-200 hover:bg-gray-50'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={selectedCategories.includes(category.id)}
                    onChange={() => handleCategoryToggle(category.id)}
                    className="w-4 h-4 text-indigo-600 rounded"
                    data-testid={`category-${category.id}`}
                  />
                  <span className="text-sm font-medium text-gray-900">{category.label}</span>
                </label>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Actions */}
        <div className="flex gap-3">
          <Button
            type="submit"
            variant="primary"
            className="flex-1"
            loading={createMutation.isPending}
            disabled={createMutation.isPending || !selectedApk || !selectedDevice}
            data-testid="create-scan"
          >
            {createMutation.isPending ? (
              <>Creating...</>
            ) : (
              <>
                <Play className="w-4 h-4 mr-2" />
                Create & Start Scan
              </>
            )}
          </Button>
          <Button
            type="button"
            variant="secondary"
            onClick={() => router.push('/scans')}
            disabled={createMutation.isPending}
          >
            Cancel
          </Button>
        </div>
      </form>
    </div>
  );
}
