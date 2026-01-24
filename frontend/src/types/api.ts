/**
 * API response types
 */

export interface ApiResponse<T> {
  data: T;
  message?: string;
}

export interface ApiError {
  detail: string;
  code?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface WebSocketEvent<T = unknown> {
  event: string;
  data: T;
  timestamp: string;
}

export interface Device {
  id: string;
  serial: string;
  model: string;
  android_version: string;
  status: 'connected' | 'disconnected' | 'unauthorized';
  is_rooted: boolean;
  created_at: string;
}

export interface APK {
  id: string;
  filename: string;
  package_name: string;
  version_name: string;
  version_code: string;
  file_path: string;
  file_size: number;
  uploaded_at: string;
}

export interface Report {
  scan_id: string;
  format: 'markdown' | 'html' | 'pdf' | 'json';
  path: string;
  generated_at: string;
}
