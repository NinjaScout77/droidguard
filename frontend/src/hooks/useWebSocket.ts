/**
 * WebSocket hooks for real-time scan updates
 */

import { useEffect, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { Socket } from 'socket.io-client';
import { createScanSocket, WS_EVENTS, onScanEvent } from '@/lib/websocket';
import type { ScanProgressEvent } from '@/types/scan';
import type { Finding } from '@/types/finding';
import type { DecisionGateEvent } from '@/types/decision';

export interface ScanWebSocketState {
  connected: boolean;
  progress: number;
  state: string | null;
  findings: Finding[];
  decisionGateActive: boolean;
  error: string | null;
}

/**
 * WebSocket hook for scan real-time updates
 */
export function useScanWebSocket(scanId: string) {
  const queryClient = useQueryClient();
  const [socket, setSocket] = useState<Socket | null>(null);
  const [state, setState] = useState<ScanWebSocketState>({
    connected: false,
    progress: 0,
    state: null,
    findings: [],
    decisionGateActive: false,
    error: null,
  });

  useEffect(() => {
    if (!scanId) return;

    // Create socket connection
    const newSocket = createScanSocket(scanId, {
      onConnect: () => {
        setState((prev) => ({ ...prev, connected: true, error: null }));
      },
      onDisconnect: () => {
        setState((prev) => ({ ...prev, connected: false }));
      },
      onError: (error) => {
        setState((prev) => ({ ...prev, error: error.message }));
      },
    });

    setSocket(newSocket);

    // Cleanup
    return () => {
      newSocket.disconnect();
    };
  }, [scanId]);

  // Listen to scan progress events
  useEffect(() => {
    if (!socket) return;

    const unsubProgress = onScanEvent<ScanProgressEvent>(
      socket,
      WS_EVENTS.SCAN_PROGRESS,
      (data) => {
        setState((prev) => ({
          ...prev,
          progress: data.progress,
          state: data.state,
        }));
      }
    );

    const unsubStateChanged = onScanEvent<{ state: string }>(
      socket,
      WS_EVENTS.SCAN_STATE_CHANGED,
      (data) => {
        setState((prev) => ({ ...prev, state: data.state }));
        // Invalidate scan query to get latest data
        queryClient.invalidateQueries({ queryKey: ['scans', scanId] });
      }
    );

    return () => {
      unsubProgress();
      unsubStateChanged();
    };
  }, [socket, scanId, queryClient]);

  // Listen to finding discovery events
  useEffect(() => {
    if (!socket) return;

    const unsubFinding = onScanEvent<{ finding: Finding }>(
      socket,
      WS_EVENTS.FINDING_DISCOVERED,
      (data) => {
        setState((prev) => ({
          ...prev,
          findings: [...prev.findings, data.finding],
        }));
        // Invalidate findings query
        queryClient.invalidateQueries({ queryKey: ['findings', scanId] });
      }
    );

    return unsubFinding;
  }, [socket, scanId, queryClient]);

  // Listen to decision gate events
  useEffect(() => {
    if (!socket) return;

    const unsubDecisionGate = onScanEvent<DecisionGateEvent>(
      socket,
      WS_EVENTS.DECISION_GATE_ENTERED,
      () => {
        setState((prev) => ({
          ...prev,
          decisionGateActive: true,
        }));
        // Invalidate to get pending findings
        queryClient.invalidateQueries({ queryKey: ['findings', scanId] });
      }
    );

    const unsubDecisionProcessed = onScanEvent<Record<string, never>>(
      socket,
      WS_EVENTS.DECISION_PROCESSED,
      () => {
        setState((prev) => ({
          ...prev,
          decisionGateActive: false,
        }));
      }
    );

    return () => {
      unsubDecisionGate();
      unsubDecisionProcessed();
    };
  }, [socket, scanId, queryClient]);

  // Listen to completion events
  useEffect(() => {
    if (!socket) return;

    const unsubCompleted = onScanEvent<Record<string, never>>(
      socket,
      WS_EVENTS.SCAN_COMPLETED,
      () => {
        queryClient.invalidateQueries({ queryKey: ['scans', scanId] });
        queryClient.invalidateQueries({ queryKey: ['findings', scanId] });
      }
    );

    const unsubFailed = onScanEvent<{ error: string }>(
      socket,
      WS_EVENTS.SCAN_FAILED,
      (data) => {
        setState((prev) => ({ ...prev, error: data.error }));
        queryClient.invalidateQueries({ queryKey: ['scans', scanId] });
      }
    );

    return () => {
      unsubCompleted();
      unsubFailed();
    };
  }, [socket, scanId, queryClient]);

  return state;
}
