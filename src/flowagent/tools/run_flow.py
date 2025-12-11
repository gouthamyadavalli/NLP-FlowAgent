#!/usr/bin/env python3
"""
Flow Execution CLI

Executes a single flow from a JSON file using the FlowAgent executor.

Usage:
    python scripts/run_flow.py --flow data/lovable/site1/flows/flow_01.json
    python scripts/run_flow.py --flow data/lovable/site1/flows/flow_01.json --headful
    python scripts/run_flow.py --flow data/lovable/site1/flows/flow_01.json --max-retry 2
"""

import sys
import json
import argparse
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from executor import Executor


def load_flow(flow_path: Path) -> dict:
    """Load flow from JSON file"""
    with flow_path.open('r', encoding='utf-8') as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(description='Execute a FlowAgent flow')
    parser.add_argument('--flow', '-f', required=True, help='Path to flow JSON file')
    parser.add_argument('--headful', action='store_true', help='Run browser in headful mode (visible)')
    parser.add_argument('--max-retry', type=int, default=1, help='Max retries per action')
    parser.add_argument('--timeout', type=int, default=30000, help='Default timeout in milliseconds')
    parser.add_argument('--log-dir', default='executor/logs', help='Directory for logs and screenshots')
    parser.add_argument('--continue-on-error', action='store_true', help='Continue execution after failures')
    
    args = parser.parse_args()
    
    flow_path = Path(args.flow)
    if not flow_path.exists():
        print(f"❌ Error: Flow file not found: {flow_path}")
        return 1
    
    # Load flow
    try:
        flow = load_flow(flow_path)
    except Exception as e:
        print(f"❌ Error loading flow: {e}")
        return 1
    
    # Extract flow data
    flow_id = flow.get('id') or flow.get('flow_id') or flow_path.stem
    flow_description = flow.get('flow_description') or flow.get('description', 'No description')
    actions = flow.get('actions', [])
    
    if not actions:
        print(f"❌ Error: No actions found in flow")
        return 1
    
    # Create executor
    executor = Executor(
        headless=not args.headful,
        log_dir=args.log_dir,
        max_retry=args.max_retry,
        default_timeout=args.timeout,
    )
    
    # Execute flow
    result = executor.execute_flow(
        flow_id=flow_id,
        flow_description=flow_description,
        actions=actions,
        stop_on_failure=not args.continue_on_error,
    )
    
    if result.success:
        print("\n✅ Flow executed successfully!")
        return 0
    else:
        print(f"\n❌ Flow failed: {result.error_message}")
        return 1


if __name__ == '__main__':
    exit(main())
