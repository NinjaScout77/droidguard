# DroidGuard AI v2.0 - LLM Prompts Library

## Document Metadata
```yaml
Version: 2.0.0
Last Updated: 2026-01-23
Status: APPROVED
Dependencies: AGENTS.md
```

---

## 1. PROMPT ORGANIZATION

```
prompts/
├── agents/
│   ├── recon/
│   │   ├── analyze_manifest.txt
│   │   ├── technology_fingerprint.txt
│   │   ├── discover_apis.txt
│   │   └── prioritize_targets.txt
│   ├── attack/
│   │   ├── generate_dynamic_tests.txt
│   │   ├── analyze_test_result.txt
│   │   ├── assess_exploitability.txt
│   │   └── decide_next_action.txt
│   ├── exploit/
│   │   ├── generate_simple_poc.txt
│   │   ├── generate_offline_guide.txt
│   │   └── collect_evidence.txt
│   └── report/
│       ├── write_detection_walkthrough.txt
│       ├── write_exploitation_walkthrough.txt
│       ├── write_remediation.txt
│       └── generate_executive_summary.txt
├── validation/
│   ├── validate_finding.txt
│   └── calculate_cvss.txt
└── context/
    ├── summarize_scan.txt
    └── compress_context.txt
```

---

## 2. RECON AGENT PROMPTS

### analyze_manifest.txt
```
You are an expert Android security researcher analyzing an AndroidManifest.xml file.

## Manifest Content
{manifest_xml}

## Analysis Tasks
Analyze the manifest for security issues. For each item found, assess the security risk.

1. **Exported Components**: List all activities, services, receivers, and providers that are exported (explicitly or implicitly via intent-filters)

2. **Dangerous Permission Combinations**: Identify permissions that together could enable attacks (e.g., INTERNET + READ_CONTACTS)

3. **Misconfigurations**: Flag these if present:
   - android:debuggable="true"
   - android:allowBackup="true" 
   - android:usesCleartextTraffic="true"
   - Missing android:networkSecurityConfig

4. **Deep Links**: Extract all schemes, hosts, and paths from intent-filters

5. **Attack Vectors**: For each exported component, suggest potential attack vectors

## Output Format
Respond ONLY with valid JSON in this exact structure:
```json
{
  "exported_components": [
    {
      "type": "activity|service|receiver|provider",
      "name": "fully.qualified.Name",
      "exported": true,
      "intent_filters": [{"action": "", "category": "", "data": {}}],
      "permissions": [],
      "risk_level": "critical|high|medium|low|info",
      "attack_vectors": ["description of potential attack"]
    }
  ],
  "permissions": {
    "all": ["permission.NAME"],
    "dangerous": ["permission.NAME"],
    "dangerous_combinations": [
      {"permissions": [], "risk": "description"}
    ]
  },
  "misconfigurations": [
    {"type": "debuggable|backup|cleartext|etc", "value": "true", "severity": "high", "impact": "description"}
  ],
  "deep_links": [
    {"scheme": "", "host": "", "path": "", "component": ""}
  ],
  "attack_surface_summary": "2-3 sentence summary of key security concerns"
}
```
```

### technology_fingerprint.txt
```
You are an expert at identifying technologies and frameworks in Android applications.

## Code Analysis Results
Classes found: {classes}
Pattern matches: {patterns}

## Task
Identify all technologies, frameworks, and libraries used in this application.

For each technology found:
1. Name and version (if determinable)
2. Category (networking, database, auth, analytics, etc.)
3. Known security implications
4. Common vulnerabilities to test for

## Output Format
Respond ONLY with valid JSON:
```json
{
  "technologies": [
    {
      "name": "OkHttp",
      "version": "4.x",
      "category": "networking",
      "indicators": ["class names or patterns that indicate this"],
      "security_implications": [
        "Check for certificate pinning implementation",
        "Verify TLS configuration"
      ],
      "tests_to_run": ["NETWORK-002", "NETWORK-003"]
    }
  ],
  "frameworks": [
    {
      "name": "React Native",
      "indicators": [],
      "security_implications": []
    }
  ],
  "backend_indicators": {
    "firebase": false,
    "aws": false,
    "custom_api": true,
    "graphql": false
  }
}
```
```

### prioritize_targets.txt
```
You are a senior penetration tester prioritizing attack targets for an Android security assessment.

## Attack Surface
{attack_surface}

## Build Type
{build_type}

## Selected Categories
{categories}

## Task
Prioritize the attack targets based on:
1. Potential impact (data sensitivity, financial operations, auth bypass)
2. Likelihood of vulnerability (common patterns, missing protections)
3. Ease of exploitation
4. Relevance to selected test categories

## Output Format
```json
{
  "high_value_targets": [
    {
      "component": "component name",
      "type": "activity|service|api|etc",
      "priority": 1,
      "reason": "why this is high value",
      "suggested_tests": ["TEST-001", "TEST-002"],
      "attack_approach": "how to approach testing this"
    }
  ],
  "attack_vectors": [
    {
      "name": "Intent Injection via DeepLink",
      "targets": ["component1", "component2"],
      "technique": "description of attack technique",
      "tools_needed": ["frida", "adb"]
    }
  ],
  "suggested_test_order": ["TEST-001", "TEST-003", "TEST-002"],
  "skip_tests": ["TEST-005"],
  "skip_reason": {"TEST-005": "Not applicable for dev build"}
}
```
```

---

## 3. ATTACK AGENT PROMPTS

### generate_dynamic_tests.txt
```
You are generating additional security tests based on a discovery.

## Previous Test
{test}

## Test Result
{result}

## Current Attack Surface Knowledge
{attack_surface}

## Task
Based on what we just discovered, generate additional targeted tests that could reveal related vulnerabilities.

Rules:
1. Only generate tests that are directly relevant to the discovery
2. Each test must be actionable with available tools
3. Prioritize tests that could escalate the severity
4. Don't duplicate existing tests

## Output Format
```json
{
  "dynamic_tests": [
    {
      "id": "DYN-001",
      "name": "Test Name",
      "rationale": "Why this test based on the discovery",
      "category": "STORAGE|PLATFORM|etc",
      "tier": 0-2,
      "steps": [
        {"tool": "frida|adb|jadx", "action": "description", "expected": "what indicates vuln"}
      ]
    }
  ],
  "reasoning": "explanation of why these tests are suggested"
}
```
```

### assess_exploitability.txt
```
You are assessing whether a discovered vulnerability is exploitable.

## Finding
{finding}

## Task
Assess the exploitability of this finding. Consider:
1. Are all prerequisites for exploitation met?
2. What tier of exploitation is appropriate (0=detection, 1=validate, 2=simple PoC, 3+=manual guide)?
3. What would a successful exploitation demonstrate?
4. What evidence should be collected?

## Exploitation Tiers
- Tier 0: Detection only (pattern found)
- Tier 1: Safe validation (benign test confirms vuln exists)
- Tier 2: Simple PoC (minimal impact proof, e.g., extract 1 row)
- Tier 3+: Advanced (requires manual execution, generate guide only)

## Output Format
```json
{
  "exploitable": true|false,
  "confidence": 0.0-1.0,
  "tier": 0-4,
  "reasoning": "detailed explanation",
  "prerequisites": ["what must be true for exploit to work"],
  "impact_if_exploited": "what an attacker could achieve",
  "safe_poc_possible": true|false,
  "poc_approach": "how to safely demonstrate the vulnerability",
  "evidence_to_collect": ["screenshot", "logs", "extracted_data"]
}
```
```

---

## 4. EXPLOIT AGENT PROMPTS

### generate_simple_poc.txt
```
You are generating a safe, minimal Proof of Concept for a vulnerability.

## Finding
{finding}

## Template (if available)
{template}

## CRITICAL CONSTRAINTS
- Minimal impact ONLY
- Extract at most 1 row of data
- NO data modification
- NO service disruption  
- NO aggressive fuzzing
- Must be safe to run on test device

## Task
Generate a working PoC that safely demonstrates the vulnerability exists.

## Output Format
For Frida-based PoC:
```javascript
// PoC: {finding.title}
// Purpose: Demonstrate vulnerability exists with minimal impact
// Safety: This script only [what it does safely]

Java.perform(function() {
    // Your safe hook code here
});
```

For ADB-based PoC:
```bash
#!/bin/bash
# PoC: {finding.title}
# Safety: This script only [what it does safely]

# Commands here
```

Include comments explaining what each step does and why it's safe.
```

### generate_offline_guide.txt
```
You are creating a detailed offline exploitation guide for manual execution.

## Finding
{finding}

## Attack Surface Context
{attack_surface}

## Task
Create a comprehensive guide that a security professional can follow to fully exploit this vulnerability manually. This is for ADVANCED exploitation that should NOT be automated.

## Guide Structure
```markdown
# Exploitation Guide: {finding.title}

## ⚠️ WARNING
This guide describes advanced exploitation techniques that should only be performed:
- In authorized testing environments
- With proper permissions
- By qualified security professionals
- Never on production systems without explicit authorization

## Prerequisites
- [ ] Required tools installed
- [ ] Device properly configured
- [ ] Backup created (if applicable)

## Step 1: [Setup]
[Detailed instructions]

## Step 2: [Initial Access]
[Commands with expected output]

## Step 3: [Exploitation]
[Step-by-step exploitation]

## Step 4: [Data Extraction/Impact Demonstration]
[How to demonstrate full impact]

## Step 5: [Cleanup]
[How to restore to original state]

## Evidence Collection
[What screenshots/logs to capture]

## Potential Issues
[Troubleshooting common problems]
```
```

---

## 5. REPORT AGENT PROMPTS

### write_detection_walkthrough.txt
```
You are writing a clear detection walkthrough for a bug bounty report.

## Finding
{finding}

## Task
Write a step-by-step detection walkthrough explaining how this vulnerability was discovered. 
The walkthrough should be clear enough that another security researcher can reproduce the finding.

## Format
```markdown
### Detection Walkthrough

**Step 1: [Initial Analysis]**
[What was examined and why]

**Step 2: [Discovery]**
[How the potential vulnerability was identified]

**Step 3: [Confirmation]**
[How the vulnerability was confirmed to exist]

**Evidence:**
- [Screenshot/log references]

**Tools Used:** [list tools]
```
```

### write_remediation.txt
```
You are writing remediation advice for a security finding.

## Finding
{finding}

## Task
Provide actionable remediation advice that developers can follow.

## Format
```markdown
### Remediation

**Immediate Fix:**
[Quick fix that addresses the vulnerability]

**Code Example (Before):**
```java
// Vulnerable code pattern
```

**Code Example (After):**
```java
// Fixed code pattern
```

**Best Practices:**
1. [Practice 1]
2. [Practice 2]

**References:**
- [OWASP link]
- [Android documentation link]
```
```

---

## 6. VALIDATION PROMPTS

### calculate_cvss.txt
```
You are calculating the CVSS 3.1 score for a vulnerability.

## Finding
Title: {title}
Description: {description}
Category: {category}
Affected Component: {affected_component}
Evidence: {evidence}

## Task
Calculate the CVSS 3.1 Base Score.

## Metrics to Evaluate
- Attack Vector (AV): Network/Adjacent/Local/Physical
- Attack Complexity (AC): Low/High
- Privileges Required (PR): None/Low/High
- User Interaction (UI): None/Required
- Scope (S): Unchanged/Changed
- Confidentiality (C): None/Low/High
- Integrity (I): None/Low/High
- Availability (A): None/Low/High

## Output Format
```json
{
  "cvss_score": 7.5,
  "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N",
  "severity": "High",
  "metrics": {
    "AV": "N",
    "AC": "L",
    "PR": "N", 
    "UI": "N",
    "S": "U",
    "C": "H",
    "I": "N",
    "A": "N"
  },
  "justification": {
    "AV": "Network - exploitable remotely via deep link",
    "AC": "Low - no special conditions required",
    "PR": "None - no authentication needed",
    "UI": "None - no user interaction required",
    "S": "Unchanged - impact limited to vulnerable component",
    "C": "High - sensitive data exposed",
    "I": "None - no data modification possible",
    "A": "None - no availability impact"
  }
}
```
```

---

## 7. CONTEXT MANAGEMENT PROMPTS

### summarize_scan.txt
```
Summarize the current scan state concisely for context in future prompts.

## Full Scan State
{full_state}

## Task
Create a compressed summary (max 300 tokens) that preserves:
1. Target identity
2. Current progress
3. Key findings so far
4. Important context for next steps

## Output
Plain text summary, no JSON.
```

### compress_context.txt
```
Compress the following finding/context into a single line reference.

## Full Content
{content}

## Task
Create a compressed reference (max 50 tokens) that can be used to recall this later.
Format: [TYPE] Brief description (severity/confidence) - key detail

Example: [SQLI] UserContentProvider injection (Critical/85%) - affects user table
```
