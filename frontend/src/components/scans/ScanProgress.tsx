'use client';

import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import type { ScanState } from '@/types/scan';

interface ScanProgressProps {
  currentState: ScanState;
  progress: number;
}

const SCAN_PHASES: Array<{ state: ScanState; label: string }> = [
  { state: 'initializing', label: 'Initialize' },
  { state: 'recon', label: 'Recon' },
  { state: 'attack', label: 'Attack' },
  { state: 'decision_gate', label: 'Decision' },
  { state: 'exploit', label: 'Exploit' },
  { state: 'report', label: 'Report' },
  { state: 'completed', label: 'Complete' },
];

export function ScanProgress({ currentState, progress }: ScanProgressProps) {
  const currentPhaseIndex = SCAN_PHASES.findIndex((p) => p.state === currentState);

  return (
    <div className="space-y-4">
      {/* Progress Bar */}
      <div>
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm font-medium">Scan Progress</span>
          <span className="text-sm text-gray-500">{Math.round(progress)}%</span>
        </div>
        <Progress value={progress} className="h-2" />
      </div>

      {/* Phase Indicators */}
      <div className="flex items-center justify-between">
        {SCAN_PHASES.map((phase, index) => {
          const isActive = index === currentPhaseIndex;
          const isCompleted = index < currentPhaseIndex;
          const isFuture = index > currentPhaseIndex;

          return (
            <div key={phase.state} className="flex flex-col items-center gap-2">
              <div
                className={cn(
                  'h-10 w-10 rounded-full flex items-center justify-center text-xs font-medium border-2',
                  {
                    'bg-blue-600 text-white border-blue-600': isActive,
                    'bg-green-600 text-white border-green-600': isCompleted,
                    'bg-white text-gray-400 border-gray-200': isFuture,
                  }
                )}
              >
                {isCompleted ? '✓' : index + 1}
              </div>
              <span className={cn('text-xs', {
                'text-blue-600 font-medium': isActive,
                'text-green-600': isCompleted,
                'text-gray-400': isFuture,
              })}>
                {phase.label}
              </span>
            </div>
          );
        })}
      </div>

      {/* Current State Badge */}
      <div className="flex items-center justify-center">
        <Badge variant="outline" className="text-blue-600 border-blue-200">
          Current: {currentState.replace('_', ' ').toUpperCase()}
        </Badge>
      </div>
    </div>
  );
}
