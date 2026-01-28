"""
Test the LLM-driven security analysis pipeline.
This verifies that:
1. LLM is accessible and responding
2. Agents can perform LLM-driven analysis
3. Findings are created correctly
"""
import asyncio
import logging
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


async def test_llm_connection():
    """Test 1: Can we connect to the LLM?"""
    print("\n" + "="*60)
    print("TEST 1: LLM Connection")
    print("="*60)

    try:
        from app.llm.client import LLMClient
        from app.core.config import settings

        print(f"LLM Config:")
        print(f"  Base URL: {settings.OLLAMA_BASE_URL}")
        print(f"  Model: {settings.OLLAMA_MODEL}")

        client = LLMClient()

        # Test health check
        is_healthy = await client.health_check()
        if not is_healthy:
            print(f"❌ LLM health check failed")
            print(f"   Make sure Ollama is running: curl {settings.OLLAMA_BASE_URL}/api/tags")
            return False

        print(f"✅ LLM is healthy")

        # Test simple generation
        response = await client.generate(
            "Respond with exactly: 'LLM connection successful'",
            temperature=0.1
        )

        print(f"✅ LLM Response: {response[:100]}...")
        return True

    except ImportError as e:
        print(f"❌ LLM module import failed: {e}")
        return False
    except Exception as e:
        print(f"❌ LLM call failed: {e}")
        return False


async def test_llm_json_parsing():
    """Test 2: Can LLM return valid JSON?"""
    print("\n" + "="*60)
    print("TEST 2: LLM JSON Response")
    print("="*60)

    try:
        from app.llm.client import LLMClient

        client = LLMClient()

        # Test JSON generation
        response = await client.generate(
            """You are analyzing an Android manifest.

Respond ONLY with valid JSON in this format:
{
  "exported_components": ["com.test.Activity"],
  "dangerous_permissions": ["INTERNET", "CAMERA"],
  "risk_level": "high"
}""",
            response_format="json",
            temperature=0.1
        )

        if isinstance(response, dict):
            print(f"✅ LLM returned valid JSON: {response}")
            return True
        else:
            print(f"❌ LLM returned: {type(response)} - {response}")
            return False

    except Exception as e:
        print(f"❌ JSON parsing failed: {e}")
        return False


async def test_agent_llm_integration():
    """Test 3: Do agents have LLM client?"""
    print("\n" + "="*60)
    print("TEST 3: Agent LLM Integration")
    print("="*60)

    try:
        from app.agents.base import BaseAgent, AgentConfig
        from app.llm.client import LLMClient
        from app.memory.manager import MemoryManager
        from app.mcp.router import tool_router
        from app.events.emitter import EventEmitter
        from uuid import uuid4

        # Check if BaseAgent expects LLM client
        import inspect
        sig = inspect.signature(BaseAgent.__init__)
        params = list(sig.parameters.keys())

        if 'llm_client' in params:
            print(f"✅ BaseAgent expects llm_client parameter")
        else:
            print(f"❌ BaseAgent does NOT have llm_client parameter")
            print(f"   Parameters: {params}")
            return False

        # Try to create a test agent with LLM
        print(f"\n  Checking if agents can use LLM...")

        from app.agents.recon import ReconAgent

        llm = LLMClient()
        memory = MemoryManager(scan_id=uuid4())
        config = AgentConfig()
        events = EventEmitter()

        agent = ReconAgent(
            scan_id=uuid4(),
            config=config,
            llm_client=llm,
            memory_manager=memory,
            tool_router=tool_router,
            event_emitter=events
        )

        if hasattr(agent, 'llm'):
            print(f"✅ Agent has self.llm attribute")

            # Check if agent can make LLM calls
            test_response = await agent.llm.generate(
                "Say: test successful",
                temperature=0.1
            )
            print(f"✅ Agent can call LLM: {test_response[:50]}...")
            return True
        else:
            print(f"❌ Agent does NOT have self.llm")
            return False

    except ImportError as e:
        print(f"❌ Agent import failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Agent LLM test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_manifest_analysis():
    """Test 4: Can recon agent analyze manifest with LLM?"""
    print("\n" + "="*60)
    print("TEST 4: Manifest Analysis with LLM")
    print("="*60)

    try:
        from app.agents.recon import ReconAgent
        from app.llm.client import LLMClient
        from app.memory.manager import MemoryManager
        from app.mcp.router import tool_router
        from app.events.emitter import EventEmitter
        from app.agents.base import AgentConfig
        from uuid import uuid4

        # Create agent
        llm = LLMClient()
        memory = MemoryManager(scan_id=uuid4())
        config = AgentConfig()
        events = EventEmitter()

        agent = ReconAgent(
            scan_id=uuid4(),
            config=config,
            llm_client=llm,
            memory_manager=memory,
            tool_router=tool_router,
            event_emitter=events
        )

        # Test manifest with obvious vulnerabilities
        test_manifest = """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.test.vulnerable">

    <uses-permission android:name="android.permission.INTERNET"/>
    <uses-permission android:name="android.permission.READ_CONTACTS"/>
    <uses-permission android:name="android.permission.CAMERA"/>

    <application
        android:debuggable="true"
        android:allowBackup="true"
        android:usesCleartextTraffic="true">

        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.VIEW" />
                <data android:scheme="vulnerable" />
            </intent-filter>
        </activity>

        <provider
            android:name=".UserProvider"
            android:exported="true"
            android:authorities="com.test.vulnerable.provider" />

    </application>
</manifest>"""

        print("  Analyzing test manifest with LLM...")

        # Get the prompt template
        prompt_template = await memory.get_prompt("recon/analyze_manifest")
        prompt = prompt_template.format(manifest_xml=test_manifest)

        print(f"  Prompt length: {len(prompt)} characters")

        # Call LLM
        analysis = await llm.generate(
            prompt,
            response_format="json",
            temperature=0.3
        )

        if isinstance(analysis, dict):
            print(f"✅ LLM returned JSON analysis")

            exported = analysis.get("exported_components", [])
            dangerous = analysis.get("permissions", {}).get("dangerous", [])
            misconfigs = analysis.get("misconfigurations", [])

            print(f"\n  Analysis Results:")
            print(f"    Exported components: {len(exported)}")
            print(f"    Dangerous permissions: {len(dangerous)}")
            print(f"    Misconfigurations: {len(misconfigs)}")

            if len(exported) > 0 and len(dangerous) > 0 and len(misconfigs) > 0:
                print(f"✅ LLM correctly identified vulnerabilities")
                return True
            else:
                print(f"⚠️  LLM analysis incomplete:")
                print(f"     Full response: {analysis}")
                return False
        else:
            print(f"❌ LLM did not return valid JSON: {analysis}")
            return False

    except Exception as e:
        print(f"❌ Manifest analysis failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_findings_creation():
    """Test 5: Can attack agent create findings?"""
    print("\n" + "="*60)
    print("TEST 5: Findings Creation")
    print("="*60)

    try:
        from app.models.finding import Finding

        # Test creating a finding
        finding = Finding(
            id="TEST-001",
            title="Test Finding",
            description="This is a test finding",
            severity="high",
            category="TEST",
            test_id="TEST-001",
            affected_component="test",
            technical_details="test details",
            affected_file="test.xml",
            evidence={"test": "data"},
            cwe_id="CWE-000",
            owasp_category="M1:Test",
            cvss_score=7.5,
            remediation="Fix the issue",
            references=["https://test.com"]
        )

        print(f"✅ Finding created successfully")
        print(f"   ID: {finding.id}")
        print(f"   Title: {finding.title}")
        print(f"   Severity: {finding.severity}")

        return True

    except Exception as e:
        print(f"❌ Finding creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all diagnostic tests."""
    print("="*60)
    print("DROIDGUARD AI - LLM PIPELINE DIAGNOSTIC")
    print("="*60)

    results = {}

    # Run tests sequentially
    results['LLM Connection'] = await test_llm_connection()

    if results['LLM Connection']:
        results['JSON Parsing'] = await test_llm_json_parsing()
        results['Agent Integration'] = await test_agent_llm_integration()
        results['Manifest Analysis'] = await test_manifest_analysis()
        results['Findings Creation'] = await test_findings_creation()
    else:
        print("\n⚠️  Skipping remaining tests - LLM not available")
        results['JSON Parsing'] = False
        results['Agent Integration'] = False
        results['Manifest Analysis'] = False
        results['Findings Creation'] = False

    print("\n" + "="*60)
    print("DIAGNOSTIC SUMMARY")
    print("="*60)

    for test, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status}: {test}")

    passed = sum(results.values())
    total = len(results)

    print(f"\nResult: {passed}/{total} tests passed")

    if passed < total:
        print("\n🔴 CRITICAL: The LLM-driven pipeline has issues!")
        print("   Possible causes:")
        print("   1. Ollama not running or model not installed")
        print("   2. LLM not returning valid JSON")
        print("   3. Agents not using LLM correctly")
        print("   4. Findings not being created properly")
        return 1
    else:
        print("\n✅ SUCCESS: LLM pipeline is working correctly!")
        print("   If scans are finding 0 issues, the problem is likely:")
        print("   1. APK has no vulnerabilities")
        print("   2. Attack surface not populated correctly")
        print("   3. Tests not matching attack surface patterns")
        return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
