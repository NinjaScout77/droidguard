/**
 * Hooks for scan operations
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { CreateScanRequest } from '@/types/scan';

/**
 * Get all scans
 */
export function useScans() {
  return useQuery({
    queryKey: ['scans'],
    queryFn: () => api.getScans(),
    refetchInterval: 5000, // Poll every 5 seconds for active scans
  });
}

/**
 * Get single scan
 */
export function useScan(scanId: string) {
  return useQuery({
    queryKey: ['scans', scanId],
    queryFn: () => api.getScan(scanId),
    enabled: !!scanId,
    refetchInterval: (query) => {
      // Poll more frequently if scan is running
      if (query.state.data?.status === 'running') return 2000;
      return false;
    },
  });
}

/**
 * Create new scan
 */
export function useCreateScan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (request: CreateScanRequest) => api.createScan(request),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['scans'] });
    },
  });
}

/**
 * Start scan
 */
export function useStartScan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (scanId: string) => api.startScan(scanId),
    onSuccess: (_, scanId) => {
      queryClient.invalidateQueries({ queryKey: ['scans', scanId] });
      queryClient.invalidateQueries({ queryKey: ['scans'] });
    },
  });
}

/**
 * Pause scan
 */
export function usePauseScan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (scanId: string) => api.pauseScan(scanId),
    onSuccess: (_, scanId) => {
      queryClient.invalidateQueries({ queryKey: ['scans', scanId] });
    },
  });
}

/**
 * Resume scan
 */
export function useResumeScan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (scanId: string) => api.resumeScan(scanId),
    onSuccess: (_, scanId) => {
      queryClient.invalidateQueries({ queryKey: ['scans', scanId] });
    },
  });
}

/**
 * Cancel scan
 */
export function useCancelScan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (scanId: string) => api.cancelScan(scanId),
    onSuccess: (_, scanId) => {
      queryClient.invalidateQueries({ queryKey: ['scans', scanId] });
    },
  });
}

/**
 * Delete scan
 */
export function useDeleteScan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (scanId: string) => api.deleteScan(scanId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['scans'] });
    },
  });
}
