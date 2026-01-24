/**
 * Hooks for finding operations
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { Finding, FindingFilters } from '@/types/finding';

/**
 * Get findings for a scan
 */
export function useFindings(scanId: string, filters?: FindingFilters) {
  return useQuery({
    queryKey: ['findings', scanId, filters],
    queryFn: () => api.getFindings(scanId, filters),
    enabled: !!scanId,
  });
}

/**
 * Get single finding
 */
export function useFinding(scanId: string, findingId: string) {
  return useQuery({
    queryKey: ['findings', scanId, findingId],
    queryFn: () => api.getFinding(scanId, findingId),
    enabled: !!scanId && !!findingId,
  });
}

/**
 * Update finding
 */
export function useUpdateFinding() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      scanId,
      findingId,
      updates,
    }: {
      scanId: string;
      findingId: string;
      updates: Partial<Finding>;
    }) => api.updateFinding(scanId, findingId, updates),
    onSuccess: (_, { scanId, findingId }) => {
      queryClient.invalidateQueries({ queryKey: ['findings', scanId] });
      queryClient.invalidateQueries({ queryKey: ['findings', scanId, findingId] });
    },
  });
}
