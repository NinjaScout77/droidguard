/**
 * Hooks for decision submission
 */

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { SubmitDecisionsRequest, BulkDecisionRequest } from '@/types/decision';

/**
 * Submit individual decisions
 */
export function useSubmitDecisions() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      scanId,
      request,
    }: {
      scanId: string;
      request: SubmitDecisionsRequest;
    }) => api.submitDecisions(scanId, request),
    onSuccess: (_, { scanId }) => {
      queryClient.invalidateQueries({ queryKey: ['scans', scanId] });
      queryClient.invalidateQueries({ queryKey: ['findings', scanId] });
    },
  });
}

/**
 * Apply bulk decision
 */
export function useApplyBulkDecision() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      scanId,
      request,
    }: {
      scanId: string;
      request: BulkDecisionRequest;
    }) => api.applyBulkDecision(scanId, request),
    onSuccess: (_, { scanId }) => {
      queryClient.invalidateQueries({ queryKey: ['scans', scanId] });
      queryClient.invalidateQueries({ queryKey: ['findings', scanId] });
    },
  });
}
