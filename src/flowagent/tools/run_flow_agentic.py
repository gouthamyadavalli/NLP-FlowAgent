#!/usr/bin/env python3
"""
Run flows using Agentic Executor (browser-use)

Usage:
    python scripts/run_flow_agentic.py <flow_file.json> [flow_id]
    
Examples:
    # Run specific flow from file
    python scripts/run_flow_agentic.py data/lovable/auth_site/flows.json auth_login_success
    
    # Run all flows in file
    python scripts/run_flow_agentic.py data/lovable/auth_site/flows.json
    
    # Run single flow file
    python scripts/run_flow_agentic.py data/mind2web/canonical/rottentomatoes_search.json
"""

import sys
import json
from pathlib import Path

# Add parent dir to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from executor.agentic_executor import AgenticExecutor


def run_flow(flow_file: Path, flow_id: str = None):
    """Run a flow or flows from file using agentic executor"""
    
    # Load flow file
    with open(flow_file) as f:
        data = json.load(f)
    
    # Handle both single flow and array of flows
    if isinstance(data, list):
        flows = data
        if flow_id:
            flows = [f for f in flows if f.get("id") == flow_id]
            if not flows:
                print(f"❌ Flow '{flow_id}' not found in {flow_file}")
                return
    else:
        flows = [data]
    
    # Initialize agentic executor
    print(f"\n{'='*70}")
    print(f"🤖 Agentic Executor - FlowAgent")
    print(f"   Model: gemini-flash-latest")
    print(f"   Flows: {len(flows)}")
    print(f"{'='*70}\n")
    
    executor = AgenticExecutor(
        model="gemini-flash-latest",
        headless=False,  # Show browser for debugging
        log_dir=Path("executor/logs")
    )
    
    # Run each flow
    results = []
    for flow in flows:
        flow_id = flow.get("id", "unknown")
        print(f"\n{'─'*70}")
        print(f"📋 Flow: {flow_id}")
        print(f"   Description: {flow.get('flow_description', 'N/A')}")
        print(f"{'─'*70}")
        
        result = executor.execute_flow_sync(flow)
        results.append(result)
        
        # Print result
        status = "✅ SUCCESS" if result.success else "❌ FAILED"
        print(f"\n{status}")
        print(f"   Steps: {len(result.steps)}")
        print(f"   Duration: {result.total_duration_ms:.0f}ms")
        if result.error_message:
            print(f"   Error: {result.error_message}")
        # Trace log dir is computed from flow_id
        trace_dir = Path("executor/logs") / flow_id
        print(f"   Trace: {trace_dir}")
    
    # Summary
    print(f"\n{'='*70}")
    print(f"📊 Summary")
    print(f"   Total flows: {len(results)}")
    print(f"   Successful: {sum(1 for r in results if r.success)}")
    print(f"   Failed: {sum(1 for r in results if not r.success)}")
    print(f"   Success rate: {sum(1 for r in results if r.success) / len(results) * 100:.1f}%")
    print(f"{'='*70}\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    
    flow_file = Path(sys.argv[1])
    if not flow_file.exists():
        print(f"❌ File not found: {flow_file}")
        sys.exit(1)
    
    flow_id = sys.argv[2] if len(sys.argv) > 2 else None
    
    run_flow(flow_file, flow_id)
