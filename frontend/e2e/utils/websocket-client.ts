import WebSocket from 'ws';

export class WebSocketClient {
  private ws: WebSocket | null = null;
  private messages: any[] = [];
  private connected = false;

  async connect(scanId: string, token: string): Promise<void> {
    return new Promise((resolve, reject) => {
      const wsUrl = `ws://localhost:8000/ws/scan/${scanId}?token=${token}`;
      console.log(`[WebSocket] Connecting to ${wsUrl}`);

      this.ws = new WebSocket(wsUrl);

      this.ws.on('open', () => {
        console.log('[WebSocket] Connected');
        this.connected = true;
        resolve();
      });

      this.ws.on('message', (data: WebSocket.Data) => {
        try {
          const message = JSON.parse(data.toString());
          console.log('[WebSocket] Message received:', message.type);
          this.messages.push(message);
        } catch (error) {
          console.error('[WebSocket] Failed to parse message:', error);
        }
      });

      this.ws.on('error', (error) => {
        console.error('[WebSocket] Error:', error);
        reject(error);
      });

      this.ws.on('close', () => {
        console.log('[WebSocket] Disconnected');
        this.connected = false;
      });

      // Timeout after 5 seconds
      setTimeout(() => {
        if (!this.connected) {
          reject(new Error('WebSocket connection timeout'));
        }
      }, 5000);
    });
  }

  disconnect(): void {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
      this.connected = false;
    }
  }

  getMessages(type?: string): any[] {
    if (type) {
      return this.messages.filter((msg) => msg.type === type);
    }
    return this.messages;
  }

  clearMessages(): void {
    this.messages = [];
  }

  async waitForMessage(type: string, timeout = 30000): Promise<any> {
    const startTime = Date.now();

    return new Promise((resolve, reject) => {
      const checkMessages = () => {
        const message = this.messages.find((msg) => msg.type === type);

        if (message) {
          console.log(`[WebSocket] Found message type: ${type}`);
          resolve(message);
          return;
        }

        if (Date.now() - startTime > timeout) {
          reject(new Error(`Timeout waiting for message type: ${type}`));
          return;
        }

        setTimeout(checkMessages, 100);
      };

      checkMessages();
    });
  }

  isConnected(): boolean {
    return this.connected;
  }
}
