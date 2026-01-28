/**
 * API client for backend communication
 */

import axios, { AxiosInstance, AxiosError } from 'axios';
import type { Device, APK, Report } from '@/types/api';
import type { Scan, CreateScanRequest } from '@/types/scan';
import type { Finding, FindingFilters } from '@/types/finding';
import type { SubmitDecisionsRequest, BulkDecisionRequest } from '@/types/decision';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

/**
 * Axios instance with default config
 */
const apiClient: AxiosInstance = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * Request interceptor for auth tokens
 */
apiClient.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

/**
 * Response interceptor for error handling
 */
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      if (typeof window !== 'undefined') {
        localStorage.removeItem('access_token');
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

/**
 * Auth API client (separate base URL for auth endpoints)
 */
const authClient = axios.create({
  baseURL: `${API_BASE_URL}/api/v1/auth`,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

authClient.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

/**
 * API service
 */
export const api = {
  // ========== Authentication ==========
  async register(email: string, password: string, name: string) {
    const { data } = await authClient.post('/register', { email, password, name });
    return data;
  },

  async login(email: string, password: string) {
    const { data } = await authClient.post('/login', { email, password });
    if (typeof window !== 'undefined' && data.access_token) {
      localStorage.setItem('access_token', data.access_token);
    }
    return data;
  },

  async me() {
    const { data } = await authClient.get('/me');
    return data;
  },

  async logout() {
    if (typeof window !== 'undefined') {
      localStorage.removeItem('access_token');
      window.location.href = '/login';
    }
  },

  // ========== Health Check ==========
  async healthCheck(): Promise<{ status: string }> {
    const { data } = await apiClient.get('/health');
    return data;
  },

  // ========== Devices ==========
  async getDevices(): Promise<Device[]> {
    const { data } = await apiClient.get<Device[]>('/devices');
    return data;
  },

  async getDevice(id: string): Promise<Device> {
    const { data } = await apiClient.get<Device>(`/devices/${id}`);
    return data;
  },

  async refreshDevices(): Promise<Device[]> {
    const { data } = await apiClient.post<Device[]>('/devices/refresh');
    return data;
  },

  // ========== APKs ==========
  async getApks(): Promise<APK[]> {
    const { data } = await apiClient.get<APK[]>('/apks');
    return data;
  },

  async getApk(id: string): Promise<APK> {
    const { data } = await apiClient.get<APK>(`/apks/${id}`);
    return data;
  },

  async uploadApk(file: File): Promise<APK> {
    const formData = new FormData();
    formData.append('file', file);

    const { data } = await apiClient.post<APK>('/apks/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  async deleteApk(id: string): Promise<void> {
    await apiClient.delete(`/apks/${id}`);
  },

  // ========== Scans ==========
  async getScans(): Promise<Scan[]> {
    const { data } = await apiClient.get<Scan[]>('/scans');
    // Map nested APK/Device objects to convenience fields
    return data.map(scan => ({
      ...scan,
      apk_name: scan.apk?.package_name,
      package_name: scan.apk?.package_name,
      device_name: scan.device?.model || scan.device?.serial,
    }));
  },

  async getScan(id: string): Promise<Scan> {
    const { data } = await apiClient.get<Scan>(`/scans/${id}`);
    // Map nested APK/Device objects to convenience fields
    return {
      ...data,
      apk_name: data.apk?.package_name,
      package_name: data.apk?.package_name,
      device_name: data.device?.model || data.device?.serial,
    };
  },

  async createScan(request: CreateScanRequest): Promise<Scan> {
    const { data } = await apiClient.post<Scan>('/scans/', request);
    return data;
  },

  async startScan(id: string): Promise<Scan> {
    const { data } = await apiClient.post<Scan>(`/scans/${id}/start`);
    return data;
  },

  async pauseScan(id: string): Promise<Scan> {
    const { data } = await apiClient.post<Scan>(`/scans/${id}/pause`);
    return data;
  },

  async resumeScan(id: string): Promise<Scan> {
    const { data } = await apiClient.post<Scan>(`/scans/${id}/resume`);
    return data;
  },

  async cancelScan(id: string): Promise<Scan> {
    const { data } = await apiClient.post<Scan>(`/scans/${id}/cancel`);
    return data;
  },

  async deleteScan(id: string): Promise<void> {
    await apiClient.delete(`/scans/${id}`);
  },

  // ========== Findings ==========
  async getFindings(scanId: string, filters?: FindingFilters): Promise<Finding[]> {
    const { data } = await apiClient.get<Finding[]>(`/scans/${scanId}/findings`, {
      params: filters,
    });
    return data;
  },

  async getFinding(scanId: string, findingId: string): Promise<Finding> {
    const { data } = await apiClient.get<Finding>(
      `/scans/${scanId}/findings/${findingId}`
    );
    return data;
  },

  async updateFinding(
    scanId: string,
    findingId: string,
    updates: Partial<Finding>
  ): Promise<Finding> {
    const { data } = await apiClient.patch<Finding>(
      `/scans/${scanId}/findings/${findingId}`,
      updates
    );
    return data;
  },

  // ========== Decisions ==========
  async submitDecisions(scanId: string, request: SubmitDecisionsRequest): Promise<void> {
    await apiClient.post(`/scans/${scanId}/decisions`, request);
  },

  async applyBulkDecision(scanId: string, request: BulkDecisionRequest): Promise<void> {
    await apiClient.post(`/scans/${scanId}/decisions/bulk`, request);
  },

  // ========== Reports ==========
  async getReports(scanId: string): Promise<Report[]> {
    const { data } = await apiClient.get<Report[]>(`/scans/${scanId}/reports`);
    return data;
  },

  async downloadReport(scanId: string, format: string): Promise<Blob> {
    const { data } = await apiClient.get(`/scans/${scanId}/reports/${format}/download`, {
      responseType: 'blob',
    });
    return data;
  },
};

export default apiClient;
