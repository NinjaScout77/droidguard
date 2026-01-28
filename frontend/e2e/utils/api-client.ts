import axios, { AxiosInstance, AxiosResponse } from 'axios';
import FormData from 'form-data';
import fs from 'fs';
import path from 'path';

export class APIClient {
  private client: AxiosInstance;
  private token: string | null = null;

  constructor(baseURL: string = 'http://localhost:8000') {
    this.client = axios.create({
      baseURL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Add request interceptor for auth token
    this.client.interceptors.request.use((config) => {
      if (this.token) {
        config.headers.Authorization = `Bearer ${this.token}`;
      }
      console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`);
      return config;
    });

    // Add response interceptor for logging
    this.client.interceptors.response.use(
      (response) => {
        console.log(`[API] Response: ${response.status}`);
        return response;
      },
      (error) => {
        console.error(`[API] Error: ${error.response?.status} - ${error.message}`);
        throw error;
      }
    );
  }

  setToken(token: string) {
    this.token = token;
  }

  clearToken() {
    this.token = null;
  }

  // File upload helper
  async uploadFile(url: string, filePath: string, fieldName = 'file'): Promise<AxiosResponse> {
    const form = new FormData();
    form.append(fieldName, fs.createReadStream(filePath), {
      filename: path.basename(filePath),
    });

    return this.client.post(url, form, {
      headers: {
        ...form.getHeaders(),
      },
    });
  }

  // Authentication
  async register(email: string, password: string, name: string): Promise<AxiosResponse> {
    return this.client.post('/api/v1/auth/register', { email, password, name });
  }

  async login(email: string, password: string): Promise<AxiosResponse> {
    const response = await this.client.post('/api/v1/auth/login', { email, password });
    if (response.data.access_token) {
      this.setToken(response.data.access_token);
    }
    return response;
  }

  async getMe(): Promise<AxiosResponse> {
    return this.client.get('/api/v1/auth/me');
  }

  // APK Management
  async uploadAPK(filePath: string): Promise<AxiosResponse> {
    return this.uploadFile('/api/v1/apks/upload', filePath, 'file');
  }

  async listAPKs(): Promise<AxiosResponse> {
    return this.client.get('/api/v1/apks/');
  }

  async getAPK(id: string): Promise<AxiosResponse> {
    return this.client.get(`/api/v1/apks/${id}`);
  }

  async deleteAPK(id: string): Promise<AxiosResponse> {
    return this.client.delete(`/api/v1/apks/${id}`);
  }

  // Device Management
  async registerDevice(deviceId: string, deviceName: string, adbId: string): Promise<AxiosResponse> {
    return this.client.post('/api/v1/devices/', {
      device_id: deviceId,
      device_name: deviceName,
      adb_id: adbId,
    });
  }

  async listDevices(): Promise<AxiosResponse> {
    return this.client.get('/api/v1/devices/');
  }

  async getDevice(id: string): Promise<AxiosResponse> {
    return this.client.get(`/api/v1/devices/${id}`);
  }

  // Scan Management
  async createScan(apkId: string, deviceId: string, autonomyLevel = 'supervised'): Promise<AxiosResponse> {
    return this.client.post('/api/v1/scans/', {
      apk_id: apkId,
      device_id: deviceId,
      autonomy_level: autonomyLevel,
    });
  }

  async listScans(): Promise<AxiosResponse> {
    return this.client.get('/api/v1/scans/');
  }

  async getScan(id: string): Promise<AxiosResponse> {
    return this.client.get(`/api/v1/scans/${id}`);
  }

  async startScan(id: string): Promise<AxiosResponse> {
    return this.client.post(`/api/v1/scans/${id}/start`);
  }

  async pauseScan(id: string): Promise<AxiosResponse> {
    return this.client.post(`/api/v1/scans/${id}/pause`);
  }

  async cancelScan(id: string): Promise<AxiosResponse> {
    return this.client.post(`/api/v1/scans/${id}/cancel`);
  }

  // Findings
  async listFindings(scanId?: string): Promise<AxiosResponse> {
    const params = scanId ? { scan_id: scanId } : {};
    return this.client.get('/api/v1/findings/', { params });
  }

  async getFinding(id: string): Promise<AxiosResponse> {
    return this.client.get(`/api/v1/findings/${id}`);
  }

  async filterFindings(filters: any): Promise<AxiosResponse> {
    return this.client.post('/api/v1/findings/filter', filters);
  }

  // Decisions
  async getPendingDecisions(): Promise<AxiosResponse> {
    return this.client.get('/api/v1/decisions/pending');
  }

  async submitDecision(decisionId: string, action: 'approve' | 'reject', reason?: string): Promise<AxiosResponse> {
    return this.client.post(`/api/v1/decisions/${decisionId}/submit`, {
      action,
      reason,
    });
  }

  // Reports
  async listReports(scanId?: string): Promise<AxiosResponse> {
    const params = scanId ? { scan_id: scanId } : {};
    return this.client.get('/api/v1/reports/', { params });
  }

  async generateReport(scanId: string, format: 'pdf' | 'html' | 'markdown' = 'html'): Promise<AxiosResponse> {
    return this.client.post('/api/v1/reports/generate', {
      scan_id: scanId,
      format,
    });
  }

  async downloadReport(reportId: string): Promise<AxiosResponse> {
    return this.client.get(`/api/v1/reports/${reportId}/download`, {
      responseType: 'blob',
    });
  }

  // Health & Status
  async healthCheck(): Promise<AxiosResponse> {
    return this.client.get('/health');
  }

  async getStatus(): Promise<AxiosResponse> {
    return this.client.get('/api/v1/status');
  }
}
