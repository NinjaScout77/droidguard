/**
 * Finding-related TypeScript types matching backend models
 */

export type FindingSeverity = 'critical' | 'high' | 'medium' | 'low' | 'info';

export type FindingStatus = 'open' | 'confirmed' | 'false_positive' | 'fixed';

export type FindingCategory =
  | 'STORAGE'
  | 'PLATFORM'
  | 'NETWORK'
  | 'CRYPTO'
  | 'AUTH'
  | 'CODE'
  | 'API'
  | 'RESILIENCE';

export interface Finding {
  id: string;
  scan_id: string;
  created_at: string;

  // Core fields
  test_id: string;
  title: string;
  description?: string;
  technical_details?: string;
  category: FindingCategory;

  // Severity
  severity: FindingSeverity;
  cvss_score?: number;
  cvss_vector?: string;
  cwe_id?: string;
  owasp_category?: string;

  // Location
  affected_component?: string;
  affected_file?: string;
  affected_line?: number;

  // Walkthroughs
  detection_walkthrough?: string;
  exploitation_walkthrough?: string;
  remediation?: string;
  references?: string[];

  // Evidence
  exploitability?: {
    level: 'easy' | 'medium' | 'hard';
    prerequisites: string[];
    impact: string;
  };
  user_decision?: 'skip' | 'simple_poc' | 'offline_guide';
  poc_code?: string;
  evidence?: Record<string, unknown>;
  offline_guide?: string;

  // Metadata
  tool_sources?: string[];
  confidence: number;
  status: FindingStatus;
}

export interface FindingFilters {
  severity?: FindingSeverity[];
  category?: FindingCategory[];
  status?: FindingStatus[];
  search?: string;
}
