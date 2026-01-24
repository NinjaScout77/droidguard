'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { SeverityBadge } from '@/components/findings/SeverityBadge';
import { AlertTriangle, CheckCircle, FileText, XCircle } from 'lucide-react';
import { useSubmitDecisions } from '@/hooks/useDecisions';
import type { Finding } from '@/types/finding';
import type { ExploitDecision, FindingDecision } from '@/types/decision';

interface DecisionGateProps {
  scanId: string;
  findings: Finding[];
  onComplete?: () => void;
}

export function DecisionGate({ scanId, findings, onComplete }: DecisionGateProps) {
  const [decisions, setDecisions] = useState<Map<string, ExploitDecision>>(new Map());
  const submitDecisions = useSubmitDecisions();

  const handleDecision = (findingId: string, decision: ExploitDecision) => {
    setDecisions((prev) => {
      const next = new Map(prev);
      next.set(findingId, decision);
      return next;
    });
  };

  const handleSubmit = async () => {
    const decisionList: FindingDecision[] = Array.from(decisions.entries()).map(
      ([finding_id, decision]) => ({
        finding_id,
        decision,
      })
    );

    await submitDecisions.mutateAsync({
      scanId,
      request: { decisions: decisionList },
    });

    onComplete?.();
  };

  const allDecided = findings.every((f) => decisions.has(f.id));
  const approvedCount = Array.from(decisions.values()).filter(
    (d) => d === 'simple_poc' || d === 'offline_guide'
  ).length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <Card className="border-yellow-200 bg-yellow-50">
        <CardHeader>
          <div className="flex items-center gap-3">
            <AlertTriangle className="h-6 w-6 text-yellow-600" />
            <div>
              <CardTitle>Decision Gate: User Approval Required</CardTitle>
              <CardDescription className="text-yellow-800">
                The scan has identified {findings.length} exploitable findings. Please review
                and decide which findings to exploit.
              </CardDescription>
            </div>
          </div>
        </CardHeader>
      </Card>

      {/* Bulk Actions */}
      <div className="flex items-center justify-between">
        <div className="text-sm text-gray-600">
          {decisions.size} of {findings.length} decided • {approvedCount} approved for exploitation
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              const skipAll = new Map<string, ExploitDecision>();
              findings.forEach((f) => skipAll.set(f.id, 'skip'));
              setDecisions(skipAll);
            }}
          >
            Skip All
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              const approveAll = new Map<string, ExploitDecision>();
              findings.forEach((f) => approveAll.set(f.id, 'simple_poc'));
              setDecisions(approveAll);
            }}
          >
            Approve All (PoC)
          </Button>
        </div>
      </div>

      {/* Findings List */}
      <div className="space-y-4">
        {findings.map((finding) => {
          const decision = decisions.get(finding.id);

          return (
            <Card key={finding.id}>
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="space-y-2 flex-1">
                    <div className="flex items-center gap-3">
                      <SeverityBadge severity={finding.severity} />
                      <Badge variant="outline">{finding.category}</Badge>
                    </div>
                    <CardTitle className="text-lg">{finding.title}</CardTitle>
                    <CardDescription>{finding.description}</CardDescription>
                    {finding.exploitability && (
                      <div className="text-sm space-y-1">
                        <p className="text-gray-600">
                          <strong>Exploitability:</strong> {finding.exploitability.level}
                        </p>
                        <p className="text-gray-600">
                          <strong>Impact:</strong> {finding.exploitability.impact}
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-2">
                  <Button
                    size="sm"
                    variant={decision === 'skip' ? 'default' : 'outline'}
                    onClick={() => handleDecision(finding.id, 'skip')}
                  >
                    <XCircle className="h-4 w-4 mr-2" />
                    Skip
                  </Button>
                  <Button
                    size="sm"
                    variant={decision === 'simple_poc' ? 'default' : 'outline'}
                    onClick={() => handleDecision(finding.id, 'simple_poc')}
                  >
                    <CheckCircle className="h-4 w-4 mr-2" />
                    Simple PoC
                  </Button>
                  <Button
                    size="sm"
                    variant={decision === 'offline_guide' ? 'default' : 'outline'}
                    onClick={() => handleDecision(finding.id, 'offline_guide')}
                  >
                    <FileText className="h-4 w-4 mr-2" />
                    Offline Guide
                  </Button>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Submit Button */}
      <div className="flex justify-end">
        <Button
          size="lg"
          disabled={!allDecided || submitDecisions.isPending}
          onClick={handleSubmit}
        >
          {submitDecisions.isPending ? 'Submitting...' : 'Submit Decisions & Continue Scan'}
        </Button>
      </div>
    </div>
  );
}
