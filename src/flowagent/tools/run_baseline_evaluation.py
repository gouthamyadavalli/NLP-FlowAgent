#!/usr/bin/env python3
"""
Run Baseline Evaluation on Mind2Web

Runs the agentic executor (browser-use) on a subset of Mind2Web flows.
"""

import sys
import json
import argparse
from pathlib import Path

# Add parent dir to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from executor.agentic_executor import AgenticExecutor

def main():
    parser = argparse.ArgumentParser(description='Run baseline evaluation')
    parser.add_argument('--input', '-i', required=True, help='Input canonical JSONL file')
    parser.add_argument('--limit', '-l', type=int, default=3, help='Number of flows to run')
    parser.add_argument('--offset', '-o', type=int, default=0, help='Offset to start from')
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    
    args = parser.parse_args()
    
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"❌ Error: Input file not found: {input_path}")
        return
        
    # Load flows
    flows = []
    with input_path.open('r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                flows.append(json.loads(line))
    
    # Limit flows
    flows = flows[args.offset : args.offset + args.limit]
    
    print(f"\n{'='*70}")
    print(f"🤖 Baseline Evaluation - FlowAgent")
    print(f"   Input: {input_path}")
    print(f"   Flows to run: {len(flows)}")
    print(f"   Headless: {args.headless}")
    print(f"{'='*70}\n")
    
    executor = AgenticExecutor(
        model="gemini-flash-latest", # Using latest fast model
        headless=args.headless,
        log_dir=Path("executor/logs/baseline"),
        timeout_ms=120000 # 2 minutes per flow
    )
    
    results = []
    
    for i, flow in enumerate(flows):
        flow_id = flow.get("id", "unknown")
        description = flow.get("flow_description", "N/A")
        website = flow.get("metadata", {}).get("website", "unknown")
        
        print(f"\n{'─'*70}")
        print(f"📋 Flow {i+1}/{len(flows)}: {flow_id}")
        print(f"   Website: {website}")
        print(f"   Task: {description}")
        print(f"{'─'*70}")
        
        try:
            result = executor.execute_flow_sync(flow, log_name=flow_id)
            results.append(result)
            
            status = "✅ SUCCESS" if result.success else "❌ FAILED"
            print(f"\n{status}")
            print(f"   Steps: {len(result.steps)}")
            print(f"   Duration: {result.total_duration_ms:.0f}ms")
            if result.error_message:
                print(f"   Error: {result.error_message}")
                
        except Exception as e:
            print(f"❌ System Error: {e}")
            
    # Summary
    print(f"\n{'='*70}")
    print(f"📊 Evaluation Summary")
    print(f"   Total: {len(results)}")
    print(f"   Success: {sum(1 for r in results if r.success)}")
    print(f"   Failed: {sum(1 for r in results if not r.success)}")
    if results:
        print(f"   Success Rate: {sum(1 for r in results if r.success) / len(results) * 100:.1f}%")
    print(f"{'='*70}\n")

if __name__ == '__main__':
    main()
