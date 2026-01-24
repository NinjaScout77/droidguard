# DroidGuard AI v2.0 - Frontend Specification

## Document Metadata
```yaml
Version: 2.0.0
Last Updated: 2026-01-23
Status: APPROVED
Dependencies: API_SPEC.md, REQUIREMENTS.md
```

---

## 1. TECHNOLOGY STACK

```yaml
Framework: React 18
Language: TypeScript (strict mode)
Build Tool: Vite
Styling: TailwindCSS + shadcn/ui
State Management: Zustand
Server State: TanStack Query (React Query)
Routing: React Router v6
WebSocket: Native WebSocket API
Icons: Lucide React
Charts: Recharts
Terminal: xterm.js (for device console)
Video: MSE API (for device streaming)
```

---

## 2. PAGE STRUCTURE

```
/                       → Dashboard (scan overview)
/login                  → Login page
/register               → Registration page
/devices                → Device management
/devices/:id            → Device details + stream
/scans                  → Scan list
/scans/new              → New scan wizard
/scans/:id              → Scan details + progress
/scans/:id/decisions    → User decision gate (CRITICAL)
/findings               → All findings
/findings/:id           → Finding details
/reports                → Report list
/reports/:id            → Report viewer
/team                   → Team management
/settings               → User settings
```

---

## 3. KEY COMPONENTS

### 3.1 New Scan Wizard

**Purpose:** Configure and start a new security scan

**Steps:**
1. Select APK (upload or choose existing)
2. Select Device
3. Configure Scan Settings
4. Review & Start

```tsx
// File: frontend/src/pages/scans/NewScanWizard.tsx

interface ScanConfig {
  apkId: string | null;
  deviceId: string;
  autonomyLevel: 'manual' | 'guided' | 'semi_auto' | 'full_auto';
  buildType: 'development' | 'staging' | 'production' | 'custom';
  categories: string[];
  config: {
    exploitationEnabled: boolean;
    apiTestingEnabled: boolean;
    binaryAnalysisEnabled: boolean;
    skipTests: string[];
  };
}

// Step 3: Scan Settings
const ScanSettingsStep = () => {
  return (
    <div className="space-y-6">
      {/* Autonomy Level */}
      <div>
        <Label>Autonomy Level</Label>
        <RadioGroup value={config.autonomyLevel} onChange={setAutonomyLevel}>
          <RadioItem value="manual">
            <div>
              <span className="font-medium">Manual</span>
              <p className="text-sm text-muted">Agent suggests, you execute everything</p>
            </div>
          </RadioItem>
          <RadioItem value="guided">
            <div>
              <span className="font-medium">Guided</span>
              <p className="text-sm text-muted">Agent executes with approval at each step</p>
            </div>
          </RadioItem>
          <RadioItem value="semi_auto" default>
            <div>
              <span className="font-medium">Semi-Autonomous</span>
              <p className="text-sm text-muted">Agent runs tests, stops at exploitation gate</p>
            </div>
          </RadioItem>
          <RadioItem value="full_auto">
            <div>
              <span className="font-medium">Full Autonomous</span>
              <p className="text-sm text-muted">Agent runs everything, reports at end</p>
            </div>
          </RadioItem>
        </RadioGroup>
      </div>

      {/* Build Type */}
      <div>
        <Label>Build Type</Label>
        <Select value={config.buildType} onChange={setBuildType}>
          <SelectItem value="development">
            Development (skip hardening tests)
          </SelectItem>
          <SelectItem value="staging">
            Staging (auto-detect hardening)
          </SelectItem>
          <SelectItem value="production">
            Production (full testing)
          </SelectItem>
          <SelectItem value="custom">
            Custom (define manually)
          </SelectItem>
        </Select>
      </div>

      {/* Categories */}
      <div>
        <Label>Test Categories</Label>
        <div className="grid grid-cols-3 gap-2">
          {CATEGORIES.map(cat => (
            <Checkbox
              key={cat.id}
              checked={config.categories.includes(cat.id)}
              onCheckedChange={() => toggleCategory(cat.id)}
            >
              <span>{cat.name}</span>
              <Badge variant="outline">{cat.testCount} tests</Badge>
            </Checkbox>
          ))}
        </div>
        <div className="flex gap-2 mt-2">
          <Button variant="outline" size="sm" onClick={selectAll}>Select All</Button>
          <Button variant="outline" size="sm" onClick={selectQuickScan}>Quick Scan</Button>
          <Button variant="outline" size="sm" onClick={selectBugBounty}>Bug Bounty Mode</Button>
        </div>
      </div>
    </div>
  );
};
```

### 3.2 User Decision Gate (CRITICAL COMPONENT)

**Purpose:** Display findings after detection phase and collect user decisions on exploitation

```tsx
// File: frontend/src/pages/scans/DecisionGate.tsx

interface FindingDecision {
  findingId: string;
  decision: 'skip' | 'simple_poc' | 'offline_guide';
}

const DecisionGatePage = () => {
  const { scanId } = useParams();
  const { data: pendingDecisions } = useQuery(['decisions', scanId], fetchPendingDecisions);
  const [decisions, setDecisions] = useState<Record<string, string>>({});
  const submitMutation = useMutation(submitDecisions);

  return (
    <div className="container mx-auto py-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold">Exploitation Decision Required</h1>
        <p className="text-muted-foreground">
          Detection phase complete. Review findings and select exploitation actions.
        </p>
        
        {/* Timeout Warning */}
        <Alert variant="warning" className="mt-4">
          <Clock className="h-4 w-4" />
          <AlertTitle>Decision Required</AlertTitle>
          <AlertDescription>
            Timeout in <CountdownTimer until={pendingDecisions.timeoutAt} />.
            Scan will auto-skip exploitation if no response.
          </AlertDescription>
        </Alert>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-5 gap-4 mb-8">
        <StatCard label="Total" value={pendingDecisions.findings.length} />
        <StatCard label="Critical" value={bySeverity.critical} className="text-red-500" />
        <StatCard label="High" value={bySeverity.high} className="text-orange-500" />
        <StatCard label="Medium" value={bySeverity.medium} className="text-yellow-500" />
        <StatCard label="Exploitable" value={exploitableCount} className="text-purple-500" />
      </div>

      {/* Bulk Actions */}
      <div className="flex gap-4 mb-6 p-4 bg-muted rounded-lg">
        <span className="font-medium">Bulk Actions:</span>
        <Button variant="outline" size="sm" onClick={() => bulkAction('simple_poc', 'critical')}>
          PoC All Critical
        </Button>
        <Button variant="outline" size="sm" onClick={() => bulkAction('simple_poc', 'high')}>
          PoC All High
        </Button>
        <Button variant="outline" size="sm" onClick={() => bulkAction('skip', 'all')}>
          Skip All
        </Button>
        <Button variant="outline" size="sm" onClick={() => bulkAction('simple_poc', 'exploitable')}>
          PoC All Exploitable
        </Button>
      </div>

      {/* Findings List */}
      <div className="space-y-4">
        {pendingDecisions.findings.map(finding => (
          <FindingDecisionCard
            key={finding.id}
            finding={finding}
            decision={decisions[finding.id]}
            onDecisionChange={(decision) => setDecision(finding.id, decision)}
          />
        ))}
      </div>

      {/* Submit */}
      <div className="fixed bottom-0 left-0 right-0 p-4 bg-background border-t">
        <div className="container mx-auto flex justify-between items-center">
          <div>
            <span className="font-medium">{Object.keys(decisions).length}</span>
            <span className="text-muted-foreground"> of {pendingDecisions.findings.length} decisions made</span>
          </div>
          <Button 
            onClick={handleSubmit}
            disabled={Object.keys(decisions).length === 0}
          >
            Continue to Exploitation
          </Button>
        </div>
      </div>
    </div>
  );
};

// Individual Finding Decision Card
const FindingDecisionCard = ({ finding, decision, onDecisionChange }) => {
  return (
    <Card className={cn(
      "p-4",
      decision && "border-primary"
    )}>
      <div className="flex gap-4">
        {/* Severity Badge */}
        <div>
          <SeverityBadge severity={finding.severity} />
        </div>

        {/* Finding Info */}
        <div className="flex-1">
          <h3 className="font-medium">{finding.title}</h3>
          <p className="text-sm text-muted-foreground">{finding.description}</p>
          
          <div className="flex gap-4 mt-2 text-sm">
            <span>Category: {finding.category}</span>
            <span>CVSS: {finding.cvssScore}</span>
            <span>Component: {finding.affectedComponent}</span>
          </div>

          {/* Exploitability Assessment */}
          <div className="mt-3 p-3 bg-muted rounded">
            <div className="flex items-center gap-2">
              {finding.exploitability.exploitable ? (
                <Badge variant="destructive">Exploitable</Badge>
              ) : (
                <Badge variant="secondary">Not Exploitable</Badge>
              )}
              <span className="text-sm">
                Confidence: {Math.round(finding.exploitability.confidence * 100)}%
              </span>
              <span className="text-sm">
                Tier: {finding.exploitability.tier}
              </span>
            </div>
            <p className="text-sm mt-1">{finding.exploitability.reasoning}</p>
          </div>
        </div>

        {/* Decision Buttons */}
        <div className="flex flex-col gap-2 min-w-[200px]">
          <Button
            variant={decision === 'skip' ? 'default' : 'outline'}
            onClick={() => onDecisionChange('skip')}
            className="justify-start"
          >
            <X className="h-4 w-4 mr-2" />
            Skip (Report as-is)
          </Button>
          
          <Button
            variant={decision === 'simple_poc' ? 'default' : 'outline'}
            onClick={() => onDecisionChange('simple_poc')}
            className="justify-start"
            disabled={!finding.exploitability.exploitable || finding.exploitability.tier > 2}
          >
            <Zap className="h-4 w-4 mr-2" />
            Simple PoC (Safe)
          </Button>
          
          <Button
            variant={decision === 'offline_guide' ? 'default' : 'outline'}
            onClick={() => onDecisionChange('offline_guide')}
            className="justify-start"
          >
            <FileText className="h-4 w-4 mr-2" />
            Offline Guide
          </Button>
        </div>
      </div>
    </Card>
  );
};
```

### 3.3 Scan Progress View

```tsx
// File: frontend/src/pages/scans/ScanProgress.tsx

const ScanProgressPage = () => {
  const { scanId } = useParams();
  const { scan, agents, findings, progress } = useScanProgress(scanId);

  return (
    <div className="container mx-auto py-8">
      {/* Progress Header */}
      <div className="mb-8">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold">{scan.apk.packageName}</h1>
            <p className="text-muted-foreground">Scan started {formatTime(scan.startedAt)}</p>
          </div>
          <ScanStatusBadge status={scan.status} />
        </div>
        
        {/* Overall Progress */}
        <div className="mt-4">
          <Progress value={progress} className="h-3" />
          <div className="flex justify-between mt-1 text-sm text-muted-foreground">
            <span>Phase: {scan.currentPhase}</span>
            <span>{progress}% complete</span>
          </div>
        </div>
      </div>

      {/* Agent Status Cards */}
      <div className="grid grid-cols-4 gap-4 mb-8">
        {['recon', 'attack', 'exploit', 'report'].map(agentType => (
          <AgentStatusCard
            key={agentType}
            type={agentType}
            status={agents[agentType]}
            isActive={scan.currentAgent === agentType}
          />
        ))}
      </div>

      {/* Live Activity Feed */}
      <div className="grid grid-cols-2 gap-8">
        {/* Findings Stream */}
        <div>
          <h2 className="text-lg font-medium mb-4">
            Findings ({findings.length})
          </h2>
          <div className="space-y-2 max-h-[500px] overflow-y-auto">
            {findings.map(finding => (
              <FindingMiniCard key={finding.id} finding={finding} />
            ))}
          </div>
        </div>

        {/* Activity Log */}
        <div>
          <h2 className="text-lg font-medium mb-4">Activity</h2>
          <ActivityFeed scanId={scanId} />
        </div>
      </div>

      {/* Decision Gate Prompt (when status is waiting_user) */}
      {scan.status === 'waiting_user' && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center">
          <Card className="w-[500px] p-6">
            <h2 className="text-xl font-bold mb-4">Detection Complete</h2>
            <p className="mb-4">
              Found {findings.length} vulnerabilities. Review and decide on exploitation.
            </p>
            <div className="flex gap-4">
              <Button variant="outline" onClick={() => navigate(`/scans/${scanId}/decisions`)}>
                Review Findings
              </Button>
              <Button onClick={() => navigate(`/scans/${scanId}/decisions`)}>
                Make Decisions
              </Button>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
};
```

### 3.4 Device Stream Component

```tsx
// File: frontend/src/components/DeviceStream.tsx

const DeviceStream = ({ deviceId }: { deviceId: string }) => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const wsRef = useRef<WebSocket>();

  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/device/${deviceId}/stream`);
    wsRef.current = ws;

    const mediaSource = new MediaSource();
    if (videoRef.current) {
      videoRef.current.src = URL.createObjectURL(mediaSource);
    }

    mediaSource.addEventListener('sourceopen', () => {
      const sourceBuffer = mediaSource.addSourceBuffer('video/mp4; codecs="avc1.42E01E"');
      
      ws.onmessage = (event) => {
        if (event.data instanceof Blob) {
          event.data.arrayBuffer().then(buffer => {
            if (!sourceBuffer.updating) {
              sourceBuffer.appendBuffer(buffer);
            }
          });
        }
      };
    });

    return () => ws.close();
  }, [deviceId]);

  return (
    <div className="relative bg-black rounded-lg overflow-hidden">
      <video
        ref={videoRef}
        autoPlay
        muted
        className="w-full h-auto"
      />
      <div className="absolute bottom-4 right-4 flex gap-2">
        <Button size="sm" variant="secondary">
          <Maximize className="h-4 w-4" />
        </Button>
        <Button size="sm" variant="secondary">
          <RotateCw className="h-4 w-4" />
        </Button>
      </div>
    </div>
  );
};
```

---

## 4. STATE MANAGEMENT

### Auth Store
```typescript
// File: frontend/src/stores/authStore.ts

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  setUser: (user: User) => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      isAuthenticated: false,

      login: async (email, password) => {
        const response = await api.post('/auth/login', { email, password });
        set({
          user: response.data.user,
          token: response.data.access_token,
          isAuthenticated: true,
        });
      },

      logout: () => {
        set({ user: null, token: null, isAuthenticated: false });
      },

      setUser: (user) => set({ user }),
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({ token: state.token }),
    }
  )
);
```

### Scan Store
```typescript
// File: frontend/src/stores/scanStore.ts

interface ScanState {
  activeScan: Scan | null;
  findings: Finding[];
  progress: number;
  setActiveScan: (scan: Scan) => void;
  addFinding: (finding: Finding) => void;
  setProgress: (progress: number) => void;
  reset: () => void;
}

export const useScanStore = create<ScanState>((set) => ({
  activeScan: null,
  findings: [],
  progress: 0,

  setActiveScan: (scan) => set({ activeScan: scan }),
  addFinding: (finding) => set((state) => ({ 
    findings: [...state.findings, finding] 
  })),
  setProgress: (progress) => set({ progress }),
  reset: () => set({ activeScan: null, findings: [], progress: 0 }),
}));
```

---

## 5. WEBSOCKET HANDLING

```typescript
// File: frontend/src/hooks/useScanWebSocket.ts

export const useScanWebSocket = (scanId: string) => {
  const [connected, setConnected] = useState(false);
  const scanStore = useScanStore();
  const navigate = useNavigate();

  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/scan/${scanId}`);

    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);

    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);

      switch (message.type) {
        case 'scan_progress':
          scanStore.setProgress(message.progress);
          break;

        case 'finding_discovered':
          scanStore.addFinding(message.finding);
          toast({
            title: `New Finding: ${message.finding.severity}`,
            description: message.finding.title,
          });
          break;

        case 'user_decision_required':
          // CRITICAL: Redirect to decision gate
          toast({
            title: 'Decision Required',
            description: 'Detection complete. Please review findings.',
            action: (
              <Button onClick={() => navigate(`/scans/${scanId}/decisions`)}>
                Review
              </Button>
            ),
          });
          break;

        case 'agent_handoff':
          toast({
            title: 'Agent Handoff',
            description: `${message.from_agent} → ${message.to_agent}`,
          });
          break;

        case 'scan_complete':
          toast({
            title: 'Scan Complete',
            description: `Found ${message.summary.total_findings} vulnerabilities`,
          });
          navigate(`/scans/${scanId}`);
          break;

        case 'scan_error':
          toast({
            title: 'Scan Error',
            description: message.error,
            variant: 'destructive',
          });
          break;
      }
    };

    return () => ws.close();
  }, [scanId]);

  return { connected };
};
```

---

## 6. CLI INTERFACE

```python
# File: cli/droidguard.py

import click
import requests
from rich.console import Console
from rich.table import Table
from rich.progress import Progress

console = Console()
BASE_URL = "http://localhost:8000/api/v1"

@click.group()
@click.option('--token', envvar='DROIDGUARD_TOKEN')
@click.pass_context
def cli(ctx, token):
    """DroidGuard AI - Android Security Testing CLI"""
    ctx.ensure_object(dict)
    ctx.obj['token'] = token
    ctx.obj['headers'] = {'Authorization': f'Bearer {token}'} if token else {}


@cli.group()
def auth():
    """Authentication commands"""
    pass


@auth.command()
@click.option('--email', prompt=True)
@click.option('--password', prompt=True, hide_input=True)
def login(email, password):
    """Login and get token"""
    response = requests.post(f"{BASE_URL}/auth/login", json={
        'email': email,
        'password': password
    })
    if response.ok:
        token = response.json()['access_token']
        console.print(f"[green]Login successful![/green]")
        console.print(f"Export token: export DROIDGUARD_TOKEN={token}")
    else:
        console.print(f"[red]Login failed: {response.json()['error']}[/red]")


@cli.group()
def devices():
    """Device management"""
    pass


@devices.command('list')
@click.pass_context
def list_devices(ctx):
    """List connected devices"""
    response = requests.get(f"{BASE_URL}/devices", headers=ctx.obj['headers'])
    devices = response.json()['devices']
    
    table = Table(title="Connected Devices")
    table.add_column("ID")
    table.add_column("Serial")
    table.add_column("Model")
    table.add_column("Android")
    table.add_column("Status")
    
    for d in devices:
        table.add_row(d['id'][:8], d['serial'], d['model'], d['android_version'], d['status'])
    
    console.print(table)


@cli.command()
@click.argument('apk_path', type=click.Path(exists=True))
@click.option('--device', '-d', required=True, help='Device ID')
@click.option('--autonomy', '-a', default='semi_auto', 
              type=click.Choice(['manual', 'guided', 'semi_auto', 'full_auto']))
@click.option('--build-type', '-b', default='production',
              type=click.Choice(['development', 'staging', 'production', 'custom']))
@click.option('--categories', '-c', default='STORAGE,PLATFORM,NETWORK,CRYPTO',
              help='Comma-separated categories')
@click.option('--output', '-o', default='report.md', help='Output report file')
@click.pass_context
def scan(ctx, apk_path, device, autonomy, build_type, categories, output):
    """Run security scan on APK"""
    
    # Upload APK
    console.print(f"[blue]Uploading {apk_path}...[/blue]")
    with open(apk_path, 'rb') as f:
        response = requests.post(
            f"{BASE_URL}/apks/upload",
            files={'file': f},
            headers=ctx.obj['headers']
        )
    apk_id = response.json()['id']
    
    # Start scan
    console.print(f"[blue]Starting scan...[/blue]")
    response = requests.post(
        f"{BASE_URL}/scans",
        json={
            'apk_id': apk_id,
            'device_id': device,
            'autonomy_level': autonomy,
            'build_type': build_type,
            'categories': categories.split(',')
        },
        headers=ctx.obj['headers']
    )
    scan_id = response.json()['id']
    
    # Monitor progress
    with Progress() as progress:
        task = progress.add_task("[cyan]Scanning...", total=100)
        
        while True:
            status = requests.get(
                f"{BASE_URL}/scans/{scan_id}",
                headers=ctx.obj['headers']
            ).json()
            
            progress.update(task, completed=status['progress'])
            
            if status['status'] == 'waiting_user':
                console.print("[yellow]Decision required! Opening browser...[/yellow]")
                click.launch(f"http://localhost:3000/scans/{scan_id}/decisions")
                click.pause("Press any key after making decisions...")
            
            if status['status'] in ['completed', 'failed']:
                break
            
            time.sleep(2)
    
    if status['status'] == 'completed':
        console.print(f"[green]Scan complete! Findings: {status['findings_summary']['total']}[/green]")
        
        # Download report
        response = requests.post(
            f"{BASE_URL}/reports/generate",
            json={'scan_id': scan_id, 'formats': ['markdown']},
            headers=ctx.obj['headers']
        )
        # ... download report
    else:
        console.print(f"[red]Scan failed: {status['error_message']}[/red]")


if __name__ == '__main__':
    cli()
```

---

## 7. FILE STRUCTURE

```
frontend/
├── public/
├── src/
│   ├── components/
│   │   ├── ui/                    # shadcn/ui components
│   │   ├── layout/
│   │   │   ├── Header.tsx
│   │   │   ├── Sidebar.tsx
│   │   │   └── Layout.tsx
│   │   ├── devices/
│   │   │   ├── DeviceCard.tsx
│   │   │   └── DeviceStream.tsx
│   │   ├── scans/
│   │   │   ├── ScanCard.tsx
│   │   │   ├── ScanProgress.tsx
│   │   │   ├── AgentStatusCard.tsx
│   │   │   └── ActivityFeed.tsx
│   │   ├── findings/
│   │   │   ├── FindingCard.tsx
│   │   │   ├── FindingDecisionCard.tsx
│   │   │   ├── SeverityBadge.tsx
│   │   │   └── EvidenceViewer.tsx
│   │   └── reports/
│   │       └── ReportViewer.tsx
│   ├── pages/
│   │   ├── auth/
│   │   │   ├── Login.tsx
│   │   │   └── Register.tsx
│   │   ├── Dashboard.tsx
│   │   ├── devices/
│   │   │   ├── DeviceList.tsx
│   │   │   └── DeviceDetail.tsx
│   │   ├── scans/
│   │   │   ├── ScanList.tsx
│   │   │   ├── NewScanWizard.tsx
│   │   │   ├── ScanDetail.tsx
│   │   │   └── DecisionGate.tsx      # CRITICAL
│   │   ├── findings/
│   │   │   ├── FindingList.tsx
│   │   │   └── FindingDetail.tsx
│   │   ├── reports/
│   │   │   ├── ReportList.tsx
│   │   │   └── ReportDetail.tsx
│   │   └── Team.tsx
│   ├── hooks/
│   │   ├── useAuth.ts
│   │   ├── useScanWebSocket.ts
│   │   └── useDeviceStream.ts
│   ├── services/
│   │   └── api.ts
│   ├── stores/
│   │   ├── authStore.ts
│   │   └── scanStore.ts
│   ├── types/
│   │   └── index.ts
│   ├── App.tsx
│   └── main.tsx
├── package.json
├── tailwind.config.js
├── tsconfig.json
└── vite.config.ts
```
