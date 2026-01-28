'use client';

import React from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Smartphone,
  RefreshCw,
  CheckCircle,
  XCircle,
  AlertCircle,
  Shield,
  Info,
} from 'lucide-react';

export default function DevicesPage() {
  const queryClient = useQueryClient();

  const { data: devices = [], isLoading } = useQuery({
    queryKey: ['devices'],
    queryFn: api.getDevices,
  });

  const refreshMutation = useMutation({
    mutationFn: () => api.refreshDevices(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['devices'] });
    },
  });

  const getStatusIcon = (status: string) => {
    const icons: Record<string, React.ComponentType<{ className?: string }>> = {
      connected: CheckCircle,
      disconnected: XCircle,
      unauthorized: AlertCircle,
    };
    return icons[status] || AlertCircle;
  };

  const getStatusColor = (status: string) => {
    const colors: Record<string, string> = {
      connected: 'bg-green-100 text-green-800',
      disconnected: 'bg-gray-100 text-gray-800',
      unauthorized: 'bg-yellow-100 text-yellow-800',
    };
    return colors[status] || 'bg-gray-100 text-gray-800';
  };

  const connectedDevices = devices.filter((d) => d.status === 'connected');
  const unauthorizedDevices = devices.filter((d) => d.status === 'unauthorized');
  const disconnectedDevices = devices.filter((d) => d.status === 'disconnected');

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Devices</h1>
          <p className="text-gray-500 mt-1">Manage Android devices for security testing</p>
        </div>
        <Button
          variant="primary"
          onClick={() => refreshMutation.mutate()}
          loading={refreshMutation.isPending}
          disabled={refreshMutation.isPending}
          data-testid="refresh"
        >
          <RefreshCw className="w-4 h-4 mr-2" />
          Refresh Devices
        </Button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-green-50 rounded-lg">
                <CheckCircle className="w-6 h-6 text-green-600" />
              </div>
              <div>
                <p className="text-sm text-gray-600">Connected</p>
                <p className="text-2xl font-bold text-gray-900">{connectedDevices.length}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-yellow-50 rounded-lg">
                <AlertCircle className="w-6 h-6 text-yellow-600" />
              </div>
              <div>
                <p className="text-sm text-gray-600">Unauthorized</p>
                <p className="text-2xl font-bold text-gray-900">{unauthorizedDevices.length}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-gray-50 rounded-lg">
                <XCircle className="w-6 h-6 text-gray-600" />
              </div>
              <div>
                <p className="text-sm text-gray-600">Disconnected</p>
                <p className="text-2xl font-bold text-gray-900">{disconnectedDevices.length}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Unauthorized Devices Warning */}
      {unauthorizedDevices.length > 0 && (
        <Card className="border-yellow-200 bg-yellow-50">
          <CardContent className="pt-6">
            <div className="flex items-start gap-3">
              <AlertCircle className="w-5 h-5 text-yellow-600 mt-0.5" />
              <div>
                <h3 className="font-semibold text-yellow-900">
                  {unauthorizedDevices.length} Device{unauthorizedDevices.length > 1 ? 's' : ''}{' '}
                  Need Authorization
                </h3>
                <p className="text-sm text-yellow-700 mt-1">
                  Please authorize USB debugging on these devices to enable security testing.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Connected Devices */}
      {connectedDevices.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CheckCircle className="w-5 h-5 text-green-600" />
              Connected Devices ({connectedDevices.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {connectedDevices.map((device) => {
                const StatusIcon = getStatusIcon(device.status);
                return (
                  <div
                    key={device.id}
                    className="flex items-center justify-between p-4 border rounded-lg"
                    data-testid={`device-${device.id}`}
                  >
                    <div className="flex items-center gap-4 flex-1">
                      <div className="p-3 bg-indigo-50 rounded-lg">
                        <Smartphone className="w-6 h-6 text-indigo-600" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-3 mb-1">
                          <h4 className="font-medium text-gray-900">{device.model}</h4>
                          <Badge className={getStatusColor(device.status)}>
                            <StatusIcon className="w-3 h-3 mr-1" />
                            {device.status}
                          </Badge>
                          {device.is_rooted && (
                            <Badge className="bg-green-100 text-green-800 border-green-200">
                              <Shield className="w-3 h-3 mr-1" />
                              Rooted
                            </Badge>
                          )}
                        </div>
                        <div className="flex items-center gap-4 text-sm text-gray-600">
                          <span>Android {device.android_version}</span>
                          <span className="font-mono text-xs">{device.serial}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Unauthorized Devices */}
      {unauthorizedDevices.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <AlertCircle className="w-5 h-5 text-yellow-600" />
              Unauthorized Devices ({unauthorizedDevices.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {unauthorizedDevices.map((device) => {
                const StatusIcon = getStatusIcon(device.status);
                return (
                  <div
                    key={device.id}
                    className="flex items-center justify-between p-4 border-2 border-yellow-200 bg-yellow-50 rounded-lg"
                    data-testid={`device-${device.id}`}
                  >
                    <div className="flex items-center gap-4 flex-1">
                      <div className="p-3 bg-yellow-100 rounded-lg">
                        <Smartphone className="w-6 h-6 text-yellow-600" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-3 mb-1">
                          <h4 className="font-medium text-gray-900">{device.model}</h4>
                          <Badge className={getStatusColor(device.status)}>
                            <StatusIcon className="w-3 h-3 mr-1" />
                            {device.status}
                          </Badge>
                        </div>
                        <div className="flex items-center gap-4 text-sm text-gray-600">
                          <span>Android {device.android_version}</span>
                          <span className="font-mono text-xs">{device.serial}</span>
                        </div>
                        <p className="text-sm text-yellow-700 mt-2">
                          Authorize USB debugging on the device and click Refresh
                        </p>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Disconnected Devices */}
      {disconnectedDevices.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <XCircle className="w-5 h-5 text-gray-600" />
              Disconnected Devices ({disconnectedDevices.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {disconnectedDevices.map((device) => {
                const StatusIcon = getStatusIcon(device.status);
                return (
                  <div
                    key={device.id}
                    className="flex items-center justify-between p-4 border rounded-lg opacity-60"
                    data-testid={`device-${device.id}`}
                  >
                    <div className="flex items-center gap-4 flex-1">
                      <div className="p-3 bg-gray-100 rounded-lg">
                        <Smartphone className="w-6 h-6 text-gray-400" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-3 mb-1">
                          <h4 className="font-medium text-gray-900">{device.model}</h4>
                          <Badge className={getStatusColor(device.status)}>
                            <StatusIcon className="w-3 h-3 mr-1" />
                            {device.status}
                          </Badge>
                        </div>
                        <div className="flex items-center gap-4 text-sm text-gray-600">
                          <span>Android {device.android_version}</span>
                          <span className="font-mono text-xs">{device.serial}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>
      )}

      {/* No Devices */}
      {isLoading ? (
        <div className="flex justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
        </div>
      ) : devices.length === 0 ? (
        <Card>
          <CardContent className="pt-6">
            <div className="text-center py-12">
              <Smartphone className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">No devices found</h3>
              <p className="text-gray-500 mb-6">
                Connect an Android device via USB and enable USB debugging
              </p>
              <Button
                variant="primary"
                onClick={() => refreshMutation.mutate()}
                loading={refreshMutation.isPending}
              >
                <RefreshCw className="w-4 h-4 mr-2" />
                Refresh Devices
              </Button>
            </div>
          </CardContent>
        </Card>
      ) : null}

      {/* Setup Instructions */}
      <Card className="border-blue-200 bg-blue-50">
        <CardContent className="pt-6">
          <div className="flex items-start gap-3">
            <Info className="w-5 h-5 text-blue-600 mt-0.5" />
            <div>
              <h3 className="font-semibold text-blue-900">Device Setup</h3>
              <ol className="text-sm text-blue-700 mt-2 space-y-1 list-decimal list-inside">
                <li>Enable Developer Options on your Android device</li>
                <li>Enable USB Debugging in Developer Options</li>
                <li>Connect the device via USB</li>
                <li>Authorize the computer when prompted on the device</li>
                <li>Click Refresh Devices to detect the device</li>
              </ol>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
