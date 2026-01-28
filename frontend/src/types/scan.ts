/**
 * Scan-related TypeScript types matching backend models
 */

export type ScanStatus =
  | 'pending'
  | 'running'
  | 'paused'
  | 'completed'
  | 'failed'
  | 'cancelled';

export type AutonomyLevel = 'manual' | 'guided' | 'semi_auto' | 'full_auto';

export type ScanState =
  | 'initializing'
  | 'queued'
  | 'recon'
  | 'attack'
  | 'decision_gate'
  | 'exploit'
  | 'report'
  | 'completed'
  | 'failed'
  | 'cancelled'
  | 'paused'
  | 'resuming';

export interface APKSummary {
  id: string;
  package_name: string;
  version_name?: string;
  file_size: number;
}

export interface DeviceSummary {
  id: string;
  serial: string;
  model?: string;
  android_version?: string;
  is_rooted: boolean;
}

export interface Scan {
  id: string;
  started_at?: string;  // Backend field name (not created_at)
  completed_at?: string;

  // APK info
  apk_id: string;
  apk?: APKSummary;  // Nested APK object from backend

  // Computed convenience fields from nested apk object
  apk_name?: string;
  package_name?: string;

  // Device info
  device_id: string;
  device?: DeviceSummary;  // Nested device object from backend

  // Computed convenience field from nested device object
  device_name?: string;

  // Config
  autonomy_level: AutonomyLevel;
  categories: string[];
  config: Record<string, unknown>;

  // Status
  status: ScanStatus;
  current_phase?: string;  // Backend returns current_phase, not current_state
  progress: number;

  // User/Team
  started_by: string;
  team_id?: string;
  build_type?: string;
  attack_surface?: Record<string, unknown>;

  // Stats (optional - may need to compute from findings)
  findings_count?: number;
  critical_count?: number;
  high_count?: number;

  // Error info
  error_message?: string;  // Backend returns error_message, not error
}

export interface CreateScanRequest {
  apk_id: string;
  device_id: string;
  autonomy_level: AutonomyLevel;
  categories?: string[];
  config?: Record<string, unknown>;
}

export interface ScanProgressEvent {
  scan_id: string;
  state: ScanState;
  progress: number;
  message?: string;
  agent?: string;
}

export interface ScanMetrics {
  total_findings: number;
  by_severity: {
    critical: number;
    high: number;
    medium: number;
    low: number;
    info: number;
  };
  by_category: Record<string, number>;
  execution_time_seconds: number;
}
