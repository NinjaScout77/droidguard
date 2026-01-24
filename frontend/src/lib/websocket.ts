/**
 * WebSocket client for real-time updates
 */

import { io, Socket } from 'socket.io-client';
// import type { WebSocketEvent } from '@/types/api';

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';

export interface WebSocketOptions {
  onConnect?: () => void;
  onDisconnect?: () => void;
  onError?: (error: Error) => void;
}

/**
 * Create WebSocket connection for a scan
 */
export function createScanSocket(
  scanId: string,
  options: WebSocketOptions = {}
): Socket {
  const socket = io(WS_URL, {
    query: { scan_id: scanId },
    transports: ['websocket'],
    reconnection: true,
    reconnectionDelay: 1000,
    reconnectionAttempts: 5,
  });

  // Connection events
  socket.on('connect', () => {
    console.log('[WebSocket] Connected to scan:', scanId);
    options.onConnect?.();
  });

  socket.on('disconnect', () => {
    console.log('[WebSocket] Disconnected from scan:', scanId);
    options.onDisconnect?.();
  });

  socket.on('connect_error', (error) => {
    console.error('[WebSocket] Connection error:', error);
    options.onError?.(error);
  });

  return socket;
}

/**
 * WebSocket event types
 */
export const WS_EVENTS = {
  // Scan events (match backend event names)
  SCAN_STARTED: 'scan_started',
  SCAN_PROGRESS: 'scan.progress',
  SCAN_STATE_CHANGED: 'state_changed',
  SCAN_COMPLETED: 'scan_completed',
  SCAN_FAILED: 'scan_failed',
  SCAN_PAUSED: 'scan_paused',
  SCAN_RESUMED: 'scan_resumed',
  SCAN_CANCELLED: 'scan_cancelled',

  // Agent events
  AGENT_INITIALIZED: 'agent_initialized',
  AGENT_STARTED: 'agent_started',
  AGENT_PROGRESS: 'agent_progress',
  AGENT_COMPLETED: 'agent_completed',
  AGENT_FAILED: 'agent_failed',

  // Finding events
  FINDING_DISCOVERED: 'finding.discovered',
  FINDING_UPDATED: 'finding.updated',

  // Decision Gate events
  DECISION_GATE_ENTERED: 'decision_gate_entered',
  DECISION_SUBMITTED: 'decision.submitted',
  DECISION_PROCESSED: 'decision.processed',

  // Report events
  REPORT_PROGRESS: 'report_progress',
  REPORT_COMPLETED: 'report_completed',
  REPORT_FAILED: 'report_failed',
} as const;

/**
 * Type-safe event listener
 */
export function onScanEvent<T>(
  socket: Socket,
  event: string,
  handler: (data: T) => void
): () => void {
  socket.on(event, handler);

  // Return cleanup function
  return () => socket.off(event, handler);
}
