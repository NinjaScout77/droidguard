/**
 * Decision Gate types
 */

export type ExploitDecision = 'skip' | 'simple_poc' | 'offline_guide';

export interface FindingDecision {
  finding_id: string;
  decision: ExploitDecision;
  rationale?: string;
}

export interface SubmitDecisionsRequest {
  decisions: FindingDecision[];
}

export interface BulkDecisionRequest {
  action: 'approve_all' | 'skip_all';
  severity_filter?: string[];
  category_filter?: string[];
}

export interface DecisionGateEvent {
  scan_id: string;
  findings: Array<{
    id: string;
    title: string;
    severity: string;
    category: string;
    exploitability?: {
      level: string;
      prerequisites: string[];
      impact: string;
    };
  }>;
}
