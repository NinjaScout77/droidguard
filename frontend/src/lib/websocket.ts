/**
 * Native WebSocket client for real-time updates
 * Compatible with FastAPI WebSocket endpoint
 */

const WS_BASE_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';

export interface WebSocketOptions {
  onConnect?: () => void;
  onDisconnect?: () => void;
  onError?: (error: Error) => void;
  onMessage?: (data: unknown) => void;
}

export type EventHandler<T = unknown> = (data: T) => void;

/**
 * WebSocket wrapper class
 */
export class ScanWebSocket {
  private ws: WebSocket | null = null;
  private scanId: string;
  private options: WebSocketOptions;
  private eventHandlers: Map<string, Set<EventHandler>> = new Map();
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectDelay = 1000;
  private reconnectTimer: NodeJS.Timeout | null = null;
  private heartbeatInterval: NodeJS.Timeout | null = null;
  private isManualClose = false;

  constructor(scanId: string, options: WebSocketOptions = {}) {
    this.scanId = scanId;
    this.options = options;
  }

  /**
   * Connect to WebSocket
   */
  connect(): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      console.warn('[WebSocket] Already connected');
      return;
    }

    this.isManualClose = false;
    const url = `${WS_BASE_URL}/ws/scans/${this.scanId}`;
    console.log('[WebSocket] Connecting to:', url);

    try {
      this.ws = new WebSocket(url);

      this.ws.onopen = () => {
        console.log('[WebSocket] Connected to scan:', this.scanId);
        this.reconnectAttempts = 0;
        this.startHeartbeat();
        this.options.onConnect?.();
      };

      this.ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          console.log('[WebSocket] Message received:', message);

          // Handle message
          if (message.type) {
            this.emit(message.type, message.data || message);
          }

          this.options.onMessage?.(message);
        } catch (error) {
          console.error('[WebSocket] Failed to parse message:', error);
        }
      };

      this.ws.onerror = (event) => {
        console.error('[WebSocket] Connection error:', event);
        const error = new Error('WebSocket connection error');
        this.options.onError?.(error);
      };

      this.ws.onclose = (event) => {
        console.log('[WebSocket] Disconnected:', event.code, event.reason);
        this.stopHeartbeat();
        this.options.onDisconnect?.();

        // Attempt reconnection if not manual close
        if (!this.isManualClose && this.reconnectAttempts < this.maxReconnectAttempts) {
          this.scheduleReconnect();
        }
      };
    } catch (error) {
      console.error('[WebSocket] Failed to create connection:', error);
      this.options.onError?.(error as Error);
    }
  }

  /**
   * Disconnect from WebSocket
   */
  disconnect(): void {
    this.isManualClose = true;
    this.stopHeartbeat();

    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }

    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  /**
   * Send message to server
   */
  send(message: unknown): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message));
    } else {
      console.warn('[WebSocket] Cannot send message, not connected');
    }
  }

  /**
   * Add event listener
   */
  on<T = unknown>(event: string, handler: EventHandler<T>): () => void {
    if (!this.eventHandlers.has(event)) {
      this.eventHandlers.set(event, new Set());
    }

    this.eventHandlers.get(event)!.add(handler as EventHandler);

    // Return cleanup function
    return () => this.off(event, handler);
  }

  /**
   * Remove event listener
   */
  off<T = unknown>(event: string, handler: EventHandler<T>): void {
    const handlers = this.eventHandlers.get(event);
    if (handlers) {
      handlers.delete(handler as EventHandler);
    }
  }

  /**
   * Emit event to all listeners
   */
  private emit(event: string, data: unknown): void {
    const handlers = this.eventHandlers.get(event);
    if (handlers) {
      handlers.forEach((handler) => {
        try {
          handler(data);
        } catch (error) {
          console.error(`[WebSocket] Error in event handler for ${event}:`, error);
        }
      });
    }
  }

  /**
   * Schedule reconnection attempt
   */
  private scheduleReconnect(): void {
    this.reconnectAttempts++;
    const delay = this.reconnectDelay * this.reconnectAttempts;

    console.log(
      `[WebSocket] Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts})`
    );

    this.reconnectTimer = setTimeout(() => {
      this.connect();
    }, delay);
  }

  /**
   * Start heartbeat to keep connection alive
   */
  private startHeartbeat(): void {
    this.stopHeartbeat();

    this.heartbeatInterval = setInterval(() => {
      if (this.ws?.readyState === WebSocket.OPEN) {
        this.send({ type: 'ping', timestamp: Date.now() });
      }
    }, 30000); // Every 30 seconds
  }

  /**
   * Stop heartbeat
   */
  private stopHeartbeat(): void {
    if (this.heartbeatInterval) {
      clearInterval(this.heartbeatInterval);
      this.heartbeatInterval = null;
    }
  }

  /**
   * Check if connected
   */
  get isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }
}

/**
 * Create WebSocket connection for a scan
 */
export function createScanSocket(
  scanId: string,
  options: WebSocketOptions = {}
): ScanWebSocket {
  const socket = new ScanWebSocket(scanId, options);
  socket.connect();
  return socket;
}

/**
 * WebSocket event types (match backend EventType enum)
 */
export const WS_EVENTS = {
  // Connection
  CONNECTED: 'connected',

  // Agent events
  AGENT_PROGRESS: 'agent_progress',
  AGENT_FAILED: 'agent_failed',

  // Finding events
  FINDING_DISCOVERED: 'finding.discovered',

  // Decision events
  USER_DECISION_REQUIRED: 'user_decision_required',
  DECISIONS_SUBMITTED: 'decisions_submitted',
  DECISION_TIMEOUT: 'decision_timeout',

  // Scan completion
  SCAN_COMPLETED: 'scan_completed',

  // Error
  ERROR: 'error',
} as const;

/**
 * Type-safe event listener helper
 */
export function onScanEvent<T>(
  socket: ScanWebSocket,
  event: string,
  handler: (data: T) => void
): () => void {
  return socket.on(event, handler);
}
